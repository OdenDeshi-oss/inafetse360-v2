"""
Rutas de administración.
Gestión CRUD de catálogos (solo admin autenticado).
"""
import io
import zipfile
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file
from db import db
from werkzeug.security import generate_password_hash
from routes.auth import token_requerido, permiso_requerido, obtener_catalogo_permisos
from routes.postulantes import aplicar_filtros_postulantes
from models.auth import AdminUsuario, PERMISOS_DISPONIBLES, ROLES_PREDETERMINADOS
from models.postulantes import PostulantePreliminar
from services.export_excel import generar_excel_postulantes_completo
from services.supabase_storage import leer_archivo_bytes, inferir_extension_archivo
from models.catalogos import (
    Distrito, EstadoCivil, Sexo, TallaCamisa,
    TallaPantalon, TallaCalzado, GradoInstruccion,
    SistemaPensionario, Banco
)

admin_bp = Blueprint("admin", __name__)

# Mapa de catálogos disponibles
CATALOGOS = {
    "distritos": Distrito,
    "estado_civil": EstadoCivil,
    "sexo": Sexo,
    "tallas_camisa": TallaCamisa,
    "tallas_pantalon": TallaPantalon,
    "tallas_calzado": TallaCalzado,
    "grados_instruccion": GradoInstruccion,
    "sistemas_pensionarios": SistemaPensionario,
    "bancos": Banco,
}


@admin_bp.route("/api/admin/catalogo/<string:nombre>", methods=["GET"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def listar_catalogo(usuario_actual, nombre):
    """Lista todos los items de un catálogo (incluye inactivos)."""
    modelo = CATALOGOS.get(nombre)
    if not modelo:
        return jsonify({"error": f"Catálogo '{nombre}' no existe"}), 404

    items = modelo.query.order_by(modelo.orden.asc()).all()
    return jsonify({"data": [item.to_dict() for item in items]}), 200


@admin_bp.route("/api/admin/catalogo/<string:nombre>", methods=["POST"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def crear_item_catalogo(usuario_actual, nombre):
    """Agrega un nuevo item a un catálogo."""
    modelo = CATALOGOS.get(nombre)
    if not modelo:
        return jsonify({"error": f"Catálogo '{nombre}' no existe"}), 404

    data = request.get_json()
    if not data or not data.get("descripcion"):
        return jsonify({"error": "La descripción es obligatoria"}), 400

    # Obtener siguiente orden
    max_orden = db.session.query(db.func.max(modelo.orden)).scalar() or 0

    nuevo = modelo(
        descripcion=data["descripcion"].strip(),
        activo=data.get("activo", True),
        orden=data.get("orden", max_orden + 1),
    )
    db.session.add(nuevo)
    db.session.commit()

    return jsonify({"mensaje": "Item creado", "data": nuevo.to_dict()}), 201


@admin_bp.route("/api/admin/catalogo/<string:nombre>/<int:id>", methods=["PUT"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def editar_item_catalogo(usuario_actual, nombre, id):
    """Edita un item de catálogo."""
    modelo = CATALOGOS.get(nombre)
    if not modelo:
        return jsonify({"error": f"Catálogo '{nombre}' no existe"}), 404

    item = modelo.query.get(id)
    if not item:
        return jsonify({"error": "Item no encontrado"}), 404

    data = request.get_json()
    if data.get("descripcion"):
        item.descripcion = data["descripcion"].strip()
    if "activo" in data:
        item.activo = data["activo"]
    if "orden" in data:
        item.orden = data["orden"]

    db.session.commit()
    return jsonify({"mensaje": "Item actualizado", "data": item.to_dict()}), 200


@admin_bp.route("/api/admin/catalogo/<string:nombre>/<int:id>", methods=["DELETE"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def eliminar_item_catalogo(usuario_actual, nombre, id):
    """Desactiva un item de catálogo (eliminación lógica)."""
    modelo = CATALOGOS.get(nombre)
    if not modelo:
        return jsonify({"error": f"Catálogo '{nombre}' no existe"}), 404

    item = modelo.query.get(id)
    if not item:
        return jsonify({"error": "Item no encontrado"}), 404

    item.activo = False
    db.session.commit()
    return jsonify({"mensaje": "Item desactivado"}), 200


def _normalizar_permisos(permisos):
    cleaned = []
    for permiso in permisos or []:
        perm = str(permiso).strip()
        if perm and perm in PERMISOS_DISPONIBLES and perm not in cleaned:
            cleaned.append(perm)
    return cleaned


def _resolver_datos_usuario(data, *, update=False):
    username = str(data.get("username") or "").strip()
    nombre_completo = str(data.get("nombre_completo") or "").strip()
    rol = str(data.get("rol") or "PERSONALIZADO").strip().upper()
    permisos = _normalizar_permisos(data.get("permisos") or [])
    password = str(data.get("password") or "")

    errores = []
    if not update or "username" in data:
        if not username:
            errores.append("Usuario obligatorio")
    if not update or "nombre_completo" in data:
        if not nombre_completo:
            errores.append("Nombre completo obligatorio")
    if not update or "rol" in data:
        if rol not in ROLES_PREDETERMINADOS:
            errores.append("Rol inválido")
    if not update and len(password) < 6:
        errores.append("La contraseña debe tener al menos 6 caracteres")
    if update and password and len(password) < 6:
        errores.append("La nueva contraseña debe tener al menos 6 caracteres")

    return {
        "username": username,
        "nombre_completo": nombre_completo,
        "rol": rol,
        "permisos": permisos,
        "password": password,
        "activo": bool(data.get("activo", True)),
        "errores": errores,
    }


def _inferir_modo_banco(post):
    banco = (post.banco_rel.descripcion if getattr(post, "banco_rel", None) else "").upper()
    if post.foto_banco_url:
        return "CUENTA_PROPIA"
    if "BCP" in banco:
        return "APERTURA_BCP"
    if "INTERBANK" in banco:
        return "APERTURA_INTERBANK"
    return ""


def _serializar_postulante_export(post):
    data = post.to_dict()
    return {
        **data,
        "foto_cargada": bool(data.get("foto_url")),
        "cuenta_bancaria_cargada": bool(data.get("foto_banco_url")),
        "banco_modo": _inferir_modo_banco(post),
    }


def _nombre_archivo_postulante(post):
    base = post.apellidos_nombres or f"{post.apellido_paterno} {post.apellido_materno}, {post.nombres}"
    cleaned = []
    for char in base.upper():
        if char.isalnum() or char in (" ", "_", "-"):
            cleaned.append(char)
        else:
            cleaned.append("_")
    normalized = "_".join("".join(cleaned).split())
    return normalized or f"POSTULANTE_{post.dni}"


@admin_bp.route("/api/admin/roles-permisos", methods=["GET"])
@token_requerido
@permiso_requerido("usuarios_gestionar")
def listar_roles_permisos(usuario_actual):
    return jsonify(obtener_catalogo_permisos()), 200


@admin_bp.route("/api/admin/usuarios", methods=["GET"])
@token_requerido
@permiso_requerido("usuarios_gestionar")
def listar_usuarios(usuario_actual):
    usuarios = AdminUsuario.query.order_by(AdminUsuario.fecha_creacion.desc()).all()
    return jsonify({"data": [user.to_dict() for user in usuarios]}), 200


@admin_bp.route("/api/admin/usuarios", methods=["POST"])
@token_requerido
@permiso_requerido("usuarios_gestionar")
def crear_usuario(usuario_actual):
    data = request.get_json() or {}
    payload = _resolver_datos_usuario(data, update=False)
    if payload["errores"]:
        return jsonify({"error": "Datos inválidos", "detalles": payload["errores"]}), 422

    if AdminUsuario.query.filter_by(username=payload["username"]).first():
        return jsonify({"error": "El usuario ya existe"}), 409

    nuevo = AdminUsuario(
        username=payload["username"],
        password_hash=generate_password_hash(payload["password"]),
        nombre_completo=payload["nombre_completo"],
        rol=payload["rol"],
        activo=payload["activo"],
    )
    nuevo.set_permisos(payload["permisos"])
    db.session.add(nuevo)
    db.session.commit()
    return jsonify({"mensaje": "Usuario creado", "data": nuevo.to_dict()}), 201


@admin_bp.route("/api/admin/usuarios/<int:user_id>", methods=["PUT"])
@token_requerido
@permiso_requerido("usuarios_gestionar")
def actualizar_usuario(usuario_actual, user_id):
    user = AdminUsuario.query.get(user_id)
    if not user:
        return jsonify({"error": "Usuario no encontrado"}), 404

    data = request.get_json() or {}
    payload = _resolver_datos_usuario(data, update=True)
    if payload["errores"]:
        return jsonify({"error": "Datos inválidos", "detalles": payload["errores"]}), 422

    if payload["username"] and payload["username"] != user.username:
        existe = AdminUsuario.query.filter_by(username=payload["username"]).first()
        if existe and existe.id != user.id:
            return jsonify({"error": "El usuario ya existe"}), 409
        user.username = payload["username"]

    if "nombre_completo" in data:
        user.nombre_completo = payload["nombre_completo"]
    if "rol" in data:
        user.rol = payload["rol"]
    if "permisos" in data:
        user.set_permisos(payload["permisos"])
    if "activo" in data:
        if user.id == usuario_actual.id and not payload["activo"]:
            return jsonify({"error": "No puede desactivar su propio usuario"}), 400
        user.activo = payload["activo"]
    if payload["password"]:
        user.password_hash = generate_password_hash(payload["password"])

    db.session.commit()
    return jsonify({"mensaje": "Usuario actualizado", "data": user.to_dict()}), 200


@admin_bp.route("/api/admin/exportar/postulantes", methods=["GET"])
@token_requerido
@permiso_requerido("dashboard_exportar_excel")
def exportar_postulantes(usuario_actual):
    query = aplicar_filtros_postulantes(PostulantePreliminar.query, request.args)
    postulantes = query.order_by(PostulantePreliminar.fecha_registro.desc()).all()
    if not postulantes:
        return jsonify({"error": "No hay postulantes para exportar con esos filtros"}), 404

    rows = [_serializar_postulante_export(post) for post in postulantes]
    buffer = generar_excel_postulantes_completo(rows)
    fecha = datetime.now().strftime("%Y%m%d_%H%M")
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        download_name=f"POSTULANTES_{fecha}.xlsx",
        as_attachment=True,
    )


@admin_bp.route("/api/admin/exportar/cuentas-bancarias", methods=["GET"])
@token_requerido
@permiso_requerido("dashboard_descargar_cuentas")
def exportar_cuentas_bancarias(usuario_actual):
    query = aplicar_filtros_postulantes(PostulantePreliminar.query, request.args)
    postulantes = query.order_by(PostulantePreliminar.fecha_registro.desc()).all()
    postulantes = [post for post in postulantes if post.foto_banco_url]
    if not postulantes:
        return jsonify({"error": "No hay cuentas bancarias cargadas para esos filtros"}), 404

    zip_buffer = io.BytesIO()
    errores = []

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for index, post in enumerate(postulantes, start=1):
            try:
                file_bytes, mime = leer_archivo_bytes(post.foto_banco_url)
                ext = inferir_extension_archivo(post.foto_banco_url, mime)
                nombre = f"{_nombre_archivo_postulante(post)}_{post.dni}{ext}"
                zf.writestr(nombre, file_bytes)
            except Exception as exc:
                errores.append(f"{index}. {post.dni} - {post.apellidos_nombres or post.nombres}: {exc}")

        if errores:
            zf.writestr("ERRORES_DESCARGA.txt", "\n".join(errores).encode("utf-8"))

    zip_buffer.seek(0)
    fecha = datetime.now().strftime("%Y%m%d_%H%M")
    return send_file(
        zip_buffer,
        mimetype="application/zip",
        download_name=f"CUENTAS_BANCARIAS_{fecha}.zip",
        as_attachment=True,
    )
