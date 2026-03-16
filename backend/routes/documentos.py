"""
Rutas para generación de documentos v5.
- DJ Autorización (PDF, 2 páginas: correo+banco+pensión + cartas compromiso)
- Contrato de Trabajo (DOCX desde plantilla)
- Compromiso de Conformidad (DOCX desde plantilla)

Flujo:
1. Admin sube Excel (DNI, FECHA_INICIO, UNIDAD, DIRECCION_UNIDAD, HORARIO)
2. Backend cruza DNI con BD y retorna datos fusionados
3. Admin selecciona docs → genera individual o masivo

→ Copiar a: backend/routes/documentos.py

Dependencias: pip install reportlab openpyxl docxtpl python-docx docxcompose
"""
import io
import os
import zipfile
import tempfile
import calendar
import re
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, current_app
from db import db
from models.postulantes import PostulantePreliminar
from routes.auth import token_requerido, permiso_requerido

# PDF DJ
from services.pdf_dj import generar_dj_pdf, generar_dj_masivo_pdf
from services.pptx_fotocheck import (
    generar_fotocheck_pptx,
    generar_fotocheck_masivo_pptx,
    generar_fotocheck_amarillo_masivo_pptx,
)

# DOCX
try:
    from docxtpl import DocxTemplate
    from docx import Document
    from docxcompose.composer import Composer
    from docx.enum.text import WD_BREAK
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False
    print("[WARN] docxtpl/docxcompose no instalado. Contratos DOCX no disponibles.")
    print("       pip install docxtpl python-docx docxcompose")

# Excel (openpyxl - sin pandas)
try:
    from openpyxl import Workbook, load_workbook
    HAS_EXCEL = True
except ImportError:
    HAS_EXCEL = False
    print("[WARN] openpyxl no instalado. Carga de Excel no disponible.")
    print("       pip install openpyxl")


documentos_bp = Blueprint("documentos", __name__)

# Carpeta de plantillas DOCX
TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")

MESES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
    5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
    9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
}

FOTOCHECK_AMARILLO_PATTERNS = [
    (re.compile(r"^\s*nombre\s+del\s+trabajador\s*:?\s*(.*)$", re.IGNORECASE), "nombre_trabajador"),
    (re.compile(r"^\s*dni\s*:?\s*(.*)$", re.IGNORECASE), "dni"),
    (re.compile(r"^\s*cargo(?:\s+actual)?\s*:?\s*(.*)$", re.IGNORECASE), "cargo_actual"),
    (re.compile(r"^\s*(?:autorizaci[oó]n|autorizado)\s*:?\s*(.*)$", re.IGNORECASE), "autorizacion"),
    (re.compile(r"^\s*(?:fecha(?:\s+de)?\s+vigencia|vigencia)\s*:?\s*(.*)$", re.IGNORECASE), "fecha_vigencia"),
]

APELLIDO_CONECTORES = {
    "DA", "DAS", "DE", "DEL", "DI", "LA", "LAS", "LE", "LES", "LOS",
    "MAC", "MC", "SAN", "SANTA", "VAN", "VON", "Y",
}

DOCUMENTO_PERMISOS = {
    "dj": "documentos_dj",
    "contrato": "documentos_contrato",
    "compromiso": "documentos_compromiso",
    "fotocheck": "documentos_fotocheck",
}


# ══════════════════════════════════════════════════════
# UTILIDADES
# ══════════════════════════════════════════════════════

def _calc_end_date(dt):
    """Calcula fecha fin de contrato (misma lógica que app desktop)."""
    add = 2 if dt.day <= 2 else 3
    m = dt.month - 1 + add
    y = dt.year + m // 12
    mo = m % 12 + 1
    day = calendar.monthrange(y, mo)[1]
    return datetime(y, mo, day)


def _fecha_texto(dt):
    """Convierte fecha a texto: '15 de marzo de 2026'."""
    return f"{dt.day} de {MESES[dt.month]} de {dt.year}"


def _postulante_to_dict(post):
    """Convierte postulante a dict con descripciones de catálogos."""
    d = post.to_dict()
    # Agregar descripciones de relaciones si existen
    if hasattr(post, 'banco_rel') and post.banco_rel:
        d['banco'] = post.banco_rel.descripcion
    if hasattr(post, 'sexo_rel') and post.sexo_rel:
        d['sexo'] = post.sexo_rel.descripcion
    if hasattr(post, 'estado_civil_rel') and post.estado_civil_rel:
        d['estado_civil'] = post.estado_civil_rel.descripcion
    if hasattr(post, 'distrito_rel') and post.distrito_rel:
        d['distrito'] = post.distrito_rel.descripcion
    if hasattr(post, 'talla_camisa_rel') and post.talla_camisa_rel:
        d['talla_camisa'] = post.talla_camisa_rel.descripcion
    if hasattr(post, 'talla_pantalon_rel') and post.talla_pantalon_rel:
        d['talla_pantalon'] = post.talla_pantalon_rel.descripcion
    if hasattr(post, 'talla_calzado_rel') and post.talla_calzado_rel:
        d['talla_calzado'] = post.talla_calzado_rel.descripcion
    if hasattr(post, 'grado_instruccion_rel') and post.grado_instruccion_rel:
        d['grado_instruccion'] = post.grado_instruccion_rel.descripcion
    return d


def _build_nombre_contrato(data):
    """Arma nombre completo para contrato."""
    ap = data.get("apellido_paterno", "")
    am = data.get("apellido_materno", "")
    n = data.get("nombres", "")
    full = f"{ap} {am} {n}".strip()
    return full or data.get("apellidos_nombres", "SIN NOMBRE")


def _compact_spaces(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _normalize_dni(value):
    return re.sub(r"\D+", "", str(value or ""))


def _build_nombre_natural(data):
    parts = [
        _compact_spaces(data.get("nombres")),
        _compact_spaces(data.get("apellido_paterno")),
        _compact_spaces(data.get("apellido_materno")),
    ]
    full = " ".join(part for part in parts if part).strip()
    return full or _compact_spaces(data.get("nombre_trabajador"))


def _build_apellidos_nombres(data):
    apellidos = " ".join(
        part for part in [
            _compact_spaces(data.get("apellido_paterno")),
            _compact_spaces(data.get("apellido_materno")),
        ]
        if part
    ).strip()
    nombres = _compact_spaces(data.get("nombres"))
    if apellidos and nombres:
        return f"{apellidos}, {nombres}"
    return apellidos or nombres or _compact_spaces(data.get("nombre_trabajador"))


def _append_multiline_value(previous, value):
    cleaned = _compact_spaces(value)
    if not cleaned:
        return previous or ""
    if not previous:
        return cleaned
    return f"{previous} {cleaned}".strip()


def _match_fotocheck_amarillo_label(line):
    for pattern, key in FOTOCHECK_AMARILLO_PATTERNS:
        match = pattern.match(line)
        if match:
            return key, _compact_spaces(match.group(1))
    return None, ""


def _take_surname_group(tokens, end_index):
    group = [tokens[end_index]]
    idx = end_index - 1
    while idx >= 0 and tokens[idx] in APELLIDO_CONECTORES:
        group.insert(0, tokens[idx])
        idx -= 1
    return group, idx


def _split_full_name_guess(full_name):
    text = _compact_spaces(full_name).upper()
    if not text:
        return "", "", ""

    tokens = text.split()
    if len(tokens) == 1:
        return tokens[0], "", ""
    if len(tokens) == 2:
        return tokens[0], tokens[1], ""

    last_group, idx = _take_surname_group(tokens, len(tokens) - 1)
    if idx < 0:
        return text, "", ""

    second_group = []
    if idx >= 0:
        second_group, idx = _take_surname_group(tokens, idx)
        if second_group and second_group[0] in APELLIDO_CONECTORES and idx >= 1 and tokens[idx] not in APELLIDO_CONECTORES:
            second_group.insert(0, tokens[idx])
            idx -= 1

    nombres = " ".join(tokens[:idx + 1]).strip()
    apellido_paterno = " ".join(second_group).strip()
    apellido_materno = " ".join(last_group).strip()

    if not nombres:
        cut = max(1, len(tokens) // 2)
        nombres = " ".join(tokens[:cut]).strip()
        restante = tokens[cut:]
        if restante:
            apellido_paterno = " ".join(restante[:-1]).strip()
            apellido_materno = restante[-1]

    return nombres, apellido_paterno, apellido_materno


def _parse_fotocheck_amarillo_text(text):
    records = []
    current = {}
    active_key = None

    for raw_line in str(text or "").splitlines():
        line = _compact_spaces(raw_line)
        if not line:
            continue

        key, inline_value = _match_fotocheck_amarillo_label(line)
        if key:
            if key == "nombre_trabajador" and any(_compact_spaces(v) for v in current.values()):
                records.append(current)
                current = {}
            active_key = key
            current.setdefault(key, "")
            if inline_value:
                current[key] = _append_multiline_value(current.get(key), inline_value)
            continue

        if active_key:
            current[active_key] = _append_multiline_value(current.get(active_key), line)

    if any(_compact_spaces(v) for v in current.values()):
        records.append(current)

    return [
        {
            "nombre_trabajador": _compact_spaces(item.get("nombre_trabajador")),
            "dni": _normalize_dni(item.get("dni")),
            "cargo_actual": _compact_spaces(item.get("cargo_actual")),
            "autorizacion": _compact_spaces(item.get("autorizacion")),
            "fecha_vigencia": _compact_spaces(item.get("fecha_vigencia")),
        }
        for item in records
        if any(_compact_spaces(v) for v in item.values())
    ]


def _build_fotocheck_amarillo_record(index, raw, post):
    payload = _postulante_to_dict(post) if post else {}
    if post:
        nombres = _compact_spaces(payload.get("nombres"))
        apellido_paterno = _compact_spaces(payload.get("apellido_paterno"))
        apellido_materno = _compact_spaces(payload.get("apellido_materno"))
    else:
        nombres, apellido_paterno, apellido_materno = _split_full_name_guess(raw.get("nombre_trabajador"))

    generation_item = {
        "dni": raw.get("dni", ""),
        "nombres": nombres,
        "apellido_paterno": apellido_paterno,
        "apellido_materno": apellido_materno,
        "apellidos_nombres": payload.get("apellidos_nombres") or _build_apellidos_nombres({
            "nombres": nombres,
            "apellido_paterno": apellido_paterno,
            "apellido_materno": apellido_materno,
            "nombre_trabajador": raw.get("nombre_trabajador"),
        }),
        "foto_url": payload.get("foto_url", ""),
        "cargo_actual": raw.get("cargo_actual", ""),
        "autorizacion": raw.get("autorizacion", ""),
        "fecha_vigencia": raw.get("fecha_vigencia", ""),
    }

    encontrado = bool(post)
    foto_encontrada = bool(generation_item.get("foto_url"))
    dni_valido = len(generation_item["dni"]) == 8
    nombre_resuelto = _build_nombre_natural({
        **generation_item,
        "nombre_trabajador": raw.get("nombre_trabajador"),
    })

    observaciones = []
    if not dni_valido:
        observaciones.append("DNI inválido")
    if not encontrado:
        observaciones.append("No encontrado en BD")
    if encontrado and not foto_encontrada:
        observaciones.append("Sin foto registrada")
    if not generation_item["cargo_actual"]:
        observaciones.append("Falta cargo actual")
    if not generation_item["autorizacion"]:
        observaciones.append("Falta autorización")
    if not generation_item["fecha_vigencia"]:
        observaciones.append("Falta fecha de vigencia")

    if not dni_valido:
        status = "error"
        estado = "DNI inválido"
    elif encontrado and foto_encontrada:
        status = "ok"
        estado = "Listo"
    elif encontrado:
        status = "warning"
        estado = "Sin foto, saldrá placeholder"
    else:
        status = "warning"
        estado = "No encontrado, saldrá plantilla"

    puede_generar = dni_valido and bool(nombre_resuelto)

    return {
        "idx": index,
        "dni": generation_item["dni"],
        "nombre_input": raw.get("nombre_trabajador", ""),
        "nombre_resuelto": nombre_resuelto,
        "cargo_actual": generation_item["cargo_actual"],
        "autorizacion": generation_item["autorizacion"],
        "fecha_vigencia": generation_item["fecha_vigencia"],
        "encontrado": encontrado,
        "foto_encontrada": foto_encontrada,
        "puede_generar": puede_generar,
        "status": status,
        "estado": estado,
        "observaciones": observaciones,
        **generation_item,
    }


def _resolve_fotocheck_amarillo_records(text):
    raw_records = _parse_fotocheck_amarillo_text(text)
    if not raw_records:
        return []

    valid_dnis = sorted({item["dni"] for item in raw_records if len(item.get("dni", "")) == 8})
    posts_by_dni = {}
    if valid_dnis:
        posts = PostulantePreliminar.query.filter(PostulantePreliminar.dni.in_(valid_dnis)).all()
        posts_by_dni = {post.dni: post for post in posts}

    return [
        _build_fotocheck_amarillo_record(index, raw, posts_by_dni.get(raw.get("dni")))
        for index, raw in enumerate(raw_records, start=1)
    ]


def _sanitize_fotocheck_amarillo_item(item):
    nombres = _compact_spaces(item.get("nombres"))
    apellido_paterno = _compact_spaces(item.get("apellido_paterno"))
    apellido_materno = _compact_spaces(item.get("apellido_materno"))

    if not any([nombres, apellido_paterno, apellido_materno]):
        nombres, apellido_paterno, apellido_materno = _split_full_name_guess(
            item.get("nombre_resuelto") or item.get("nombre_input")
        )

    return {
        "dni": _normalize_dni(item.get("dni")),
        "nombres": nombres,
        "apellido_paterno": apellido_paterno,
        "apellido_materno": apellido_materno,
        "apellidos_nombres": _compact_spaces(item.get("apellidos_nombres")) or _build_apellidos_nombres({
            "nombres": nombres,
            "apellido_paterno": apellido_paterno,
            "apellido_materno": apellido_materno,
            "nombre_trabajador": item.get("nombre_input"),
        }),
        "foto_url": _compact_spaces(item.get("foto_url")),
        "cargo_actual": _compact_spaces(item.get("cargo_actual")),
        "autorizacion": _compact_spaces(item.get("autorizacion")),
        "fecha_vigencia": _compact_spaces(item.get("fecha_vigencia")),
    }


# ══════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════

@documentos_bp.route("/api/documentos/tipos", methods=["GET"])
@token_requerido
@permiso_requerido("documentos_ver")
def listar_tipos(usuario_actual):
    """Lista tipos de documentos disponibles."""
    tipos = [
        {"key": "dj", "label": "DJ Autorización (Correo + Banco + Pensión + Cartas)", "pages": 2},
        {"key": "fotocheck", "label": "Fotocheck Limtek (PPTX)", "pages": 2},
        {"key": "contrato", "label": "Contrato de Trabajo", "requiere_excel": True},
        {"key": "compromiso", "label": "Compromiso de Conformidad", "requiere_excel": True},
    ]
    return jsonify(tipos), 200


@documentos_bp.route("/api/documentos/plantilla-excel", methods=["GET"])
@token_requerido
@permiso_requerido("documentos_contrato")
def descargar_plantilla_excel(usuario_actual):
    """Descarga plantilla Excel para carga de datos de contratos."""
    if not HAS_EXCEL:
        return jsonify({"error": "openpyxl no instalado"}), 500

    wb = Workbook()
    ws = wb.active
    ws.title = "Datos"

    # Headers
    headers = ["DNI", "APELLIDOS_NOMBRES", "FECHA_INICIO", "UNIDAD", "DIRECCION_UNIDAD", "HORARIO"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = cell.font.copy(bold=True)

    ids_param = request.args.get("ids", "").strip()
    ids = []
    if ids_param:
        ids = [int(x.strip()) for x in ids_param.split(",") if x.strip().isdigit()]

    filas_prefill = []
    if ids:
        postulantes = PostulantePreliminar.query.filter(
            PostulantePreliminar.id.in_(ids)
        ).all()
        postulantes_por_id = {p.id: p for p in postulantes}

        for pid in ids:
            post = postulantes_por_id.get(pid)
            if not post:
                continue

            pdata = _postulante_to_dict(post)
            filas_prefill.append([
                pdata.get("dni", ""),
                pdata.get("apellidos_nombres") or _build_nombre_contrato(pdata),
                "",
                "",
                "",
                "",
            ])

    if filas_prefill:
        for row_idx, valores in enumerate(filas_prefill, start=2):
            for col, value in enumerate(valores, 1):
                ws.cell(row=row_idx, column=col, value=value)
    else:
        # Fila ejemplo
        ejemplo = [
            "12345678",
            "PEREZ GOMEZ, JUAN CARLOS",
            "01/03/2026",
            "SEDE CENTRAL",
            "Av. Los Faisanes 420, Chorrillos",
            "L-V 7:00-16:00",
        ]
        for col, v in enumerate(ejemplo, 1):
            ws.cell(row=2, column=col, value=v)

    # Ajustar anchos
    widths = [12, 34, 15, 25, 45, 20]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i)].width = w

    ws.freeze_panes = "A2"

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    nombre = "PLANTILLA_CONTRATOS_SELECCIONADOS.xlsx" if filas_prefill else "PLANTILLA_CONTRATOS.xlsx"
    return send_file(buffer, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     download_name=nombre, as_attachment=True)


@documentos_bp.route("/api/documentos/cargar-excel", methods=["POST"])
@token_requerido
@permiso_requerido("documentos_contrato")
def cargar_excel(usuario_actual):
    """
    Recibe Excel con columnas: DNI, FECHA_INICIO, UNIDAD, DIRECCION_UNIDAD, HORARIO.
    Cruza cada DNI con la BD y retorna datos fusionados.
    """
    if not HAS_EXCEL:
        return jsonify({"error": "openpyxl no instalado en el servidor"}), 500

    if "archivo" not in request.files:
        return jsonify({"error": "No se envió archivo"}), 400

    file = request.files["archivo"]
    if not file.filename.endswith((".xlsx", ".xls")):
        return jsonify({"error": "Solo archivos .xlsx o .xls"}), 400

    try:
        wb = load_workbook(file, data_only=True)
        ws = wb.active
    except Exception as e:
        return jsonify({"error": f"Error al leer Excel: {str(e)}"}), 400

    # Leer headers de primera fila
    headers = [str(cell.value or "").strip().upper() for cell in ws[1]]

    required = ["DNI", "FECHA_INICIO", "UNIDAD", "DIRECCION_UNIDAD", "HORARIO"]
    missing = [c for c in required if c not in headers]
    if missing:
        return jsonify({"error": f"Columnas faltantes: {', '.join(missing)}"}), 400

    # Índices de columnas
    col_idx = {h: i for i, h in enumerate(headers)}

    # Cruzar con BD
    resultados = []
    errores = []

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or all(v is None for v in row):
            continue

        dni = str(row[col_idx["DNI"]] or "").strip()
        if not dni or len(dni) != 8 or not dni.isdigit():
            errores.append({"dni": dni, "error": "DNI inválido"})
            continue

        post = PostulantePreliminar.query.filter_by(dni=dni).first()
        if not post:
            errores.append({"dni": dni, "error": "No encontrado en BD"})
            continue

        pdata = _postulante_to_dict(post)

        # Parsear fecha
        fecha_raw = row[col_idx["FECHA_INICIO"]]
        try:
            if isinstance(fecha_raw, datetime):
                dt_inicio = fecha_raw
            elif isinstance(fecha_raw, str):
                fecha_str = fecha_raw.strip()
                if "/" in fecha_str:
                    dt_inicio = datetime.strptime(fecha_str, "%d/%m/%Y")
                elif "-" in fecha_str:
                    dt_inicio = datetime.strptime(fecha_str, "%Y-%m-%d")
                else:
                    raise ValueError(f"Formato no reconocido: {fecha_str}")
            else:
                raise ValueError(f"Tipo no esperado: {type(fecha_raw)}")
        except Exception:
            errores.append({"dni": dni, "error": f"Fecha inválida: {fecha_raw}"})
            continue

        dt_fin = _calc_end_date(dt_inicio)

        pdata.update({
            "excel_fecha_inicio": dt_inicio.strftime("%d/%m/%Y"),
            "excel_fecha_fin": dt_fin.strftime("%d/%m/%Y"),
            "excel_fecha_texto": _fecha_texto(dt_inicio),
            "excel_unidad": str(row[col_idx["UNIDAD"]] or "").strip(),
            "excel_direccion_unidad": str(row[col_idx["DIRECCION_UNIDAD"]] or "").strip(),
            "excel_horario": str(row[col_idx["HORARIO"]] or "").strip(),
            "excel_cargado": True,
        })

        resultados.append(pdata)

    return jsonify({
        "registros": resultados,
        "total": len(resultados),
        "errores": errores,
        "total_errores": len(errores),
    }), 200


@documentos_bp.route("/api/documentos/fotocheck-amarillo/procesar", methods=["POST"])
@token_requerido
@permiso_requerido("documentos_ver", "documentos_fotocheck_amarillo")
def procesar_fotocheck_amarillo(usuario_actual):
    """Procesa texto pegado desde correo para preparar fotocheck amarillo."""
    data = request.get_json() or {}
    texto = str(data.get("texto") or "")

    if not texto.strip():
        return jsonify({"error": "Pegue el texto del correo para procesarlo"}), 400

    registros = _resolve_fotocheck_amarillo_records(texto)
    if not registros:
        return jsonify({"error": "No se reconocieron bloques válidos de fotocheck amarillo"}), 400

    return jsonify({
        "registros": registros,
        "total": len(registros),
        "total_listos": sum(1 for item in registros if item.get("status") == "ok"),
        "total_con_placeholder": sum(1 for item in registros if item.get("status") == "warning"),
        "total_invalidos": sum(1 for item in registros if item.get("status") == "error"),
    }), 200


@documentos_bp.route("/api/documentos/fotocheck-amarillo/generar", methods=["POST"])
@token_requerido
@permiso_requerido("documentos_ver", "documentos_fotocheck_amarillo")
def generar_fotocheck_amarillo(usuario_actual):
    """Genera el fotocheck amarillo desde registros ya procesados."""
    data = request.get_json() or {}
    registros = data.get("registros", [])

    if not isinstance(registros, list) or not registros:
        return jsonify({"error": "No se enviaron registros para generar"}), 400

    items = [
        _sanitize_fotocheck_amarillo_item(item)
        for item in registros
        if item.get("puede_generar", True)
    ]
    items = [item for item in items if len(item.get("dni", "")) == 8]

    if not items:
        return jsonify({"error": "No hay registros válidos para generar el fotocheck amarillo"}), 400

    try:
        buf = generar_fotocheck_amarillo_masivo_pptx(items)
    except Exception as e:
        return jsonify({"error": f"No se pudo generar el fotocheck amarillo: {str(e)}"}), 500

    fecha = datetime.now().strftime("%Y%m%d_%H%M")
    if len(items) == 1:
        nombre_archivo = f"FOTOCHECK_AMARILLO_{items[0]['dni']}.pptx"
    else:
        nombre_archivo = f"FOTOCHECKS_AMARILLOS_{fecha}.pptx"

    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        download_name=nombre_archivo,
        as_attachment=True,
    )


@documentos_bp.route("/api/documentos/generar", methods=["POST"])
@token_requerido
@permiso_requerido("documentos_ver")
def generar_documentos(usuario_actual):
    """
    Genera documentos seleccionados para los postulantes indicados.

    Body JSON:
    {
        "ids": [1, 2, 3],              // IDs de postulantes
        "tipos": ["dj", "contrato"],    // Tipos a generar
        "formato": "unico" | "zip",     // Formato de salida
        "excel_data": {                  // Datos del Excel (solo para contrato/compromiso)
            "12345678": {
                "fecha_inicio": "01/03/2026",
                "fecha_fin": "30/05/2026",
                "fecha_texto": "1 de marzo de 2026",
                "unidad": "SEDE CENTRAL",
                "direccion_unidad": "...",
                "horario": "L-V 7:00-16:00"
            }
        }
    }
    """
    data = request.get_json() or {}
    ids = data.get("ids", [])
    tipos = data.get("tipos", [])
    formato = data.get("formato", "zip")
    excel_data = data.get("excel_data", {})

    if not ids:
        return jsonify({"error": "Seleccione al menos un postulante"}), 400
    if not tipos:
        return jsonify({"error": "Seleccione al menos un tipo de documento"}), 400

    faltantes = [
        DOCUMENTO_PERMISOS[tipo]
        for tipo in tipos
        if DOCUMENTO_PERMISOS.get(tipo) and not usuario_actual.tiene_permiso(DOCUMENTO_PERMISOS[tipo])
    ]
    if faltantes:
        return jsonify({"error": "No tiene permisos para los documentos solicitados", "faltantes": faltantes}), 403

    # Cargar postulantes
    postulantes = PostulantePreliminar.query.filter(
        PostulantePreliminar.id.in_(ids)
    ).all()

    if not postulantes:
        return jsonify({"error": "No se encontraron postulantes"}), 404

    postulantes_por_id = {post.id: post for post in postulantes}
    postulantes = [postulantes_por_id[pid] for pid in ids if pid in postulantes_por_id]

    # Preparar datos
    archivos = []  # [(nombre_archivo, bytes)]
    fotocheck_items = []
    solo_fotocheck = set(tipos) == {"fotocheck"}
    fotocheck_masivo = "fotocheck" in tipos and (formato == "unico" or solo_fotocheck)

    for post in postulantes:
        pdata = _postulante_to_dict(post)
        dni = pdata.get("dni", "00000000")

        # Fusionar datos de Excel si existen
        excel_row = excel_data.get(dni, {})
        pdata["unidad"] = excel_row.get("unidad", "")
        pdata["direccion_unidad"] = excel_row.get("direccion_unidad", "")
        pdata["horario"] = excel_row.get("horario", "")

        # ── DJ ──
        if "dj" in tipos:
            try:
                buf = generar_dj_pdf(pdata)
                archivos.append((f"DJ_{dni}.pdf", buf.getvalue()))
            except Exception as e:
                print(f"[ERROR] DJ para {dni}: {e}")

        # ── Fotocheck ──
        if "fotocheck" in tipos:
            try:
                if fotocheck_masivo:
                    fotocheck_items.append(dict(pdata))
                else:
                    buf = generar_fotocheck_pptx(pdata)
                    archivos.append((f"FOTOCHECK_{dni}.pptx", buf.getvalue()))
            except Exception as e:
                print(f"[ERROR] Fotocheck para {dni}: {e}")

        # ── Contrato ──
        if "contrato" in tipos and HAS_DOCX:
            try:
                buf = _generar_contrato(pdata, excel_row)
                if buf:
                    archivos.append((f"CONTRATO_{dni}.docx", buf.getvalue()))
            except Exception as e:
                print(f"[ERROR] Contrato para {dni}: {e}")

        # ── Compromiso ──
        if "compromiso" in tipos and HAS_DOCX:
            try:
                buf = _generar_compromiso(pdata, excel_row)
                if buf:
                    archivos.append((f"COMPROMISO_{dni}.docx", buf.getvalue()))
            except Exception as e:
                print(f"[ERROR] Compromiso para {dni}: {e}")

    if fotocheck_masivo and fotocheck_items:
        try:
            buf = generar_fotocheck_masivo_pptx(fotocheck_items)
            archivos.append(("FOTOCHECKS_MASIVOS.pptx", buf.getvalue()))
        except Exception as e:
            print(f"[ERROR] Fotocheck masivo: {e}")

    if not archivos:
        return jsonify({"error": "No se generó ningún documento"}), 500

    if solo_fotocheck and len(archivos) == 1 and archivos[0][0].endswith(".pptx"):
        nombre, contenido = archivos[0]
        buf = io.BytesIO(contenido)
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            download_name=nombre,
            as_attachment=True,
        )

    # ── Formato de salida ──
    if formato == "unico" and len(archivos) == 1:
        nombre, contenido = archivos[0]
        buf = io.BytesIO(contenido)
        mime = _mime_for_filename(nombre)
        return send_file(buf, mimetype=mime, download_name=nombre, as_attachment=True)

    if formato == "unico":
        # Intentar unir: PDFs juntos, DOCXs juntos
        return _unir_archivos(archivos, tipos)

    # ZIP
    return _generar_zip(archivos)


# ══════════════════════════════════════════════════════
# GENERADORES DOCX
# ══════════════════════════════════════════════════════

def _generar_contrato(pdata, excel_row):
    """Genera contrato DOCX usando plantilla.docx."""
    tpl_path = os.path.join(TEMPLATES_DIR, "plantilla.docx")
    if not os.path.exists(tpl_path):
        print(f"[WARN] Plantilla no encontrada: {tpl_path}")
        return None

    tpl = DocxTemplate(tpl_path)
    nombre = _build_nombre_contrato(pdata)

    context = {
        "NOMBRES": nombre.upper(),
        "DNI": pdata.get("dni", ""),
        "DIRECCION": pdata.get("direccion", ""),
        "FECHA_INICIO": excel_row.get("fecha_inicio", "___/___/______"),
        "FECHA_FIN": excel_row.get("fecha_fin", "___/___/______"),
        "FECHA_TEXTO": excel_row.get("fecha_texto", "_____ de ___________ de _______"),
        "UNIDAD": excel_row.get("unidad", ""),
        "DIRECCION_UNIDAD": excel_row.get("direccion_unidad", ""),
        "HORARIO": excel_row.get("horario", ""),
    }

    tpl.render(context)
    buffer = io.BytesIO()
    tpl.save(buffer)
    buffer.seek(0)
    return buffer


def _generar_compromiso(pdata, excel_row):
    """Genera compromiso de conformidad DOCX usando COMPROMISO.docx."""
    tpl_path = os.path.join(TEMPLATES_DIR, "COMPROMISO.docx")
    if not os.path.exists(tpl_path):
        print(f"[WARN] Plantilla compromiso no encontrada: {tpl_path}")
        return None

    tpl = DocxTemplate(tpl_path)
    nombre = _build_nombre_contrato(pdata)

    context = {
        "NOMBRES": nombre.upper(),
        "DNI": pdata.get("dni", ""),
        "DIRECCION": pdata.get("direccion", ""),
        "UNIDAD": excel_row.get("unidad", ""),
        "DIRECCION_UNIDAD": excel_row.get("direccion_unidad", ""),
        "HORARIO": excel_row.get("horario", ""),
    }

    tpl.render(context)
    buffer = io.BytesIO()
    tpl.save(buffer)
    buffer.seek(0)
    return buffer


# ══════════════════════════════════════════════════════
# FORMATOS DE SALIDA
# ══════════════════════════════════════════════════════

def _generar_zip(archivos):
    """Empaqueta archivos en ZIP."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre, contenido in archivos:
            zf.writestr(nombre, contenido)

    zip_buffer.seek(0)
    fecha = datetime.now().strftime("%Y%m%d_%H%M")
    return send_file(zip_buffer, mimetype="application/zip",
                     download_name=f"DOCUMENTOS_{fecha}.zip", as_attachment=True)


def _mime_for_filename(nombre):
    if nombre.endswith(".pdf"):
        return "application/pdf"
    if nombre.endswith(".docx"):
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if nombre.endswith(".pptx"):
        return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    return "application/octet-stream"


def _unir_archivos(archivos, tipos):
    """
    Intenta unir en un solo archivo:
    - PDFs: concatenados con pypdf
    - DOCXs: concatenados con docxcompose
    - PPTXs: si ya vienen unificados, se adjuntan tal cual
    - Mixto: ZIP
    """
    pdfs = [(n, c) for n, c in archivos if n.endswith(".pdf")]
    docxs = [(n, c) for n, c in archivos if n.endswith(".docx")]
    pptxs = [(n, c) for n, c in archivos if n.endswith(".pptx")]

    partes = []  # archivos finales a devolver o comprimir

    # Unir PDFs
    if pdfs:
        try:
            from pypdf import PdfWriter, PdfReader
            writer = PdfWriter()
            for nombre, contenido in pdfs:
                reader = PdfReader(io.BytesIO(contenido))
                for page in reader.pages:
                    writer.add_page(page)
            buf = io.BytesIO()
            writer.write(buf)
            buf.seek(0)

            if not docxs:
                fecha = datetime.now().strftime("%Y%m%d_%H%M")
                return send_file(buf, mimetype="application/pdf",
                                 download_name=f"DJ_MASIVO_{fecha}.pdf", as_attachment=True)
            partes.append((f"DJ_MASIVO.pdf", buf.getvalue()))
        except ImportError:
            # Sin pypdf, meter PDFs individuales
            partes.extend(pdfs)

    # Unir DOCXs por tipo
    if docxs and HAS_DOCX:
        contratos = [(n, c) for n, c in docxs if "CONTRATO" in n]
        compromisos = [(n, c) for n, c in docxs if "COMPROMISO" in n]

        for grupo, nombre_out in [(contratos, "CONTRATOS_MASIVOS.docx"),
                                   (compromisos, "COMPROMISOS_MASIVOS.docx")]:
            if not grupo:
                continue
            try:
                buf = _merge_docx(grupo)
                if buf:
                    if not pdfs and len([g for g in [contratos, compromisos] if g]) == 1:
                        return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                         download_name=nombre_out, as_attachment=True)
                    partes.append((nombre_out, buf.getvalue()))
            except Exception as e:
                print(f"[ERROR] Uniendo {nombre_out}: {e}")
                partes.extend(grupo)

    if pptxs:
        if not pdfs and not docxs and len(pptxs) == 1:
            nombre, contenido = pptxs[0]
            buf = io.BytesIO(contenido)
            return send_file(buf, mimetype=_mime_for_filename(nombre),
                             download_name=nombre, as_attachment=True)
        partes.extend(pptxs)

    # Si hay múltiples partes, devolver ZIP
    if len(partes) > 1 or (pdfs and docxs) or (pptxs and (pdfs or docxs)):
        return _generar_zip(partes if partes else archivos)

    # Fallback: ZIP de todo
    return _generar_zip(archivos)


def _merge_docx(lista):
    """Une múltiples DOCX en uno solo con saltos de página."""
    if not lista or not HAS_DOCX:
        return None

    composer = None
    for i, (nombre, contenido) in enumerate(lista):
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        tmp.write(contenido)
        tmp.close()

        try:
            doc = Document(tmp.name)
            if i == 0:
                composer = Composer(doc)
            else:
                composer.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
                composer.append(doc)
        finally:
            os.unlink(tmp.name)

    if composer:
        buffer = io.BytesIO()
        composer.save(buffer)
        buffer.seek(0)
        return buffer
    return None
