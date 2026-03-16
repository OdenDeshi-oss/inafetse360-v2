"""
Generador de ficha/constancia PDF del postulante v4c.
"""
import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


NAVY = HexColor("#1B2A4A")
YELLOW = HexColor("#F5C518")
GRAY_LINE = HexColor("#DDDDDD")
GRAY_BG = HexColor("#F5F6FA")


def _val(data, key):
    """Obtiene valor seguro del diccionario."""
    v = data.get(key)
    if v is None or v == "" or v == "None":
        return "—"
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _format_fecha_nac(data):
    """Formatea fecha nacimiento a dd/mm/yyyy."""
    f = data.get("fecha_nacimiento", "")
    if not f or f == "—":
        return "—"
    f = str(f)
    if "-" in f:
        try:
            partes = f.split("-")
            if len(partes) == 3:
                return f"{partes[2]}/{partes[1]}/{partes[0]}"
        except Exception:
            pass
    return f


def _pension_texto(data):
    """Genera texto del sistema pensionario."""
    sit = data.get("pension_situacion", "")
    if sit == "AFILIADO":
        return "Ya estoy afiliado"
    elif sit == "PRIMER_TRABAJO":
        tipo = data.get("pension_tipo", "")
        if tipo == "ONP":
            return "Primer trabajo - ONP"
        elif tipo == "AFP":
            return "Primer trabajo - AFP"
        return "Primer trabajo en planilla"
    return "—"


def _seccion(elements, titulo, filas, styles):
    """Agrega una sección con título y tabla de datos."""
    # Título de sección
    elements.append(Spacer(1, 10))
    sec_data = [[Paragraph(f"  {titulo}", styles["seccion"])]]
    sec_table = Table(sec_data, colWidths=[16 * cm])
    sec_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(sec_table)
    elements.append(Spacer(1, 4))

    # Filas de datos
    table_data = []
    for i, (campo, valor) in enumerate(filas):
        table_data.append([
            Paragraph(str(campo), styles["campo"]),
            Paragraph(str(valor), styles["valor"]),
        ])

    if table_data:
        t = Table(table_data, colWidths=[5 * cm, 11 * cm])
        row_styles = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (0, -1), 8),
        ]
        # Alternar colores de fondo
        for i in range(len(table_data)):
            if i % 2 == 0:
                row_styles.append(("BACKGROUND", (0, i), (-1, i), GRAY_BG))
            row_styles.append(("LINEBELOW", (0, i), (-1, i), 0.5, GRAY_LINE))

        t.setStyle(TableStyle(row_styles))
        elements.append(t)


def generar_constancia_pdf(data: dict) -> io.BytesIO:
    """Genera el PDF de la ficha de registro."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )

    base_styles = getSampleStyleSheet()

    styles = {
        "titulo": ParagraphStyle(
            "Titulo", parent=base_styles["Heading1"],
            fontSize=16, textColor=NAVY, alignment=1, spaceAfter=4,
        ),
        "subtitulo": ParagraphStyle(
            "Sub", parent=base_styles["Normal"],
            fontSize=10, textColor=HexColor("#666666"), alignment=1, spaceAfter=8,
        ),
        "seccion": ParagraphStyle(
            "Seccion", parent=base_styles["Normal"],
            fontSize=11, textColor=HexColor("#FFFFFF"), fontName="Helvetica-Bold",
        ),
        "campo": ParagraphStyle(
            "Campo", parent=base_styles["Normal"],
            fontSize=9, textColor=HexColor("#555555"), fontName="Helvetica",
        ),
        "valor": ParagraphStyle(
            "Valor", parent=base_styles["Normal"],
            fontSize=9, textColor=NAVY, fontName="Helvetica-Bold",
        ),
        "footer": ParagraphStyle(
            "Footer", parent=base_styles["Normal"],
            fontSize=8, textColor=HexColor("#999999"), alignment=1,
        ),
    }

    elements = []

    # Encabezado
    elements.append(Paragraph("FICHA DE REGISTRO DE POSTULANTE", styles["titulo"]))
    elements.append(Paragraph("Sistema de Autorregistro — INAFETSE 360", styles["subtitulo"]))
    elements.append(Spacer(1, 6))

    # Debug: imprimir keys disponibles
    print(f"[PDF] Generando para DNI: {data.get('dni', '?')} — keys: {list(data.keys())}")

    # ── DATOS DE IDENTIFICACIÓN ──
    _seccion(elements, "DATOS DE IDENTIFICACION", [
        ("DNI:", _val(data, "dni")),
        ("Apellido Paterno:", _val(data, "apellido_paterno")),
        ("Apellido Materno:", _val(data, "apellido_materno")),
        ("Nombres:", _val(data, "nombres")),
        ("Fecha de Nacimiento:", _format_fecha_nac(data)),
        ("Edad:", f"{data.get('edad', '—')} años" if data.get("edad") else "—"),
        ("Sexo:", _val(data, "sexo")),
        ("Estado Civil:", _val(data, "estado_civil")),
        ("Nacionalidad:", _val(data, "nacionalidad")),
    ], styles)

    # ── DATOS PERSONALES ──
    _seccion(elements, "DATOS PERSONALES", [
        ("Dirección:", _val(data, "direccion")),
        ("Departamento:", _val(data, "departamento")),
        ("Provincia:", _val(data, "provincia")),
        ("Distrito:", _val(data, "distrito")),
        ("Celular:", _val(data, "celular")),
        ("Cel. Secundario:", _val(data, "celular_secundario")),
        ("Correo:", _val(data, "correo")),
    ], styles)

    # ── TALLAS Y FORMACIÓN ──
    _seccion(elements, "TALLAS Y FORMACION", [
        ("Talla Camisa:", _val(data, "talla_camisa")),
        ("Talla Pantalón:", _val(data, "talla_pantalon")),
        ("Talla Calzado:", _val(data, "talla_calzado")),
        ("Grado Instrucción:", _val(data, "grado_instruccion")),
        ("Sistema Pensionario:", _pension_texto(data)),
        ("Banco:", _val(data, "banco")),
    ], styles)

    # ── EXPERIENCIA LABORAL ──
    _seccion(elements, "EXPERIENCIA LABORAL", [
        ("Último Puesto:", _val(data, "puesto")),
        ("Empresa:", _val(data, "empresa")),
        ("Tiempo Trabajado:", _val(data, "tiempo_trabajo")),
    ], styles)

    # ── CONTACTO DE EMERGENCIA ──
    _seccion(elements, "CONTACTO DE EMERGENCIA", [
        ("Nombre:", _val(data, "contacto_nombre")),
        ("Parentesco:", _val(data, "contacto_parentesco")),
        ("Celular:", _val(data, "contacto_celular")),
    ], styles)

    # Footer
    elements.append(Spacer(1, 20))
    fecha_reg = data.get("fecha_registro", "")
    if fecha_reg:
        try:
            dt = datetime.fromisoformat(str(fecha_reg))
            fecha_reg = dt.strftime("%d/%m/%Y %H:%M")
        except Exception:
            pass

    elements.append(Paragraph(f"Fecha de registro: {fecha_reg}", styles["footer"]))
    elements.append(Paragraph("Documento generado automáticamente — INAFETSE 360", styles["footer"]))
    if data.get("grupo"):
        elements.append(Paragraph(f"Grupo: {data['grupo']}", styles["footer"]))

    doc.build(elements)
    buffer.seek(0)
    return buffer