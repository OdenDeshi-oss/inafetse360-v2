"""
Rutas para convocatorias de acceso al formulario publico.
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

from db import db
from models.form_access import FormularioConvocatoria, FormularioConvocatoriaDni
from routes.auth import permiso_requerido, token_requerido
from services.form_access import (
    CAMPAIGN_ACTIVA,
    campaign_status,
    find_active_convocatoria_registro,
    issue_public_access_token,
    parse_datetime_input,
    parse_dni_batch,
    serialize_convocatoria,
    touch_registro_acceso,
)
from services.security import (
    SecurityError,
    build_rate_key,
    enforce_public_request_guard,
    enforce_rate_limit,
)

accesos_bp = Blueprint("accesos", __name__)


def _resolve_convocatoria_payload(data, *, partial=False):
    nombre = str(data.get("nombre") or "").strip()
    descripcion = str(data.get("descripcion") or "").strip()
    fecha_inicio = parse_datetime_input(data.get("fecha_inicio"))
    fecha_fin = parse_datetime_input(data.get("fecha_fin"), end_of_day=True)
    activo = data.get("activo", True)
    if isinstance(activo, str):
        activo = activo.strip().lower() not in ("0", "false", "no", "")
    else:
        activo = bool(activo)

    errores = []
    if not partial or "nombre" in data:
        if not nombre:
            errores.append("El nombre de la convocatoria es obligatorio")
    if not partial or "fecha_inicio" in data:
        if not fecha_inicio:
            errores.append("La fecha y hora de inicio es obligatoria")
    if not partial or "fecha_fin" in data:
        if not fecha_fin:
            errores.append("La fecha y hora de fin es obligatoria")
    if fecha_inicio and fecha_fin and fecha_fin <= fecha_inicio:
        errores.append("La fecha fin debe ser mayor que la fecha inicio")

    return {
        "nombre": nombre,
        "descripcion": descripcion,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "activo": activo,
        "errores": errores,
    }


def _apply_list_filters(query, args):
    fecha_desde = parse_datetime_input(args.get("fecha_desde"))
    fecha_hasta = parse_datetime_input(args.get("fecha_hasta"), end_of_day=True)
    if fecha_desde:
        query = query.filter(FormularioConvocatoria.fecha_fin >= fecha_desde)
    if fecha_hasta:
        query = query.filter(FormularioConvocatoria.fecha_inicio <= fecha_hasta)
    return query


@accesos_bp.route("/api/admin/formulario-accesos", methods=["GET"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def listar_convocatorias(usuario_actual):
    estado = str(request.args.get("estado") or "").strip().upper()
    query = _apply_list_filters(FormularioConvocatoria.query, request.args)
    convocatorias = query.order_by(FormularioConvocatoria.fecha_inicio.desc()).all()
    if estado:
        convocatorias = [item for item in convocatorias if campaign_status(item) == estado]
    return jsonify({"data": [serialize_convocatoria(item) for item in convocatorias]}), 200


@accesos_bp.route("/api/admin/formulario-accesos/<int:convocatoria_id>", methods=["GET"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def obtener_convocatoria(usuario_actual, convocatoria_id):
    convocatoria = FormularioConvocatoria.query.get(convocatoria_id)
    if not convocatoria:
        return jsonify({"error": "Convocatoria no encontrada"}), 404
    return jsonify({"data": serialize_convocatoria(convocatoria, include_registros=True)}), 200


@accesos_bp.route("/api/admin/formulario-accesos", methods=["POST"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def crear_convocatoria(usuario_actual):
    data = request.get_json() or {}
    payload = _resolve_convocatoria_payload(data, partial=False)
    parsed = parse_dni_batch(data.get("dnis_text") or "")
    if not parsed["items"]:
        payload["errores"].append("Debe cargar al menos un DNI valido")
    if payload["errores"]:
        return jsonify({
            "error": "Datos inválidos",
            "detalles": payload["errores"],
            "invalid_lines": parsed["invalid"],
        }), 422

    convocatoria = FormularioConvocatoria(
        nombre=payload["nombre"],
        descripcion=payload["descripcion"],
        fecha_inicio=payload["fecha_inicio"],
        fecha_fin=payload["fecha_fin"],
        activo=payload["activo"],
        creado_por=usuario_actual.username,
    )
    db.session.add(convocatoria)
    db.session.flush()

    from services.form_access import upsert_convocatoria_dnis

    stats = upsert_convocatoria_dnis(convocatoria, parsed["items"])
    db.session.commit()

    return jsonify({
        "mensaje": "Convocatoria creada",
        "data": serialize_convocatoria(convocatoria, include_registros=True),
        "carga": {
            **stats,
            "invalidos": len(parsed["invalid"]),
            "duplicados": parsed["duplicates"],
        },
        "invalid_lines": parsed["invalid"],
    }), 201


@accesos_bp.route("/api/admin/formulario-accesos/<int:convocatoria_id>", methods=["PUT"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def actualizar_convocatoria(usuario_actual, convocatoria_id):
    convocatoria = FormularioConvocatoria.query.get(convocatoria_id)
    if not convocatoria:
        return jsonify({"error": "Convocatoria no encontrada"}), 404

    data = request.get_json() or {}
    payload = _resolve_convocatoria_payload(data, partial=True)
    if payload["errores"]:
        return jsonify({"error": "Datos inválidos", "detalles": payload["errores"]}), 422

    if "nombre" in data:
        convocatoria.nombre = payload["nombre"]
    if "descripcion" in data:
        convocatoria.descripcion = payload["descripcion"]
    if "fecha_inicio" in data:
        convocatoria.fecha_inicio = payload["fecha_inicio"]
    if "fecha_fin" in data:
        convocatoria.fecha_fin = payload["fecha_fin"]
    if "activo" in data:
        convocatoria.activo = payload["activo"]

    convocatoria.fecha_actualizacion = datetime.utcnow()
    db.session.commit()
    return jsonify({"mensaje": "Convocatoria actualizada", "data": serialize_convocatoria(convocatoria, include_registros=True)}), 200


@accesos_bp.route("/api/admin/formulario-accesos/<int:convocatoria_id>/dnis", methods=["POST"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def agregar_dnis_convocatoria(usuario_actual, convocatoria_id):
    convocatoria = FormularioConvocatoria.query.get(convocatoria_id)
    if not convocatoria:
        return jsonify({"error": "Convocatoria no encontrada"}), 404

    data = request.get_json() or {}
    parsed = parse_dni_batch(data.get("dnis_text") or "")
    if not parsed["items"]:
        return jsonify({
            "error": "No se encontraron DNIs validos para agregar",
            "invalid_lines": parsed["invalid"],
        }), 422

    from services.form_access import upsert_convocatoria_dnis

    stats = upsert_convocatoria_dnis(convocatoria, parsed["items"])
    convocatoria.fecha_actualizacion = datetime.utcnow()
    db.session.commit()

    return jsonify({
        "mensaje": "DNIs actualizados",
        "data": serialize_convocatoria(convocatoria, include_registros=True),
        "carga": {
            **stats,
            "invalidos": len(parsed["invalid"]),
            "duplicados": parsed["duplicates"],
        },
        "invalid_lines": parsed["invalid"],
    }), 200


@accesos_bp.route("/api/admin/formulario-accesos/<int:convocatoria_id>/dnis/<int:registro_id>", methods=["DELETE"])
@token_requerido
@permiso_requerido("accesos_gestionar")
def eliminar_dni_convocatoria(usuario_actual, convocatoria_id, registro_id):
    registro = FormularioConvocatoriaDni.query.filter_by(
        id=registro_id,
        convocatoria_id=convocatoria_id,
    ).first()
    if not registro:
        return jsonify({"error": "Registro no encontrado"}), 404

    db.session.delete(registro)
    db.session.commit()
    return jsonify({"mensaje": "DNI retirado de la convocatoria"}), 200


@accesos_bp.route("/api/formulario-acceso/validar", methods=["POST"])
def validar_acceso_publico():
    payload = request.get_json() or {}
    dni = "".join(filter(str.isdigit, str(payload.get("dni") or "")))
    if len(dni) not in (8, 9):
        return jsonify({"error": "Ingrese un DNI valido"}), 422

    try:
        enforce_rate_limit(build_rate_key("public_form_access:ip"), 12, 60)
        enforce_rate_limit(build_rate_key("public_form_access:dni", dni), 4, 300)
        enforce_public_request_guard(payload, action="public_form_access", captcha_required=True, min_seconds=0)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    registro = find_active_convocatoria_registro(dni)
    if not registro:
        return jsonify({
            "error": "No tiene acceso habilitado al formulario en este momento. Contacte a seleccion de personal.",
        }), 403

    touch_registro_acceso(registro)
    db.session.commit()

    convocatoria = registro.convocatoria
    return jsonify({
        "mensaje": "Acceso habilitado",
        "access_token": issue_public_access_token(registro),
        "convocatoria": {
            "id": convocatoria.id,
            "nombre": convocatoria.nombre,
            "fecha_fin": convocatoria.fecha_fin.isoformat() if convocatoria.fecha_fin else None,
            "estado": CAMPAIGN_ACTIVA,
        },
    }), 200
