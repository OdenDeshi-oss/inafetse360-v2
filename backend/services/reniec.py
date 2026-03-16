"""
Servicio de consulta de datos por DNI (API leder-data).
v4c: POST, datos en result, sexo/estadoCivil como texto.
"""
import requests
from flask import current_app


def consultar_datos(dni: str) -> dict | None:
    """Consulta datos de un ciudadano por DNI."""
    api_url = current_app.config.get("RENIEC_API_URL", "")
    api_token = current_app.config.get("RENIEC_TOKEN", "")

    if not api_url or not api_token:
        print("[API] URL o Token no configurado")
        return None

    try:
        payload = {
            "dni": dni,
            "source": "database",
            "token": api_token
        }
        resp = requests.post(api_url, json=payload, timeout=10)

        if resp.status_code != 200:
            print(f"[API] Error {resp.status_code}")
            return None

        data = resp.json()
        if not data or data.get("message") != "found data":
            print(f"[API] No encontrado: {data.get('message', '')}")
            return None

        # Los datos están dentro de "result"
        r = data.get("result", {})
        if not r:
            return None

        resultado = {
            "apellido_paterno": r.get("apePaterno", ""),
            "apellido_materno": r.get("apeMaterno", ""),
            "nombres": r.get("preNombres", ""),
            "apellidos_nombres": f"{r.get('apePaterno', '')} {r.get('apeMaterno', '')}, {r.get('preNombres', '')}",
        }

        # Fecha nacimiento DD/MM/YYYY → YYYY-MM-DD
        fe_nac = r.get("feNacimiento", "")
        if fe_nac and "/" in fe_nac:
            partes = fe_nac.split("/")
            if len(partes) == 3:
                resultado["fecha_nacimiento"] = f"{partes[2]}-{partes[1]}-{partes[0]}"

        # Dirección
        resultado["direccion"] = r.get("desDireccion", "")
        resultado["departamento"] = r.get("depaDireccion", "")
        resultado["provincia"] = r.get("provDireccion", "")
        resultado["distrito"] = r.get("distDireccion", "")

        # Sexo viene como texto: "FEMENINO", "MASCULINO"
        sexo_raw = r.get("sexo", "").upper().strip()
        if sexo_raw in ("FEMENINO", "MASCULINO"):
            resultado["sexo"] = sexo_raw
        else:
            resultado["sexo"] = ""

        # Estado civil viene como texto: "SOLTERO", "CASADO", etc.
        ec_raw = r.get("estadoCivil", "").upper().strip()
        if ec_raw:
            resultado["estado_civil"] = ec_raw

        return resultado

    except requests.Timeout:
        print("[API] Timeout")
        return None
    except Exception as e:
        print(f"[API] Error: {e}")
        return None