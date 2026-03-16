"""
Validaciones del formulario de postulante v4.
"""
import re
from datetime import date, datetime


def calcular_edad(fecha_nacimiento: date) -> int:
    hoy = date.today()
    edad = hoy.year - fecha_nacimiento.year
    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    return edad


def validar_correo(correo: str) -> str | None:
    if not correo or not correo.strip():
        return "Correo electronico obligatorio"
    c = correo.strip().lower()
    if " " in c:
        return "No debe contener espacios"
    if "@" not in c:
        return "Debe contener @"
    partes = c.split("@")
    if len(partes) != 2 or not partes[0] or not partes[1]:
        return "Formato invalido"
    if ".." in c:
        return "Correo no puede tener puntos consecutivos"
    if partes[0].startswith(".") or partes[0].endswith("."):
        return "Nombre de correo invalido"
    dominio = partes[1]
    if "." not in dominio:
        return "Dominio incompleto"
    if dominio.startswith(".") or dominio.endswith(".") or dominio.startswith("-") or dominio.endswith("-"):
        return "Dominio invalido"
    ext = dominio.split(".")[-1]
    if len(ext) < 2:
        return "Extension de dominio invalida"
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", c):
        return "Formato de correo invalido"
    return None


def validar_postulante(data: dict) -> list:
    errores = []

    # DNI
    dni = data.get("dni", "")
    nacionalidad = data.get("nacionalidad", "PERUANA").upper()
    if nacionalidad == "PERUANA":
        if not re.match(r"^\d{8}$", dni):
            errores.append("DNI peruano debe tener 8 digitos")
    else:
        if not re.match(r"^\d{9}$", dni):
            errores.append("Documento extranjero debe tener 9 digitos")

    # Apellidos y nombres
    if not data.get("apellido_paterno") or len(data["apellido_paterno"].strip()) < 2:
        errores.append("Apellido paterno obligatorio")
    if not data.get("apellido_materno") or len(data["apellido_materno"].strip()) < 2:
        errores.append("Apellido materno obligatorio")
    if not data.get("nombres") or len(data["nombres"].strip()) < 2:
        errores.append("Nombres obligatorio")

    # Fecha nacimiento
    fecha_nac = data.get("fecha_nacimiento")
    if not fecha_nac:
        errores.append("Fecha de nacimiento obligatoria")
    else:
        try:
            fn = datetime.strptime(fecha_nac, "%Y-%m-%d").date()
            if fn > date.today():
                errores.append("Fecha no puede ser futura")
            elif calcular_edad(fn) < 18:
                errores.append("Debe ser mayor de 18")
        except ValueError:
            errores.append("Formato de fecha invalido")

    # Direccion
    direccion = data.get("direccion", "")
    if not direccion or len(direccion.strip()) == 0:
        errores.append("Direccion obligatoria")
    elif len(direccion) > 50:
        errores.append("Direccion maximo 50 caracteres")

    if not data.get("departamento") or len(data["departamento"].strip()) == 0:
        errores.append("Departamento obligatorio")
    if not data.get("provincia") or len(data["provincia"].strip()) == 0:
        errores.append("Provincia obligatoria")
    if not data.get("distrito_id"):
        errores.append("Distrito obligatorio")

    # Celular
    celular = data.get("celular", "")
    if not re.match(r"^\d{9}$", celular):
        errores.append("Celular debe tener 9 digitos")
    cel2 = data.get("celular_secundario", "")
    if cel2 and not re.match(r"^\d{9}$", cel2):
        errores.append("Celular secundario debe tener 9 digitos")

    # Correo OBLIGATORIO
    err_correo = validar_correo(data.get("correo", ""))
    if err_correo:
        errores.append(err_correo)

    # Catalogos
    if not data.get("estado_civil_id"):
        errores.append("Estado civil obligatorio")
    if not data.get("sexo_id"):
        errores.append("Sexo obligatorio")
    if not data.get("grado_instruccion_id"):
        errores.append("Grado de instruccion obligatorio")
    if not data.get("talla_camisa_id"):
        errores.append("Talla de camisa obligatoria")
    if not data.get("talla_pantalon_id"):
        errores.append("Talla de pantalon obligatoria")
    if not data.get("talla_calzado_id"):
        errores.append("Talla de calzado obligatoria")

    # Pensionario
    pension_sit = data.get("pension_situacion", "")
    if not pension_sit:
        errores.append("Situacion pensionaria obligatoria")
    elif pension_sit == "PRIMER_TRABAJO":
        if data.get("pension_tipo") not in ("ONP", "AFP"):
            errores.append("Debe seleccionar ONP o AFP")

    # Cuenta bancaria
    banco_modo = data.get("banco_modo", "")
    if not banco_modo:
        errores.append("Seleccione una opcion de cuenta bancaria")
    if not data.get("banco_id"):
        errores.append("Banco obligatorio")
    if banco_modo == "CUENTA_PROPIA" and not data.get("foto_banco_url"):
        errores.append("Debe adjuntar imagen o PDF de la cuenta bancaria")

    # Experiencia laboral
    if not data.get("puesto") or len(data["puesto"].strip()) < 2:
        errores.append("Puesto es obligatorio")
    if not data.get("empresa") or len(data["empresa"].strip()) < 2:
        errores.append("Empresa es obligatoria")
    if not data.get("tiempo_trabajo") or len(data["tiempo_trabajo"].strip()) < 1:
        errores.append("Tiempo de trabajo es obligatorio")

    # Contacto emergencia
    if not data.get("contacto_nombre") or len(data["contacto_nombre"].strip()) < 3:
        errores.append("Nombre del contacto obligatorio")
    if not data.get("contacto_parentesco"):
        errores.append("Parentesco obligatorio")
    contacto_cel = data.get("contacto_celular", "")
    if not re.match(r"^\d{9}$", contacto_cel):
        errores.append("Celular del contacto debe tener 9 digitos")

    return errores
