"""
Generador de DJ de autorizacion y cartas de compromiso.

Restaura el servicio Python esperado por `routes/documentos.py` sin cambiar
la interfaz publica del modulo.
"""
import html
import io

from xhtml2pdf import pisa

CHECK = "&#10003;"
PLACEHOLDER_SHORT = "........"
PLACEHOLDER_MEDIUM = "......................"
PLACEHOLDER_LONG = "...................................."
SIGNATURE_GUIDE = "........................................"


def _safe(value, uppercase=False, blank="&nbsp;"):
    """Convierte valores a texto HTML seguro."""
    if value is None:
        return blank

    text = str(value).strip()
    if not text or text.lower() == "none":
        return blank

    if uppercase:
        text = text.upper()

    return html.escape(text)


def _split_nombres(data):
    """Separa los nombres en primer y segundo bloque para el formato."""
    nombres = str(data.get("nombres") or "").strip().split()
    if not nombres:
        return "", ""
    if len(nombres) == 1:
        return nombres[0], ""
    return nombres[0], " ".join(nombres[1:])


def _nombre_completo(data):
    partes = [
        str(data.get("apellido_paterno") or "").strip(),
        str(data.get("apellido_materno") or "").strip(),
        str(data.get("nombres") or "").strip(),
    ]
    return " ".join(p for p in partes if p).strip()


def _map_banco(data):
    banco = str(data.get("banco") or "").upper().strip()
    if not banco:
        return ""
    if "SCOTIA" in banco:
        return "SCOTIABANK"
    if "BBVA" in banco or "CONTINENTAL" in banco:
        return "CONTINENTAL"
    if "BCP" in banco or "CREDITO" in banco:
        return "BCP"
    if "INTERBANK" in banco:
        return "INTERBANK"
    return "OTROS"


def _checkbox(selected):
    return CHECK if selected else "&nbsp;"


def _name_fit_style(value, field_type):
    """Ajusta el tamano de letra segun el largo y ancho de cada celda."""
    text = str(value or "").strip()
    if not text:
        return ""

    configs = {
        "apellido_paterno": {"base": 14.0, "min": 10.4, "safe": 16, "step": 0.22},
        "apellido_materno": {"base": 13.4, "min": 9.2, "safe": 11, "step": 0.24},
        "primer_nombre": {"base": 13.0, "min": 9.0, "safe": 10, "step": 0.23},
        "segundo_nombre": {"base": 12.8, "min": 8.8, "safe": 12, "step": 0.22},
    }
    cfg = configs.get(field_type, {"base": 13.0, "min": 9.0, "safe": 10, "step": 0.23})

    overflow = max(len(text) - cfg["safe"], 0)
    font_size = max(cfg["min"], cfg["base"] - (overflow * cfg["step"]))

    if overflow == 0:
        letter_spacing = 0.10
    elif overflow <= 4:
        letter_spacing = 0.00
    else:
        letter_spacing = -0.18

    return (
        f"font-size:{font_size:.2f}pt; "
        f"letter-spacing:{letter_spacing:.2f}pt; "
        "white-space:nowrap; "
        "line-height:1.00;"
    )


def _name_cell(value, field_type):
    """Devuelve el texto seguro de la celda de nombre."""
    return _safe(value, uppercase=True)


def _email_rows(correo):
    chars = list(str(correo or "").upper()[:40])
    while len(chars) < 40:
        chars.append("")

    rows = []
    for start in (0, 20):
        cells = []
        for char in chars[start:start + 20]:
            value = html.escape(char) if char else "&nbsp;"
            cells.append(f'<td class="email-char">{value}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return "".join(rows)


def _build_html(data):
    apellido_paterno = _name_cell(data.get("apellido_paterno"), "apellido_paterno")
    apellido_materno = _name_cell(data.get("apellido_materno"), "apellido_materno")
    primer_nombre_raw, segundo_nombre_raw = _split_nombres(data)
    primer_nombre = _name_cell(primer_nombre_raw, "primer_nombre")
    segundo_nombre = _name_cell(segundo_nombre_raw, "segundo_nombre")
    apellido_paterno_style = _name_fit_style(data.get("apellido_paterno"), "apellido_paterno")
    apellido_materno_style = _name_fit_style(data.get("apellido_materno"), "apellido_materno")
    primer_nombre_style = _name_fit_style(primer_nombre_raw, "primer_nombre")
    segundo_nombre_style = _name_fit_style(segundo_nombre_raw, "segundo_nombre")
    correo = str(data.get("correo") or "").strip()
    dni = _safe(data.get("dni"))
    telefono = _safe(data.get("celular"))
    nombre_completo = _safe(_nombre_completo(data), uppercase=True)
    banco = _map_banco(data)
    pension_situacion = str(data.get("pension_situacion") or "").upper().strip()
    pension_tipo = str(data.get("pension_tipo") or "").upper().strip()

    page_one = f"""
    <div class="page">
      <div class="title">AUTORIZACI&Oacute;N DE USO DE CORREO ELECTR&Oacute;NICO COMO MEDIO DE COMUNICACI&Oacute;N</div>

      <p class="intro">
        A trav&eacute;s del presente documento informo a <b>LIMTEK SERVICIOS INTEGRALES S.A.</b>
        mi correo electr&oacute;nico personal<sup>1</sup> como medio de comunicaci&oacute;n directo entre el empleador y mi persona,
        para lo cual consigno mis datos completos: <b>(llenar con letra imprenta)</b>
      </p>

      <table class="names-table">
        <tr>
          <th style="width:39%;">Apellido Paterno</th>
          <th style="width:21%;">Apellido Materno</th>
          <th style="width:17.5%;">Primer nombre</th>
          <th style="width:22.5%;">Segundo nombre</th>
        </tr>
        <tr>
          <td style="{apellido_paterno_style}">{apellido_paterno}</td>
          <td style="{apellido_materno_style}">{apellido_materno}</td>
          <td style="{primer_nombre_style}">{primer_nombre}</td>
          <td style="{segundo_nombre_style}">{segundo_nombre}</td>
        </tr>
      </table>

      <table class="email-table">
        <tr>
          <td class="email-label">Correo electr&oacute;nico:</td>
          <td class="email-boxes">
            <table class="email-grid">
              {_email_rows(correo)}
            </table>
          </td>
        </tr>
      </table>

      <p class="body-text">
        Asimismo, solicito y autorizo que se me remitan los documentos laborales en virtud de la relaci&oacute;n laboral
        que mantengo con Limtek Servicios Integrales S.A., siendo estos: Boletas de pago, Reglamento Interno de Trabajo,
        Reglamento Interno de Seguridad y Salud en el Trabajo, C&oacute;digo de Etica, Boletines Informativos, Instructivos,
        Procedimientos Internos, Politicas Internas, Liquidaci&oacute;n de Compensaci&oacute;n por Tiempo de Servicios, Liquidaci&oacute;n de
        Utilidades, Liquidaci&oacute;n de Beneficios Sociales, entre otros. Cabe se&ntilde;alar que la anterior lista no es limitativa,
        por lo que mi empleador puede remitir cualquier comunicaci&oacute;n que guarde estricta relaci&oacute;n con el v&iacute;nculo laboral.<sup>2</sup>
      </p>

      <p class="body-text">
        Finalmente, me comprometo a revisar mi correo electr&oacute;nico peri&oacute;dicamente y a mantenerlo activo, por lo que
        cualquier cambio ser&aacute; comunicado a mi empleador por escrito; caso contrario, asumo la responsabilidad del
        incumplimiento, eximiendo a mi empleador de cualquier responsabilidad, como tambi&eacute;n declaro conocer las sanciones
        disciplinarias a imponer en caso de incumplimientos.
      </p>

      <table class="section-box bank-table">
        <tr><td class="band-title" colspan="7">ELECCI&Oacute;N DEL SISTEMA BANCARIO</td></tr>
        <tr><td class="sub-band" colspan="7">Autorizo a gestionar la apertura de una cuenta de sueldo en la siguiente entidad bancaria</td></tr>
        <tr>
          <td class="option-text">SCOTIABANK</td>
          <td class="mark-box">{_checkbox(banco == "SCOTIABANK")}</td>
          <td class="option-text">CONTINENTAL</td>
          <td class="mark-box">{_checkbox(banco == "CONTINENTAL")}</td>
          <td class="option-text">OTROS</td>
          <td class="mark-box">{_checkbox(banco == "OTROS")}</td>
          <td class="empty-cell">&nbsp;</td>
        </tr>
        <tr>
          <td class="option-text">BCP (BANCO DE CREDITO)</td>
          <td class="mark-box">{_checkbox(banco == "BCP")}</td>
          <td class="option-text">INTERBANK</td>
          <td class="mark-box">{_checkbox(banco == "INTERBANK")}</td>
          <td class="empty-cell" colspan="3">&nbsp;</td>
        </tr>
      </table>

      <table class="section-box pension-table">
        <tr><td class="band-title" colspan="4">SISTEMA PENSIONARIO</td></tr>
        <tr>
          <td class="pension-choice left">Ya estoy afiliado</td>
          <td class="mark-box">{_checkbox(pension_situacion == "AFILIADO")}</td>
          <td class="pension-choice right">Es mi primer trabajo en planilla</td>
          <td class="mark-box">{_checkbox(pension_situacion == "PRIMER_TRABAJO")}</td>
        </tr>
        <tr>
          <td class="sub-band compact" colspan="4">
            Autorizo afiliarme al siguiente Sistema Pensionario. (aplica <b>SOLO</b> para es mi primer trabajo en planilla)
          </td>
        </tr>
        <tr>
          <td class="system-text left">Sistema Nacional de Pensiones<br/><b>ONP</b></td>
          <td class="mark-box">{_checkbox(pension_situacion == "PRIMER_TRABAJO" and pension_tipo == "ONP")}</td>
          <td class="system-text">Sistema Privado de Pensiones<br/><b>AFP</b></td>
          <td class="mark-box">{_checkbox(pension_situacion == "PRIMER_TRABAJO" and pension_tipo == "AFP")}</td>
        </tr>
      </table>

      <div class="date-line">
        Fecha, <span class="placeholder-text short">{PLACEHOLDER_SHORT}</span>
        de <span class="placeholder-text month">{PLACEHOLDER_LONG}</span>
        de 20<span class="placeholder-text year">{PLACEHOLDER_SHORT}</span>
      </div>

      <table class="signature-layout">
        <tr>
          <td class="signature-left">
            <div class="signature-line">{SIGNATURE_GUIDE}</div>
            <div class="signature-label">Firma</div>

            <div class="line-field"><span class="line-label">DNI:</span><span class="line-value">{dni}</span></div>
            <div class="line-field"><span class="line-label">Tel&eacute;fono de contacto:</span><span class="line-value">{telefono}</span></div>
            <div class="line-field"><span class="line-label">Sede (Lima/provincia):</span><span class="line-value placeholder-line">{PLACEHOLDER_MEDIUM}</span></div>
            <div class="line-field"><span class="line-label">&Aacute;rea/Unidad:</span><span class="line-value placeholder-line">{PLACEHOLDER_MEDIUM}</span></div>
          </td>
          <td class="signature-right">
            <div class="finger-box">Huella dactilar</div>
          </td>
        </tr>
      </table>

      <div class="notes">
        <p><sup>1</sup> En caso el trabajador cuente con correo corporativo, este es el que deber&aacute; ser declarado en este formato a efecto de emplearse como medio de comunicaci&oacute;n.</p>
        <p><sup>2</sup> Base legal: documentos sobre remuneraciones y beneficios sociales, numeral 3.1 del art&iacute;culo 3 del Decreto Legislativo N&deg; 1310.</p>
      </div>
    </div>
    """

    page_two = f"""
    <div class="page commitment-page">
      <div class="commitment-block">
        <div class="commitment-title">CARTA DE COMPROMISO</div>
        <p class="commitment-text">
          Mediante el presente documento yo <b>{nombre_completo}</b><br/>
          Con DNI <b>{dni}</b>, me comprometo a trabajar con responsabilidad; no hacer abandono del servicio,
          as&iacute; como mejorar mi desempe&ntilde;o laboral en las areas de limpieza y mantenimiento que me asignen en el lugar
          o &aacute;rea en la que preste mis servicios.
        </p>
        <table class="commitment-sign">
          <tr>
            <td class="firm-col">
              <div class="signature-line small">{SIGNATURE_GUIDE}</div>
              <div class="signature-label">Firma</div>
            </td>
            <td class="finger-col">
              <div class="finger-small">Huella</div>
            </td>
          </tr>
        </table>
        <p class="commitment-close">Enterado de mi compromiso firmo esta carta en se&ntilde;al de conformidad.</p>
      </div>

      <div class="commitment-block second">
        <div class="commitment-title">CARTA DE COMPROMISO</div>
        <p class="commitment-text">
          Mediante el presente documento yo <b>{nombre_completo}</b><br/>
          Con DNI <b>{dni}</b>, me comprometo a trabajar con lo siguiente: Uso de lentes correctores durante la jornada
          laboral, teniendo conocimiento que de incumplir lo indicado, se proceder&aacute; a las sanciones correspondientes
          que la empresa determine.
        </p>
        <table class="commitment-sign">
          <tr>
            <td class="firm-col">
              <div class="signature-line small">{SIGNATURE_GUIDE}</div>
              <div class="signature-label">Firma</div>
            </td>
            <td class="finger-col">
              <div class="finger-small">Huella</div>
            </td>
          </tr>
        </table>
        <p class="commitment-close">Enterado de mi compromiso firmo esta carta en se&ntilde;al de conformidad.</p>
      </div>
    </div>
    """

    styles = """
    <style>
      @page {
        size: A4;
        margin: 11mm 10mm 10mm 10mm;
      }

      body {
        font-family: Helvetica, Arial, sans-serif;
        color: #000000;
        font-size: 10pt;
      }

      .page {
        width: 100%;
      }

      .title {
        text-align: center;
        font-size: 11pt;
        font-weight: bold;
        text-decoration: underline;
        margin-bottom: 8pt;
      }

      .intro,
      .body-text,
      .commitment-text,
      .commitment-close {
        text-align: justify;
      }

      .intro {
        font-size: 9.3pt;
        line-height: 1.3;
        margin: 0 0 4pt 0;
      }

      .body-text {
        font-size: 8.5pt;
        line-height: 1.36;
        margin: 7pt 0 0 0;
      }

      table {
        width: 100%;
        border-collapse: collapse;
      }

      .names-table {
        margin-top: 5pt;
      }

      .names-table th {
        border: 1.2pt solid #000000;
        padding: 2pt 4pt;
        text-align: left;
        font-size: 8.2pt;
      }

      .names-table td {
        border-left: 1.2pt solid #000000;
        border-right: 1.2pt solid #000000;
        border-bottom: 1.2pt solid #000000;
        padding: 5pt 5pt;
        font-size: 13.4pt;
        height: 24pt;
        vertical-align: middle;
      }

      .email-table {
        margin-top: 0;
      }

      .email-table td {
        border: 1.2pt solid #000000;
      }

      .email-label {
        width: 22%;
        font-size: 8.7pt;
        font-weight: bold;
        padding: 0 5pt;
        vertical-align: middle;
      }

      .email-boxes {
        padding: 0;
      }

      .email-grid {
        width: 100%;
        border-collapse: collapse;
      }

      .email-char {
        width: 5%;
        text-align: center;
        font-size: 8.8pt;
        border-right: 1pt solid #000000;
        border-bottom: 1pt solid #000000;
        padding: 3pt 0;
      }

      .email-grid tr:last-child .email-char {
        border-bottom: none;
      }

      .email-grid .email-char:last-child {
        border-right: none;
      }

      .section-box {
        border: 1.4pt solid #000000;
        margin-top: 8pt;
      }

      .band-title {
        background-color: #d9d9d9;
        border-bottom: 1pt solid #000000;
        text-align: center;
        font-size: 13pt;
        font-weight: bold;
        text-decoration: underline;
        padding: 3pt 6pt;
      }

      .sub-band {
        border-bottom: 1pt solid #000000;
        text-align: center;
        font-size: 7.8pt;
        padding: 2.5pt 5pt;
      }

      .sub-band.compact {
        font-size: 7.4pt;
      }

      .bank-table td,
      .pension-table td {
        vertical-align: middle;
      }

      .bank-table .option-text {
        font-size: 9.7pt;
        padding: 5pt 4pt 4pt 7pt;
      }

      .pension-choice {
        font-size: 10pt;
        padding: 7pt 6pt;
      }

      .pension-choice.left,
      .system-text.left {
        border-right: 1pt solid #000000;
      }

      .pension-choice.right {
        text-align: center;
      }

      .system-text {
        font-size: 9.1pt;
        padding: 7pt 6pt;
        line-height: 1.2;
      }

      .mark-box {
        width: 7%;
        text-align: center;
        border-left: 1pt solid #000000;
        font-size: 12pt;
        font-weight: bold;
      }

      .empty-cell {
        font-size: 1pt;
      }

      .date-line {
        font-size: 8.8pt;
        margin-top: 9pt;
        margin-bottom: 6pt;
      }

      .placeholder-text {
        display: inline-block;
        text-align: center;
      }

      .placeholder-text.short {
        min-width: 48pt;
      }

      .placeholder-text.month {
        min-width: 132pt;
      }

      .placeholder-text.year {
        min-width: 38pt;
      }

      .signature-layout {
        margin-top: 3pt;
      }

      .signature-left {
        width: 71%;
        vertical-align: top;
      }

      .signature-right {
        width: 29%;
        vertical-align: top;
      }

      .signature-line {
        width: 62%;
        margin: 12pt auto 0 auto;
        text-align: center;
        font-size: 10pt;
        letter-spacing: 0.7pt;
        line-height: 1;
      }

      .signature-line.small {
        width: 56%;
        margin-top: 18pt;
      }

      .signature-label {
        text-align: center;
        font-size: 8.5pt;
        margin-top: 2pt;
      }

      .line-field {
        margin-top: 4pt;
        font-size: 8.6pt;
      }

      .line-label {
        display: inline-block;
        width: 120pt;
      }

      .line-value {
        display: inline-block;
        width: 245pt;
        border-bottom: 1pt dotted #000000;
        padding-bottom: 1pt;
      }

      .placeholder-line {
        text-align: center;
        letter-spacing: 0.5pt;
      }

      .finger-box {
        width: 86pt;
        height: 90pt;
        border: 1.5pt solid #000000;
        text-align: center;
        padding-top: 66pt;
        font-size: 7.8pt;
        font-weight: bold;
        margin-left: auto;
        margin-right: 8pt;
      }

      .notes {
        margin-top: 5pt;
      }

      .notes p {
        margin: 4pt 0 0 0;
        font-size: 6.2pt;
        line-height: 1.14;
      }

      .commitment-page {
        padding-top: 12pt;
      }

      .commitment-block {
        margin-bottom: 28pt;
      }

      .commitment-block.second {
        margin-top: 34pt;
      }

      .commitment-title {
        text-align: center;
        font-size: 15pt;
        font-weight: bold;
        margin-bottom: 14pt;
      }

      .commitment-text {
        font-size: 11pt;
        line-height: 1.45;
        margin: 0;
      }

      .commitment-sign {
        margin-top: 18pt;
      }

      .firm-col {
        width: 68%;
        vertical-align: top;
      }

      .finger-col {
        width: 32%;
        vertical-align: top;
      }

      .finger-small {
        width: 88pt;
        height: 58pt;
        border: 1.5pt solid #000000;
        text-align: center;
        padding-top: 38pt;
        font-size: 8.4pt;
        font-weight: bold;
        margin-left: auto;
      }

      .commitment-close {
        font-size: 9.8pt;
        margin-top: 12pt;
      }
    </style>
    """

    return f"""
    <html>
      <head>
        <meta charset="utf-8" />
        {styles}
      </head>
      <body>
        {page_one}
        <pdf:nextpage />
        {page_two}
      </body>
    </html>
    """


def generar_dj_pdf(data: dict) -> io.BytesIO:
    """Genera la declaracion jurada PDF individual."""
    html_content = _build_html(data or {})
    buffer = io.BytesIO()
    result = pisa.CreatePDF(src=html_content, dest=buffer, encoding="utf-8")
    if result.err:
        raise RuntimeError("No se pudo generar el PDF de declaracion jurada")
    buffer.seek(0)
    return buffer


def generar_dj_masivo_pdf(registros) -> io.BytesIO:
    """Genera un PDF consolidado de varias declaraciones juradas."""
    registros = list(registros or [])
    if not registros:
        raise ValueError("No se enviaron registros para generar la DJ masiva")

    if len(registros) == 1:
        return generar_dj_pdf(registros[0])

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError as exc:
        raise RuntimeError("pypdf es requerido para unir DJs en un solo PDF") from exc

    writer = PdfWriter()
    for data in registros:
        current = generar_dj_pdf(data)
        reader = PdfReader(current)
        for page in reader.pages:
            writer.add_page(page)

    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return buffer
