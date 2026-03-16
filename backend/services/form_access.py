"""
Utilidades para controlar el acceso por convocatoria al formulario publico.
"""
from __future__ import annotations

import re
from datetime import datetime, time

from flask import current_app

from db import db
from models.form_access import FormularioConvocatoria, FormularioConvocatoriaDni
from services.security import SecurityError, create_signed_token, verify_signed_token


STATUS_PENDIENTE = "PENDIENTE"
STATUS_EN_PROCESO = "EN_PROCESO"
STATUS_COMPLETADO = "COMPLETADO"
STATUS_INACTIVO = "INACTIVO"

CAMPAIGN_PROGRAMADA = "PROGRAMADA"
CAMPAIGN_ACTIVA = "ACTIVA"
CAMPAIGN_VENCIDA = "VENCIDA"
CAMPAIGN_INACTIVA = "INACTIVA"


def normalize_dni(value) -> str:
    return re.sub(r"\D+", "", str(value or ""))


def parse_datetime_input(value, *, end_of_day=False):
    raw = str(value or "").strip()
    if not raw:
        return None

    formats = [
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ]
    for fmt in formats:
        try:
            parsed = datetime.strptime(raw, fmt)
            if fmt == "%Y-%m-%d" and end_of_day:
                return datetime.combine(parsed.date(), time(23, 59, 59))
            return parsed
        except ValueError:
            continue
    return None


def parse_dni_batch(text: str):
    raw = str(text or "")
    tokens = [segment.strip() for segment in re.split(r"[\r\n,;]+", raw) if segment.strip()]

    seen = set()
    items = []
    invalid = []
    duplicates = 0

    for token in tokens:
        match = re.search(r"\d{8,15}", token)
        if not match:
            invalid.append(token)
            continue

        dni = normalize_dni(match.group(0))
        if dni in seen:
            duplicates += 1
            continue

        seen.add(dni)
        nombre = token.replace(match.group(0), "", 1).strip(" \t-_/|")
        items.append({
            "dni": dni,
            "nombre_referencia": nombre.upper()[:200] if nombre else "",
        })

    return {
        "items": items,
        "invalid": invalid,
        "duplicates": duplicates,
    }


def campaign_status(convocatoria: FormularioConvocatoria, now=None) -> str:
    now = now or datetime.utcnow()
    if not convocatoria.activo:
        return CAMPAIGN_INACTIVA
    if convocatoria.fecha_inicio and now < convocatoria.fecha_inicio:
        return CAMPAIGN_PROGRAMADA
    if convocatoria.fecha_fin and now > convocatoria.fecha_fin:
        return CAMPAIGN_VENCIDA
    return CAMPAIGN_ACTIVA


def registro_status(registro: FormularioConvocatoriaDni) -> str:
    if not registro.activo:
        return STATUS_INACTIVO
    if registro.fecha_completado:
        return STATUS_COMPLETADO
    if registro.primer_acceso:
        return STATUS_EN_PROCESO
    return STATUS_PENDIENTE


def serialize_registro(registro: FormularioConvocatoriaDni):
    return {
        "id": registro.id,
        "dni": registro.dni,
        "nombre_referencia": registro.nombre_referencia or "",
        "activo": registro.activo,
        "estado": registro_status(registro),
        "intentos": registro.intentos or 0,
        "primer_acceso": registro.primer_acceso.isoformat() if registro.primer_acceso else None,
        "ultimo_acceso": registro.ultimo_acceso.isoformat() if registro.ultimo_acceso else None,
        "fecha_completado": registro.fecha_completado.isoformat() if registro.fecha_completado else None,
        "postulante_id": registro.postulante_id,
    }


def serialize_convocatoria(convocatoria: FormularioConvocatoria, *, include_registros=False):
    registros = list(convocatoria.registros or [])
    total = len(registros)
    completados = sum(1 for item in registros if item.fecha_completado)
    en_proceso = sum(1 for item in registros if item.primer_acceso and not item.fecha_completado)
    pendientes = sum(1 for item in registros if not item.primer_acceso and not item.fecha_completado and item.activo)

    payload = {
        "id": convocatoria.id,
        "nombre": convocatoria.nombre,
        "descripcion": convocatoria.descripcion or "",
        "fecha_inicio": convocatoria.fecha_inicio.isoformat() if convocatoria.fecha_inicio else None,
        "fecha_fin": convocatoria.fecha_fin.isoformat() if convocatoria.fecha_fin else None,
        "activo": convocatoria.activo,
        "estado": campaign_status(convocatoria),
        "creado_por": convocatoria.creado_por or "",
        "fecha_creacion": convocatoria.fecha_creacion.isoformat() if convocatoria.fecha_creacion else None,
        "fecha_actualizacion": convocatoria.fecha_actualizacion.isoformat() if convocatoria.fecha_actualizacion else None,
        "resumen": {
            "total": total,
            "pendientes": pendientes,
            "en_proceso": en_proceso,
            "completados": completados,
        },
    }

    if include_registros:
        order = {
            STATUS_EN_PROCESO: 0,
            STATUS_PENDIENTE: 1,
            STATUS_COMPLETADO: 2,
            STATUS_INACTIVO: 3,
        }
        payload["registros"] = [
            serialize_registro(item)
            for item in sorted(
                registros,
                key=lambda reg: (order.get(registro_status(reg), 9), reg.dni or "", reg.id or 0),
            )
        ]

    return payload


def upsert_convocatoria_dnis(convocatoria: FormularioConvocatoria, parsed_items):
    existing = {row.dni: row for row in (convocatoria.registros or [])}
    added = 0
    reactivated = 0
    unchanged = 0

    for item in parsed_items:
        dni = item["dni"]
        nombre = item.get("nombre_referencia") or None
        current = existing.get(dni)
        if current:
            changed = False
            if not current.activo:
                current.activo = True
                changed = True
                reactivated += 1
            if nombre and nombre != current.nombre_referencia:
                current.nombre_referencia = nombre
                changed = True
            if not changed:
                unchanged += 1
            continue

        db.session.add(
            FormularioConvocatoriaDni(
                convocatoria=convocatoria,
                dni=dni,
                nombre_referencia=nombre,
            )
        )
        added += 1

    return {
        "agregados": added,
        "reactivados": reactivated,
        "sin_cambios": unchanged,
    }


def find_active_convocatoria_registro(dni: str):
    normalized = normalize_dni(dni)
    now = datetime.utcnow()
    return (
        FormularioConvocatoriaDni.query.join(FormularioConvocatoria)
        .filter(
            FormularioConvocatoriaDni.dni == normalized,
            FormularioConvocatoriaDni.activo.is_(True),
            FormularioConvocatoria.activo.is_(True),
            FormularioConvocatoria.fecha_inicio <= now,
            FormularioConvocatoria.fecha_fin >= now,
        )
        .order_by(FormularioConvocatoria.fecha_inicio.desc(), FormularioConvocatoria.id.desc())
        .first()
    )


def issue_public_access_token(registro: FormularioConvocatoriaDni) -> str:
    return create_signed_token(
        "public-form-access",
        {
            "registro_id": registro.id,
            "convocatoria_id": registro.convocatoria_id,
            "dni": registro.dni,
        },
    )


def validate_public_access_token(token: str, *, dni: str | None = None):
    if not str(token or "").strip():
        raise SecurityError("Primero debe validar su acceso al formulario.", 422)

    token_data = verify_signed_token(
        token,
        purpose="public-form-access",
        max_age_seconds=int(current_app.config.get("PUBLIC_ACCESS_TOKEN_MAX_AGE_MINUTES", 120)) * 60,
    )

    registro = FormularioConvocatoriaDni.query.get(token_data.get("registro_id"))
    if not registro:
        raise SecurityError("El acceso al formulario ya no es valido.", 422)

    convocatoria = registro.convocatoria
    if not convocatoria:
        raise SecurityError("La convocatoria vinculada ya no existe.", 422)

    if int(token_data.get("convocatoria_id") or 0) != convocatoria.id:
        raise SecurityError("La convocatoria del acceso no coincide.", 422)

    if str(token_data.get("dni") or "") != registro.dni:
        raise SecurityError("El acceso no corresponde al documento indicado.", 422)

    if dni and normalize_dni(dni) != registro.dni:
        raise SecurityError("El acceso no corresponde al documento indicado.", 422)

    if not registro.activo:
        raise SecurityError("El acceso para este documento fue desactivado.", 403)

    if campaign_status(convocatoria) != CAMPAIGN_ACTIVA:
        raise SecurityError("La convocatoria ya no se encuentra habilitada.", 403)

    return registro, convocatoria


def touch_registro_acceso(registro: FormularioConvocatoriaDni):
    now = datetime.utcnow()
    if not registro.primer_acceso:
        registro.primer_acceso = now
    registro.ultimo_acceso = now
    registro.intentos = int(registro.intentos or 0) + 1


def completar_registro_acceso(registro: FormularioConvocatoriaDni, *, postulante_id=None):
    now = datetime.utcnow()
    if not registro.primer_acceso:
        registro.primer_acceso = now
    registro.ultimo_acceso = now
    registro.fecha_completado = now
    if postulante_id:
        registro.postulante_id = postulante_id
