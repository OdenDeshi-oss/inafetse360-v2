"""
Servicio de almacenamiento de archivos.

Intenta subir a Supabase y, si el host no responde o no está disponible,
guarda el archivo localmente como respaldo para no bloquear el formulario.
"""
import base64
import mimetypes
import os
import uuid
import requests
from flask import current_app
from urllib.parse import urlparse


def subir_imagen(
    base64_data: str,
    carpeta: str,
    nombre_archivo: str,
    *,
    allowed_content_types: set[str] | None = None,
) -> str:
    """
    Sube una imagen en base64 a Supabase Storage usando la API REST directamente.
    Si Supabase falla, guarda el archivo localmente.
    """
    url = current_app.config.get("SUPABASE_URL", "")
    key = current_app.config.get("SUPABASE_KEY", "")
    bucket = current_app.config.get("SUPABASE_BUCKET", "fotos-postulantes")
    content_type, ext, file_bytes = _decode_base64_file(base64_data, allowed_content_types=allowed_content_types)
    path = _build_storage_path(carpeta, nombre_archivo, ext)

    if url and key:
        try:
            upload_url = f"{url}/storage/v1/object/{bucket}/{path}"
            headers = {
                "Authorization": f"Bearer {key}",
                "apikey": key,
                "Content-Type": content_type,
                "x-upsert": "true",
            }

            resp = requests.post(upload_url, headers=headers, data=file_bytes, timeout=30)
            if resp.status_code in (200, 201):
                return f"{url}/storage/v1/object/public/{bucket}/{path}"

            error_msg = resp.text
            print(f"[Supabase] Error upload: {resp.status_code} - {error_msg}")
        except requests.RequestException as exc:
            print(f"[Supabase] Error de conectividad, usando respaldo local: {exc}")
        except Exception as exc:
            print(f"[Supabase] Error inesperado, usando respaldo local: {exc}")
    else:
        print("[Supabase] No configurado, usando respaldo local")

    return _guardar_local(file_bytes, path)


def eliminar_imagen(foto_url: str) -> bool:
    """Elimina una imagen de Supabase Storage."""
    url = current_app.config.get("SUPABASE_URL", "")
    key = current_app.config.get("SUPABASE_KEY", "")
    bucket = current_app.config.get("SUPABASE_BUCKET", "fotos-postulantes")

    if not foto_url:
        return False

    local_path = resolver_archivo_local(foto_url)
    if local_path:
        try:
            if os.path.exists(local_path):
                os.remove(local_path)
            return True
        except Exception as e:
            print(f"[Local Upload] Error delete: {e}")
            return False

    if not url or not key:
        return False

    try:
        # Extraer path del URL
        marker = f"/storage/v1/object/public/{bucket}/"
        if marker in foto_url:
            path = foto_url.split(marker)[1]
        else:
            return False

        delete_url = f"{url}/storage/v1/object/{bucket}/{path}"
        headers = {
            "Authorization": f"Bearer {key}",
            "apikey": key,
        }

        resp = requests.delete(delete_url, headers=headers, timeout=15)
        return resp.status_code in (200, 204)

    except Exception as e:
        print(f"[Supabase] Error delete: {e}")
        return False


def resolver_archivo_local(foto_url: str) -> str | None:
    """Resuelve la ruta local si la URL apunta al respaldo del backend."""
    if not foto_url:
        return None

    upload_folder = current_app.config.get("UPLOAD_FOLDER", "")
    if not upload_folder:
        return None

    marker = "/api/uploads/"
    if foto_url.startswith(marker):
        relative = foto_url.split(marker, 1)[1]
    elif marker in foto_url:
        relative = foto_url.split(marker, 1)[1]
    else:
        return None

    safe_parts = [part for part in relative.replace("\\", "/").split("/") if part not in ("", ".", "..")]
    if not safe_parts:
        return None

    return os.path.join(upload_folder, *safe_parts)


def leer_archivo_bytes(file_url: str) -> tuple[bytes, str | None]:
    """Obtiene bytes de un archivo desde data URL, respaldo local o URL pública."""
    if not file_url:
        raise FileNotFoundError("Archivo no disponible")

    if file_url.startswith("data:"):
        header, b64_data = file_url.split(",", 1)
        mime = header.split(";", 1)[0].replace("data:", "").strip() or None
        return base64.b64decode(b64_data), mime

    local_path = resolver_archivo_local(file_url)
    if local_path and os.path.exists(local_path):
        mime, _ = mimetypes.guess_type(local_path)
        with open(local_path, "rb") as fh:
            return fh.read(), mime

    if file_url.startswith(("http://", "https://")):
        resp = requests.get(file_url, timeout=30)
        resp.raise_for_status()
        return resp.content, resp.headers.get("Content-Type")

    parsed = urlparse(file_url)
    if parsed.scheme == "file" and parsed.path:
        local_path = parsed.path.lstrip("/")
        if os.path.exists(local_path):
            mime, _ = mimetypes.guess_type(local_path)
            with open(local_path, "rb") as fh:
                return fh.read(), mime

    if os.path.exists(file_url):
        mime, _ = mimetypes.guess_type(file_url)
        with open(file_url, "rb") as fh:
            return fh.read(), mime

    raise FileNotFoundError("No se pudo leer el archivo")


def inferir_extension_archivo(file_url: str, mime_type: str | None = None) -> str:
    """Deduce la extensión de un archivo para exportación."""
    parsed = urlparse(file_url or "")
    path = parsed.path or str(file_url or "")
    _, ext = os.path.splitext(path)
    if ext:
        return ext.lower()

    guessed = mimetypes.guess_extension((mime_type or "").split(";", 1)[0].strip())
    if guessed:
        return guessed.lower()

    return ".bin"


def _decode_base64_file(base64_data: str, *, allowed_content_types: set[str] | None = None):
    if "," in base64_data:
        header, data = base64_data.split(",", 1)
    else:
        data = base64_data
        header = ""

    if "image/png" in header:
        content_type = "image/png"
        ext = "png"
    elif "image/jpeg" in header or "image/jpg" in header:
        content_type = "image/jpeg"
        ext = "jpg"
    elif "application/pdf" in header:
        content_type = "application/pdf"
        ext = "pdf"
    else:
        content_type = "image/jpeg"
        ext = "jpg"

    if allowed_content_types and content_type not in allowed_content_types:
        expected = ", ".join(sorted(allowed_content_types))
        raise ValueError(f"Tipo de archivo no permitido. Permitidos: {expected}")

    file_bytes = base64.b64decode(data)
    max_size = int(current_app.config.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024))
    if len(file_bytes) > max_size:
        raise ValueError("El archivo excede el tamaño máximo permitido")

    return content_type, ext, file_bytes


def _build_storage_path(carpeta: str, nombre_archivo: str, ext: str) -> str:
    cleaned_folder = _safe_segment(carpeta or "otros")
    cleaned_name = _safe_segment(nombre_archivo or "archivo")
    unique = uuid.uuid4().hex[:8]
    return f"{cleaned_folder}/{cleaned_name}_{unique}.{ext}"


def _safe_segment(value: str) -> str:
    allowed = []
    for char in str(value):
        if char.isalnum() or char in ("-", "_"):
            allowed.append(char)
        else:
            allowed.append("_")
    cleaned = "".join(allowed).strip("_")
    return cleaned or "archivo"


def _guardar_local(file_bytes: bytes, relative_path: str) -> str:
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "")
    if not upload_folder:
        raise Exception("Carpeta local de uploads no configurada")

    local_path = os.path.join(upload_folder, *relative_path.split("/"))
    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    with open(local_path, "wb") as fh:
        fh.write(file_bytes)

    relative_url = f"/api/uploads/{relative_path.replace(os.sep, '/')}"
    public_api_base_url = str(current_app.config.get("PUBLIC_API_BASE_URL", "") or "").rstrip("/")
    if public_api_base_url:
        return f"{public_api_base_url}{relative_url}"
    return relative_url
