"""
Rutas para procesamiento de fotos.
POST /api/foto/dni - Procesar foto tipo DNI (validar rostro + remover fondo)
POST /api/foto/banco - Subir imagen de cuenta bancaria
"""
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from services.form_access import normalize_dni, validate_public_access_token
from services.supabase_storage import subir_imagen
from services.security import (
    SecurityError,
    build_rate_key,
    enforce_rate_limit,
)

fotos_bp = Blueprint("fotos", __name__)


@fotos_bp.route("/api/foto/dni", methods=["POST"])
def procesar_foto_dni():
    """Recibe foto en base64, valida rostro, remueve fondo y sube a Supabase."""
    data = request.get_json() or {}
    imagen = data.get("imagen", "")
    dni = normalize_dni(data.get("dni", "sin_dni"))

    if not imagen:
        return jsonify({"error": "No se recibió imagen"}), 400

    try:
        enforce_rate_limit(build_rate_key("foto_dni", dni), 10, 3600)
        validate_public_access_token(str(data.get("access_token") or ""), dni=dni)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    try:
        # Intentar procesar con OpenCV (validación de rostro + rembg)
        try:
            from services.photo_processor import procesar_foto_dni as procesar
            resultado = procesar(imagen)

            if not resultado.get("valida"):
                return jsonify({
                    "error": resultado.get("mensaje", "Foto no válida"),
                    "detalles": resultado.get("detalles", [])
                }), 422

            # Subir foto procesada (con fondo removido si disponible)
            foto_final = resultado.get("imagen_procesada", imagen)
            foto_url = subir_imagen(
                foto_final,
                "dni",
                dni,
                allowed_content_types={"image/png", "image/jpeg"},
            )

        except ImportError:
            # Si no hay OpenCV/rembg, subir directamente sin validación
            print("[Foto] OpenCV/rembg no disponible, subiendo sin procesar")
            foto_url = subir_imagen(
                imagen,
                "dni",
                dni,
                allowed_content_types={"image/png", "image/jpeg"},
            )

        return jsonify({"foto_url": foto_url}), 200

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    except Exception as e:
        print(f"[Foto DNI] Error: {e}")
        return jsonify({"error": f"Error al procesar foto: {str(e)}"}), 500


@fotos_bp.route("/api/foto/banco", methods=["POST"])
def subir_foto_banco():
    """Sube imagen de cuenta bancaria a Supabase."""
    data = request.get_json() or {}
    imagen = data.get("imagen", "")
    dni = normalize_dni(data.get("dni", "sin_dni"))

    if not imagen:
        return jsonify({"error": "No se recibió imagen"}), 400

    try:
        enforce_rate_limit(build_rate_key("foto_banco", dni), 10, 3600)
        validate_public_access_token(str(data.get("access_token") or ""), dni=dni)
    except SecurityError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    try:
        foto_url = subir_imagen(
            imagen,
            "banco",
            dni,
            allowed_content_types={"image/png", "image/jpeg", "application/pdf"},
        )
        return jsonify({"foto_banco_url": foto_url}), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    except Exception as e:
        print(f"[Foto Banco] Error: {e}")
        return jsonify({"error": f"Error al subir imagen: {str(e)}"}), 500


@fotos_bp.route("/api/uploads/<path:filename>", methods=["GET"])
def servir_upload_local(filename):
    """Sirve archivos locales usados como respaldo cuando Supabase no está disponible."""
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "")
    if not upload_folder:
        return jsonify({"error": "Carpeta de uploads no configurada"}), 500
    return send_from_directory(upload_folder, filename, as_attachment=False)
