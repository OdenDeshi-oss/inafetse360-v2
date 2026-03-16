"""
Procesador de fotos tipo DNI.
Valida: rostro detectado, centrado, sin lentes.
Remueve fondo si rembg está disponible.
"""
import base64
import io
import numpy as np
import cv2

# Intentar importar rembg
try:
    from rembg import remove as rembg_remove
    REMBG_DISPONIBLE = True
except ImportError:
    REMBG_DISPONIBLE = False
    print("[Photo] rembg no disponible, fotos se subirán sin remover fondo")

# Cargar clasificadores Haar
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")


def _base64_to_cv2(base64_str: str):
    """Convierte base64 string a imagen OpenCV."""
    # Remover header si existe (data:image/jpeg;base64,)
    if "," in base64_str:
        base64_str = base64_str.split(",", 1)[1]

    img_bytes = base64.b64decode(base64_str)
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return img


def _cv2_to_base64(img, fmt: str = "jpg") -> str:
    """Convierte imagen OpenCV a base64 string con header."""
    fmt = (fmt or "jpg").lower()
    if fmt == "png":
        ext = ".png"
        mime = "image/png"
        params = []
    else:
        ext = ".jpg"
        mime = "image/jpeg"
        params = [cv2.IMWRITE_JPEG_QUALITY, 90]

    _, buffer = cv2.imencode(ext, img, params)
    b64 = base64.b64encode(buffer).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def procesar_foto_dni(base64_imagen: str) -> dict:
    """
    Procesa una foto tipo DNI:
    1. Valida que haya exactamente un rostro
    2. Valida posición centrada
    3. Detecta lentes
    4. Remueve fondo si es posible
    """
    detalles = []

    try:
        img = _base64_to_cv2(base64_imagen)
    except Exception as e:
        return {"valida": False, "mensaje": "No se pudo leer la imagen", "detalles": [str(e)]}

    if img is None:
        return {"valida": False, "mensaje": "Imagen inválida", "detalles": []}

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Detectar rostros
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(int(w * 0.15), int(h * 0.15)))

    if len(faces) == 0:
        return {"valida": False, "mensaje": "No se detectó un rostro. Asegúrese de mirar directamente a la cámara con buena iluminación.", "detalles": ["Sin rostro detectado"]}

    if len(faces) > 1:
        return {"valida": False, "mensaje": "Se detectó más de un rostro. Solo debe aparecer una persona.", "detalles": ["Múltiples rostros"]}

    fx, fy, fw, fh = faces[0]

    # 2. Verificar posición centrada
    face_center_x = (fx + fw / 2) / w
    face_center_y = (fy + fh / 2) / h

    if face_center_x < 0.25 or face_center_x > 0.75:
        detalles.append("Rostro no centrado horizontalmente")
    if face_center_y < 0.15 or face_center_y > 0.70:
        detalles.append("Rostro no centrado verticalmente")

    # 3. Verificar tamaño mínimo del rostro
    face_ratio = (fw * fh) / (w * h)
    if face_ratio < 0.04:
        detalles.append("Rostro muy pequeño, acérquese a la cámara")

    # 4. Detectar lentes (análisis de bordes en zona de ojos)
    roi_gray = gray[fy:fy + fh, fx:fx + fw]
    eyes = eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=4, minSize=(int(fw * 0.12), int(fh * 0.08)))

    if len(eyes) >= 2:
        # Analizar densidad de bordes en zona de ojos
        for (ex, ey, ew, eh) in eyes[:2]:
            eye_roi = roi_gray[ey:ey + eh, ex:ex + ew]
            if eye_roi.size > 0:
                edges = cv2.Canny(eye_roi, 50, 150)
                edge_density = np.sum(edges > 0) / edges.size
                if edge_density > 0.22:
                    detalles.append("Posible uso de lentes detectado. Retírelos para la foto.")
                    break

    if detalles:
        return {"valida": False, "mensaje": "La foto no cumple los requisitos", "detalles": detalles}

    # 5. Remover fondo si rembg está disponible
    imagen_final = base64_imagen
    if REMBG_DISPONIBLE:
        try:
            # Remover header
            b64_data = base64_imagen.split(",", 1)[1] if "," in base64_imagen else base64_imagen
            img_bytes = base64.b64decode(b64_data)
            result_bytes = rembg_remove(img_bytes)

            # Convertir resultado a base64 con fondo blanco
            nparr = np.frombuffer(result_bytes, np.uint8)
            img_result = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)

            if img_result is not None and img_result.shape[2] == 4:
                # Mantener transparencia para que luego el fotocheck pueda
                # recortar mejor el espacio en blanco superior.
                imagen_final = _cv2_to_base64(img_result, fmt="png")
            else:
                imagen_final = _cv2_to_base64(img_result if img_result is not None else img)
        except Exception as e:
            print(f"[Photo] rembg error: {e}, subiendo sin remover fondo")
            imagen_final = base64_imagen

    return {
        "valida": True,
        "mensaje": "Foto válida",
        "detalles": [],
        "imagen_procesada": imagen_final,
    }
