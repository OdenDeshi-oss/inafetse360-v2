"""
Rutas de postulantes v4.
"""
import re
from datetime import date, datetime, timedelta
from flask import Blueprint, request, jsonify, send_file, current_app
from db import db
from config import Config
from models.postulantes import PostulantePreliminar
from models.form_access import FormularioConvocatoriaDni
from services.validators import validar_postulante
from routes.auth import token_requerido, permiso_requerido
from services.form_access import (
    completar_registro_acceso,
    normalize_dni as normalize_form_access_dni,
    validate_public_access_token,
)
from services.security import (
    SecurityError,
    build_rate_key,
    create_signed_token,
    enforce_public_request_guard,
    enforce_rate_limit,
    verify_signed_token,
)

postulantes_bp = Blueprint("postulantes", __name__)


def aplicar_filtros_postulantes(query, args):
    """Aplica filtros admin comunes a la consulta de postulantes."""
    fecha_desde = args.get("fecha_desde")
    fecha_hasta = args.get("fecha_hasta")
    if fecha_desde:
        query = query.filter(PostulantePreliminar.fecha_registro >= datetime.strptime(fecha_desde, "%Y-%m-%d"))
    if fecha_hasta:
        query = query.filter(PostulantePreliminar.fecha_registro < datetime.strptime(fecha_hasta, "%Y-%m-%d") + timedelta(days=1))

    grupo = args.get("grupo")
    if grupo:
        query = query.filter(PostulantePreliminar.grupo == int(grupo))

    dni = args.get("dni")
    if dni:
        query = query.filter(PostulantePreliminar.dni.ilike(f"%{dni}%"))

    return query


@postulantes_bp.route("/api/postulantes", methods=["GET"])
@token_requerido
@permiso_requerido("postulantes_ver")
def listar_postulantes(usuario_actual):
    """Lista todos los postulantes con filtros opcionales."""
    query = aplicar_filtros_postulantes(PostulantePreliminar.query, request.args)

    postulantes = query.order_by(PostulantePreliminar.fecha_registro.desc()).all()
    return jsonify([p.to_dict() for p in postulantes]), 200


@postulantes_bp.route("/api/postulantes/kpis", methods=["GET"])
@token_requerido
@permiso_requerido("dashboard_ver")
def obtener_kpis(usuario_actual):
    """KPIs para el dashboard admin."""
    hoy = date.today()
    total = PostulantePreliminar.query.count()
    hoy_count = PostulantePreliminar.query.filter(
        db.func.date(PostulantePreliminar.fecha_registro) == hoy
    ).count()
    con_foto = PostulantePreliminar.query.filter(
        PostulantePreliminar.foto_url.isnot(None),
        PostulantePreliminar.foto_url != ''
    ).count()
    grupos_asignados = PostulantePreliminar.query.filter(
        PostulantePreliminar.grupo.isnot(None)
    ).count()

    return jsonify({
        "total": total,
        "hoy": hoy_count,
        "con_foto": con_foto,
        "grupos_asignados": grupos_asignados,
    }), 200


@postulantes_bp.route("/api/postulantes/asignar-grupo", methods=["POST"])
@token_requerido
@permiso_requerido("postulantes_asignar_grupo")
def asignar_grupo(usuario_actual):
    """Asigna grupo a múltiples postulantes."""
    data = request.get_json() or {}
    ids = data.get("ids", [])
    grupo_raw = data.get("grupo", "__missing__")

    if not ids or grupo_raw == "__missing__":
        return jsonify({"error": "IDs y grupo requeridos"}), 400

    grupo = None
    if grupo_raw not in (None, ""):
      try:
          grupo = int(grupo_raw)
      except (TypeError, ValueError):
          return jsonify({"error": "Grupo inválido"}), 422

    PostulantePreliminar.query.filter(
        PostulantePreliminar.id.in_(ids)
    ).update({PostulantePreliminar.grupo: grupo}, synchronize_session=False)
    db.session.commit()

    mensaje = (
        f"Grupo {grupo} asignado a {len(ids)} registros"
        if grupo is not None
        else f"Grupo retirado de {len(ids)} registros"
    )
    return jsonify({"mensaje": mensaje}), 200


def _parse_int(val):
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _parse_date(val):
    if not val:
        return None


def _construir_payload_postulante(data):
    fecha_nac = _parse_date(data.get("fecha_nacimiento"))
    apellido_paterno = str(data.get("apellido_paterno", "")).upper().strip()
    apellido_materno = str(data.get("apellido_materno", "")).upper().strip()
    nombres = str(data.get("nombres", "")).upper().strip()

    return {
        "dni": _normalize_dni(data.get("dni")),
        "nacionalidad": data.get("nacionalidad", "PERUANA"),
        "apellido_paterno": apellido_paterno,
        "apellido_materno": apellido_materno,
        "nombres": nombres,
        "apellidos_nombres": f"{apellido_paterno} {apellido_materno}, {nombres}".strip(),
        "fecha_nacimiento": fecha_nac,
        "edad": _calcular_edad(fecha_nac),
        "sexo_id": _parse_int(data.get("sexo_id")),
        "estado_civil_id": _parse_int(data.get("estado_civil_id")),
        "direccion": str(data.get("direccion", ""))[:50],
        "direccion_referencia": str(data.get("direccion_referencia", ""))[:200],
        "departamento": data.get("departamento", ""),
        "provincia": data.get("provincia", ""),
        "distrito_id": _parse_int(data.get("distrito_id")),
        "celular": data.get("celular", ""),
        "celular_secundario": data.get("celular_secundario", ""),
        "correo": str(data.get("correo", "")).lower().strip(),
        "talla_camisa_id": _parse_int(data.get("talla_camisa_id")),
        "talla_pantalon_id": _parse_int(data.get("talla_pantalon_id")),
        "talla_calzado_id": _parse_int(data.get("talla_calzado_id")),
        "grado_instruccion_id": _parse_int(data.get("grado_instruccion_id")),
        "pension_situacion": data.get("pension_situacion", ""),
        "pension_tipo": data.get("pension_tipo", ""),
        "banco_id": _parse_int(data.get("banco_id")),
        "puesto": str(data.get("puesto", "")).upper(),
        "empresa": str(data.get("empresa", "")).upper(),
        "tiempo_trabajo": str(data.get("tiempo_trabajo", "")).upper(),
        "contacto_nombre": str(data.get("contacto_nombre", "")).upper(),
        "contacto_parentesco": data.get("contacto_parentesco", ""),
        "contacto_celular": data.get("contacto_celular", ""),
        "foto_url": data.get("foto_url", ""),
        "foto_banco_url": data.get("foto_banco_url", ""),
        "grupo": _parse_int(data.get("grupo")),
    }
    try:
        return datetime.strptime(val, "%Y-%m-%d").date()
    except ValueError:
        return None


def _calcular_edad(fecha_nac):
    if not fecha_nac:
        return None
    hoy = date.today()
    edad = hoy.year - fecha_nac.year
    if (hoy.month, hoy.day) < (fecha_nac.month, fecha_nac.day):
        edad -= 1
    return edad


def _normalize_dni(value):
    return normalize_form_access_dni(value)


def _public_dni_invalido(dni, nacionalidad="PERUANA"):
    expected = 9 if str(nacionalidad or "PERUANA").upper() != "PERUANA" else 8
    return not re.fullmatch(rf"\d{{{expected}}}", dni or "")


def _inferir_modo_banco(post):
    banco = (post.banco_rel.descripcion if getattr(post, "banco_rel", None) else "").upper()
    if post.foto_banco_url:
        return "CUENTA_PROPIA"
    if "BCP" in banco:
        return "APERTURA_BCP"
    if "INTERBANK" in banco:
        return "APERTURA_INTERBANK"
    return ""


def _serialize_public_lookup(post):
    return {
        "id": post.id,
        "dni": post.dni,
        "nacionalidad": post.nacionalidad,
        "apellido_paterno": post.apellido_paterno,
        "apellido_materno": post.apellido_materno,
        "nombres": post.nombres,
        "apellidos_nombres": post.apellidos_nombres,
        "fecha_nacimiento": post.fecha_nacimiento.isoformat() if post.fecha_nacimiento else None,
        "edad": post.edad,
        "sexo_id": post.sexo_id,
        "estado_civil_id": post.estado_civil_id,
        # Se omiten calle, telefonos, correo, fotos y cuenta bancaria para
        # reducir exposicion de datos personales en el flujo publico.
        "direccion": "",
        "direccion_referencia": "",
        "departamento": post.departamento or "",
        "provincia": post.provincia or "",
        "distrito_id": post.distrito_id,
        "celular": "",
        "celular_secundario": "",
        "correo": "",
        "talla_camisa_id": post.talla_camisa_id,
        "talla_pantalon_id": post.talla_pantalon_id,
        "talla_calzado_id": post.talla_calzado_id,
        "grado_instruccion_id": post.grado_instruccion_id,
        "pension_situacion": post.pension_situacion,
        "pension_tipo": post.pension_tipo,
        "banco_id": post.banco_id,
        "banco_modo": _inferir_modo_banco(post),
        "foto_banco_url": "",
        "puesto": post.puesto or "",
        "empresa": post.empresa or "",
        "tiempo_trabajo": post.tiempo_trabajo or "",
        "contacto_nombre": "",
        "contacto_parentesco": "",
        "contacto_celular": "",
        "foto_url": "",
    }


def _serialize_public_success(post):
    return {
        "dni": post.dni,
        "apellidos_nombres": post.apellidos_nombres,
        "foto_url": post.foto_url or "",
        "constancia_token": create_signed_token(
            "public-constancia",
            {"id": post.id, "dni": post.dni},
        ),
    }


def _aplicar_guardas_publicas(payload, *, action: str, dni: str = "", strict=True, min_seconds=None):
    enforce_rate_limit(build_rate_key(f"{action}:ip"), 12 if strict else 6, 60)
    if dni:
        enforce_rate_limit(build_rate_key(f"{action}:dni", dni), 4 if strict else 2, 300)
    enforce_public_request_guard(payload, action=action, captcha_required=strict, min_seconds=min_seconds)


def _resolver_busqueda_publica(dni, *, include_edit_token=False):
    existente = PostulantePreliminar.query.filter_by(dni=dni).order_by(
        PostulantePreliminar.fecha_registro.desc()
    ).first()

    if existente:
        hoy = date.today()
        fue_hoy = existente.fecha_registro and existente.fecha_registro.date() == hoy

        if fue_hoy:
            return jsonify({
                "estado": "mismo_dia",
                "mensaje": "Ya se registró hoy. Podrá actualizar mañana.",
            }), 200
        else:
            if not include_edit_token:
                return jsonify({
                    "estado": "otro_dia",
                    "mensaje": "Datos encontrados. Use el formulario actualizado para validar y continuar.",
                }), 200

            payload = {
                "estado": "otro_dia",
                "data": _serialize_public_lookup(existente),
                "mensaje": "Datos encontrados. Puede actualizar su información.",
            }
            if include_edit_token:
                payload["edit_token"] = create_signed_token(
                    "public-edit",
                    {"id": existente.id, "dni": existente.dni},
                )
            return jsonify({
                **payload,
            }), 200

    # No existe - consultar API externa
    try:
        from services.reniec import consultar_datos
        datos_api = consultar_datos(dni)
        if datos_api:
            return jsonify({
                "estado": "nuevo",
                "reniec": datos_api,
                "mensaje": "Datos encontrados",
            }), 200
    except Exception as e:
        print(f"[API] Error: {e}")

    return jsonify({
        "estado": "nuevo",
        "reniec": None,
        "mensaje": "Datos no encontrados. Complete manualmente.",
    }), 200


def _resolver_busqueda_admin(dni, nacionalidad="PERUANA"):
    existente = PostulantePreliminar.query.filter_by(dni=dni).order_by(
        PostulantePreliminar.fecha_registro.desc()
    ).first()

    if existente:
        return jsonify({
            "estado": "existente",
            "data": existente.to_dict(),
            "mensaje": "Ya existe un postulante registrado con ese documento.",
        }), 200

    if str(nacionalidad or "PERUANA").upper() != "PERUANA":
        return jsonify({
            "estado": "nuevo",
            "reniec": None,
            "mensaje": "Para documentos extranjeros complete los datos manualmente.",
        }), 200

    try:
        from services.reniec import consultar_datos
        datos_api = consultar_datos(dni)
        if datos_api:
            return jsonify({
                "estado": "reniec",
                "reniec": datos_api,
                "mensaje": "Datos encontrados en RENIEC.",
            }), 200
    except Exception as e:
        print(f"[API] Error admin DNI: {e}")

    return jsonify({
        "estado": "nuevo",
        "reniec": None,
        "mensaje": "Datos no encontrados. Complete manualmente.",
    }), 200


@postulantes_bp.route("/api/postulante/<string:dni>", methods=["GET"])
def buscar_por_dni(dni):
    """Compatibilidad con clientes antiguos: el acceso ahora exige validacion previa."""
    return jsonify({
        "error": "El formulario ahora requiere validacion previa de acceso. Use el flujo actualizado.",
    }), 410


@postulantes_bp.route("/api/postulante/buscar", methods=["POST"])
def buscar_por_dni_publico():
    """Busqueda publica endurecida con proteccion anti-bot y token de edicion."""
    payload = request.get_json() or {}
    dni = _normalize_dni(payload.get("dni"))
    nacionalidad = payload.get("nacionalidad", "PERUANA")
    if not dni:
        return jsonify({"error": "DNI requerido"}), 400
    if _public_dni_invalido(dni, nacionalidad):
        return jsonify({"error": "El documento no tiene el formato esperado"}), 422

    try:
        _aplicar_guardas_publicas(payload, action="lookup_dni", dni=dni, strict=True, min_seconds=0)
        validate_public_access_token(str(payload.get("access_token") or ""), dni=dni)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return _resolver_busqueda_publica(dni, include_edit_token=True)


@postulantes_bp.route("/api/admin/postulantes/buscar-dni", methods=["POST"])
@token_requerido
@permiso_requerido("postulantes_gestionar")
def buscar_por_dni_admin(usuario_actual):
    payload = request.get_json() or {}
    dni = _normalize_dni(payload.get("dni"))
    nacionalidad = payload.get("nacionalidad", "PERUANA")

    if not dni:
        return jsonify({"error": "DNI requerido"}), 400
    if _public_dni_invalido(dni, nacionalidad):
        return jsonify({"error": "El documento no tiene el formato esperado"}), 422

    return _resolver_busqueda_admin(dni, nacionalidad=nacionalidad)


@postulantes_bp.route("/api/postulante", methods=["POST"])
def crear_postulante():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Datos requeridos"}), 400

    dni = _normalize_dni(data.get("dni"))
    try:
        _aplicar_guardas_publicas(data, action="create_postulante", dni=dni, strict=True, min_seconds=4)
        registro_acceso, _ = validate_public_access_token(str(data.get("access_token") or ""), dni=dni)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    errores = validar_postulante(data)
    if errores:
        return jsonify({"error": "Datos inválidos", "detalles": errores}), 422

    existente_hoy = PostulantePreliminar.query.filter_by(dni=dni).order_by(
        PostulantePreliminar.fecha_registro.desc()
    ).first()
    if existente_hoy and existente_hoy.fecha_registro and existente_hoy.fecha_registro.date() == date.today():
        return jsonify({"error": "Ya existe un registro para este DNI el día de hoy"}), 409

    payload = _construir_payload_postulante(data)
    payload["dni"] = dni
    nuevo = PostulantePreliminar(**payload)

    db.session.add(nuevo)
    db.session.flush()
    completar_registro_acceso(registro_acceso, postulante_id=nuevo.id)
    db.session.commit()

    return jsonify({"mensaje": "Registro exitoso", "data": _serialize_public_success(nuevo)}), 201


@postulantes_bp.route("/api/admin/postulantes", methods=["POST"])
@token_requerido
@permiso_requerido("postulantes_gestionar")
def crear_postulante_admin(usuario_actual):
    data = request.get_json() or {}
    if not data:
        return jsonify({"error": "Datos requeridos"}), 400

    payload = _construir_payload_postulante(data)
    data_normalizada = {**data, "dni": payload["dni"]}
    errores = validar_postulante(data_normalizada)
    if errores:
        return jsonify({"error": "Datos inválidos", "detalles": errores}), 422

    if PostulantePreliminar.query.filter_by(dni=payload["dni"]).first():
        return jsonify({"error": "Ya existe un postulante registrado con ese DNI"}), 409

    nuevo = PostulantePreliminar(**payload)
    db.session.add(nuevo)
    db.session.commit()
    return jsonify({"mensaje": "Postulante registrado", "data": nuevo.to_dict()}), 201


@postulantes_bp.route("/api/postulante/<int:id>", methods=["PUT"])
def actualizar_postulante(id):
    post = PostulantePreliminar.query.get(id)
    if not post:
        return jsonify({"error": "No encontrado"}), 404

    data = request.get_json() or {}
    try:
        _aplicar_guardas_publicas(data, action="update_postulante", dni=post.dni, strict=True, min_seconds=4)
        registro_acceso, _ = validate_public_access_token(str(data.get("access_token") or ""), dni=post.dni)
        token_data = verify_signed_token(
            str(data.get("edit_token") or ""),
            purpose="public-edit",
            max_age_seconds=int(current_app.config.get("PUBLIC_EDIT_TOKEN_MAX_AGE_MINUTES", Config.PUBLIC_EDIT_TOKEN_MAX_AGE_MINUTES)) * 60,
        )
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    if int(token_data.get("id") or 0) != post.id or str(token_data.get("dni") or "") != post.dni:
        return jsonify({"error": "La autorización para actualizar este registro no es válida"}), 422

    errores = validar_postulante(data)
    if errores:
        return jsonify({"error": "Datos inválidos", "detalles": errores}), 422

    fecha_nac = _parse_date(data.get("fecha_nacimiento"))
    full_name = f"{data.get('apellido_paterno', '')} {data.get('apellido_materno', '')}, {data.get('nombres', '')}".upper()

    post.apellido_paterno = data.get("apellido_paterno", post.apellido_paterno).upper()
    post.apellido_materno = data.get("apellido_materno", post.apellido_materno).upper()
    post.nombres = data.get("nombres", post.nombres).upper()
    post.apellidos_nombres = full_name
    post.fecha_nacimiento = fecha_nac or post.fecha_nacimiento
    post.edad = _calcular_edad(fecha_nac) if fecha_nac else post.edad
    post.sexo_id = _parse_int(data.get("sexo_id")) or post.sexo_id
    post.estado_civil_id = _parse_int(data.get("estado_civil_id")) or post.estado_civil_id
    post.direccion = data.get("direccion", post.direccion)[:50]
    post.direccion_referencia = data.get("direccion_referencia", post.direccion_referencia)
    post.departamento = data.get("departamento", post.departamento)
    post.provincia = data.get("provincia", post.provincia)
    post.distrito_id = _parse_int(data.get("distrito_id")) or post.distrito_id
    post.celular = data.get("celular", post.celular)
    post.celular_secundario = data.get("celular_secundario", post.celular_secundario)
    post.correo = data.get("correo", post.correo).lower().strip() if data.get("correo") else post.correo
    post.talla_camisa_id = _parse_int(data.get("talla_camisa_id"))
    post.talla_pantalon_id = _parse_int(data.get("talla_pantalon_id"))
    post.talla_calzado_id = _parse_int(data.get("talla_calzado_id"))
    post.grado_instruccion_id = _parse_int(data.get("grado_instruccion_id")) or post.grado_instruccion_id
    post.pension_situacion = data.get("pension_situacion", post.pension_situacion)
    post.pension_tipo = data.get("pension_tipo", post.pension_tipo)
    post.banco_id = _parse_int(data.get("banco_id"))
    post.puesto = data.get("puesto", post.puesto).upper()
    post.empresa = data.get("empresa", post.empresa).upper()
    post.tiempo_trabajo = data.get("tiempo_trabajo", post.tiempo_trabajo).upper()
    post.contacto_nombre = data.get("contacto_nombre", post.contacto_nombre).upper()
    post.contacto_parentesco = data.get("contacto_parentesco", post.contacto_parentesco)
    post.contacto_celular = data.get("contacto_celular", post.contacto_celular)

    if data.get("foto_url"):
        post.foto_url = data["foto_url"]
    if data.get("foto_banco_url"):
        post.foto_banco_url = data["foto_banco_url"]

    post.fecha_actualizacion = datetime.utcnow()
    completar_registro_acceso(registro_acceso, postulante_id=post.id)
    db.session.commit()

    return jsonify({"mensaje": "Actualizado", "data": _serialize_public_success(post)}), 200


@postulantes_bp.route("/api/admin/postulantes/<int:id>", methods=["DELETE"])
@token_requerido
@permiso_requerido("postulantes_gestionar")
def eliminar_postulante_admin(usuario_actual, id):
    post = PostulantePreliminar.query.get(id)
    if not post:
        return jsonify({"error": "No encontrado"}), 404

    FormularioConvocatoriaDni.query.filter_by(postulante_id=post.id).update(
        {FormularioConvocatoriaDni.postulante_id: None},
        synchronize_session=False,
    )
    db.session.delete(post)
    db.session.commit()

    return jsonify({"mensaje": "Postulante eliminado"}), 200


@postulantes_bp.route("/api/postulante/constancia-publica/<string:token>", methods=["GET"])
def descargar_constancia_publica(token):
    try:
        token_data = verify_signed_token(
            token,
            purpose="public-constancia",
            max_age_seconds=int(current_app.config.get("PUBLIC_CONSTANCIA_TOKEN_MAX_AGE_MINUTES", 30)) * 60,
        )
        enforce_rate_limit(build_rate_key("public_constancia"), 6, 300)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    post = PostulantePreliminar.query.get(token_data.get("id"))
    if not post or post.dni != token_data.get("dni"):
        return jsonify({"error": "No encontrado"}), 404

    from services.pdf_constancia import generar_constancia_pdf

    data = post.to_dict()
    buffer = generar_constancia_pdf(data)
    return send_file(
        buffer,
        mimetype="application/pdf",
        download_name=f"ficha_{post.dni}.pdf",
        as_attachment=True,
    )


@postulantes_bp.route("/api/postulante/<int:id>/constancia", methods=["GET"])
@token_requerido
@permiso_requerido("postulantes_ver")
def descargar_constancia(usuario_actual, id):
    """Genera y descarga la ficha/constancia PDF."""
    post = PostulantePreliminar.query.get(id)
    if not post:
        return jsonify({"error": "No encontrado"}), 404

    from services.pdf_constancia import generar_constancia_pdf

    data = post.to_dict()
    buffer = generar_constancia_pdf(data)
    return send_file(buffer, mimetype="application/pdf",
                     download_name=f"ficha_{post.dni}.pdf", as_attachment=True)
