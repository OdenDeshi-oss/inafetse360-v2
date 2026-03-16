"""
Servicio de exportación a Excel con openpyxl.
Genera archivo .xlsx con los registros de postulantes.
"""
import io
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side


def generar_excel(postulantes: list[dict]) -> io.BytesIO:
    """
    Genera un archivo Excel con la lista de postulantes.

    Args:
        postulantes: Lista de diccionarios con datos de postulantes.

    Returns:
        BytesIO con el archivo Excel.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Postulantes"

    # Estilos
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1B2A4A", end_color="1B2A4A", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_alignment = Alignment(vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # Columnas a exportar
    columnas = [
        ("N°", 5),
        ("DNI", 12),
        ("Apellidos y Nombres", 35),
        ("F. Nacimiento", 14),
        ("Edad", 6),
        ("Nacionalidad", 14),
        ("Dirección", 30),
        ("Distrito", 20),
        ("Celular", 12),
        ("Cel. Secundario", 14),
        ("Correo", 25),
        ("Estado Civil", 14),
        ("Sexo", 12),
        ("Talla Camisa", 12),
        ("Talla Pantalón", 14),
        ("Talla Calzado", 12),
        ("Grado Instrucción", 22),
        ("Sist. Pensionario", 18),
        ("Banco", 15),
        ("Puesto", 18),
        ("Empresa", 18),
        ("Tiempo Trabajo", 14),
        ("Contacto Nombre", 25),
        ("Contacto Parentesco", 18),
        ("Contacto Celular", 14),
        ("Fecha Registro", 18),
        ("Reingreso", 10),
    ]

    # Escribir encabezados
    for col_idx, (nombre, ancho) in enumerate(columnas, 1):
        cell = ws.cell(row=1, column=col_idx, value=nombre)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
        ws.column_dimensions[cell.column_letter].width = ancho

    # Escribir datos
    campos = [
        None, "dni", "apellidos_nombres", "fecha_nacimiento", "edad",
        "nacionalidad", "direccion", "distrito", "celular",
        "celular_secundario", "correo", "estado_civil", "sexo",
        "talla_camisa", "talla_pantalon", "talla_calzado",
        "grado_instruccion", "sistema_pensionario", "banco",
        "puesto", "empresa", "tiempo_trabajo",
        "contacto_nombre", "contacto_parentesco", "contacto_celular",
        "fecha_registro", "reingreso",
    ]

    for row_idx, postulante in enumerate(postulantes, 2):
        for col_idx, campo in enumerate(campos, 1):
            if campo is None:
                valor = row_idx - 1  # Número de fila
            elif campo == "reingreso":
                valor = "Sí" if postulante.get(campo) else "No"
            else:
                valor = postulante.get(campo, "")

            cell = ws.cell(row=row_idx, column=col_idx, value=valor)
            cell.alignment = cell_alignment
            cell.border = thin_border

    # Filas alternas con color
    alt_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    for row_idx in range(3, ws.max_row + 1, 2):
        for col_idx in range(1, len(columnas) + 1):
            ws.cell(row=row_idx, column=col_idx).fill = alt_fill

    # Congelar encabezado
    ws.freeze_panes = "A2"

    # Guardar en buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def generar_excel_postulantes_completo(postulantes: list[dict]) -> io.BytesIO:
    """Genera el Excel completo del formulario sin incluir la foto como imagen."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Postulantes"

    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1B2A4A", end_color="1B2A4A", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_alignment = Alignment(vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    columnas = [
        ("N°", 5, lambda _p, idx: idx),
        ("DNI", 14, lambda p, _idx: p.get("dni", "")),
        ("NACIONALIDAD", 16, lambda p, _idx: p.get("nacionalidad", "")),
        ("APELLIDOS Y NOMBRES", 34, lambda p, _idx: p.get("apellidos_nombres", "")),
        ("APELLIDO PATERNO", 22, lambda p, _idx: p.get("apellido_paterno", "")),
        ("APELLIDO MATERNO", 22, lambda p, _idx: p.get("apellido_materno", "")),
        ("NOMBRES", 24, lambda p, _idx: p.get("nombres", "")),
        ("FECHA NACIMIENTO", 15, lambda p, _idx: p.get("fecha_nacimiento", "")),
        ("EDAD", 8, lambda p, _idx: p.get("edad", "")),
        ("SEXO", 14, lambda p, _idx: p.get("sexo", "")),
        ("ESTADO CIVIL", 16, lambda p, _idx: p.get("estado_civil", "")),
        ("DIRECCION", 34, lambda p, _idx: p.get("direccion", "")),
        ("REFERENCIA DIRECCION", 38, lambda p, _idx: p.get("direccion_referencia", "")),
        ("DEPARTAMENTO", 18, lambda p, _idx: p.get("departamento", "")),
        ("PROVINCIA", 18, lambda p, _idx: p.get("provincia", "")),
        ("DISTRITO", 18, lambda p, _idx: p.get("distrito", "")),
        ("CELULAR", 14, lambda p, _idx: p.get("celular", "")),
        ("CELULAR SECUNDARIO", 16, lambda p, _idx: p.get("celular_secundario", "")),
        ("CORREO", 28, lambda p, _idx: p.get("correo", "")),
        ("TALLA CAMISA", 14, lambda p, _idx: p.get("talla_camisa", "")),
        ("TALLA PANTALON", 16, lambda p, _idx: p.get("talla_pantalon", "")),
        ("TALLA CALZADO", 15, lambda p, _idx: p.get("talla_calzado", "")),
        ("GRADO INSTRUCCION", 22, lambda p, _idx: p.get("grado_instruccion", "")),
        ("PENSION SITUACION", 18, lambda p, _idx: p.get("pension_situacion", "")),
        ("PENSION TIPO", 14, lambda p, _idx: p.get("pension_tipo", "")),
        ("BANCO", 18, lambda p, _idx: p.get("banco", "")),
        ("MODO BANCO", 20, lambda p, _idx: p.get("banco_modo", "")),
        ("PUESTO ULTIMA EXPERIENCIA", 24, lambda p, _idx: p.get("puesto", "")),
        ("EMPRESA", 24, lambda p, _idx: p.get("empresa", "")),
        ("TIEMPO TRABAJO", 16, lambda p, _idx: p.get("tiempo_trabajo", "")),
        ("CONTACTO NOMBRE", 28, lambda p, _idx: p.get("contacto_nombre", "")),
        ("CONTACTO PARENTESCO", 18, lambda p, _idx: p.get("contacto_parentesco", "")),
        ("CONTACTO CELULAR", 16, lambda p, _idx: p.get("contacto_celular", "")),
        ("GRUPO", 10, lambda p, _idx: p.get("grupo", "")),
        ("FOTO CARGADA", 14, lambda p, _idx: "SI" if p.get("foto_cargada") else "NO"),
        ("CUENTA BANCARIA CARGADA", 22, lambda p, _idx: "SI" if p.get("cuenta_bancaria_cargada") else "NO"),
        ("FECHA REGISTRO", 22, lambda p, _idx: p.get("fecha_registro", "")),
        ("FECHA ACTUALIZACION", 22, lambda p, _idx: p.get("fecha_actualizacion", "")),
    ]

    for col_idx, (nombre, ancho, _getter) in enumerate(columnas, 1):
        cell = ws.cell(row=1, column=col_idx, value=nombre)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
        ws.column_dimensions[cell.column_letter].width = ancho

    for row_idx, postulante in enumerate(postulantes, start=2):
        for col_idx, (_nombre, _ancho, getter) in enumerate(columnas, start=1):
            value = getter(postulante, row_idx - 1)
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = cell_alignment
            cell.border = thin_border

    alt_fill = PatternFill(start_color="F7F9FC", end_color="F7F9FC", fill_type="solid")
    for row_idx in range(3, ws.max_row + 1, 2):
        for col_idx in range(1, len(columnas) + 1):
            ws.cell(row=row_idx, column=col_idx).fill = alt_fill

    ws.freeze_panes = "A2"

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
