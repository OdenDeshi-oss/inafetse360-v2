"""
Rutas de autenticación.
"""
import jwt
import datetime
from functools import wraps
from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash
from config import Config
from models.auth import AdminUsuario, PERMISOS_DISPONIBLES, ROLES_PREDETERMINADOS
from services.security import (
    build_rate_key,
    enforce_rate_limit,
    SecurityError,
)

auth_bp = Blueprint("auth", __name__)


def _usuario_payload(usuario):
    return {
        "id": usuario.id,
        "username": usuario.username,
        "nombre": usuario.nombre_completo,
        "nombre_completo": usuario.nombre_completo,
        "rol": usuario.rol or "PERSONALIZADO",
        "permisos": usuario.permisos_lista(),
    }


def token_requerido(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]

        if not token:
            return jsonify({"error": "Token requerido"}), 401

        try:
            data = jwt.decode(token, Config.SECRET_KEY, algorithms=["HS256"])
            usuario = AdminUsuario.query.get(data["user_id"])
            if not usuario or not usuario.activo:
                return jsonify({"error": "Usuario inválido"}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token inválido"}), 401

        return f(usuario, *args, **kwargs)

    return decorated


def permiso_requerido(*permisos):
    def decorator(f):
        @wraps(f)
        def decorated(usuario_actual, *args, **kwargs):
            faltantes = [perm for perm in permisos if not usuario_actual.tiene_permiso(perm)]
            if faltantes:
                return jsonify({
                    "error": "No tiene permisos para esta acción",
                    "faltantes": faltantes,
                }), 403
            return f(usuario_actual, *args, **kwargs)
        return decorated
    return decorator


def obtener_catalogo_permisos():
    return {
        "roles": [
            {"key": key, "label": key.replace("_", " ").title(), "permisos": perms}
            for key, perms in ROLES_PREDETERMINADOS.items()
        ],
        "permisos": PERMISOS_DISPONIBLES,
    }


@auth_bp.route("/api/login", methods=["POST"])
def login():
    try:
        enforce_rate_limit(build_rate_key("login"), 5, 60)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    data = request.get_json()
    if not data:
        return jsonify({"error": "Datos no proporcionados"}), 400

    # Manejar formatos distintos del frontend
    username = data.get("username", "")
    password = data.get("password", "")

    # Si username es un dict, el frontend envió el objeto completo dentro de username
    if isinstance(username, dict):
        password = username.get("password", "")
        username = username.get("username", "")

    username = str(username).strip()
    password = str(password).strip()

    if not username or not password:
        return jsonify({"error": "Usuario y contraseña requeridos"}), 400

    usuario = AdminUsuario.query.filter_by(username=username, activo=True).first()
    if not usuario:
        return jsonify({"error": "Credenciales inválidas"}), 401

    if not check_password_hash(usuario.password_hash, password):
        return jsonify({"error": "Credenciales inválidas"}), 401

    token = jwt.encode(
        {
            "user_id": usuario.id,
            "username": usuario.username,
            "exp": datetime.datetime.utcnow() + Config.JWT_ACCESS_TOKEN_EXPIRES,
        },
        Config.SECRET_KEY,
        algorithm="HS256",
    )

    return jsonify({
        "token": token,
        "usuario": _usuario_payload(usuario),
    }), 200


@auth_bp.route("/api/auth/verificar", methods=["GET"])
@token_requerido
def verificar(usuario_actual):
    return jsonify({
        "valido": True,
        "usuario": _usuario_payload(usuario_actual),
    }), 200
