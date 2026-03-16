"""
Generador de fotochecks PPTX usando la plantilla oficial.

La idea es no recrear el diseño: se usa el .pptx original como base,
reemplazando solo los placeholders de texto y agregando la foto del
trabajador en la zona inferior del frente.
"""
import base64
import io
import os
import re
import zipfile
from datetime import datetime, timezone
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import requests
from PIL import Image, ImageChops, ImageOps
from services.supabase_storage import resolver_archivo_local


NS_P = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
NS_REL = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
NS_CT = {"ct": "http://schemas.openxmlformats.org/package/2006/content-types"}
NS_APP = {
    "app": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
    "vt": "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
}
NS_CORE = {
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dcterms": "http://purl.org/dc/terms/",
}

for prefix, uri in NS_P.items():
    ET.register_namespace(prefix, uri)
ET.register_namespace("vt", NS_APP["vt"])
ET.register_namespace("cp", NS_CORE["cp"])
ET.register_namespace("dcterms", NS_CORE["dcterms"])

SERVICE_DIR = os.path.dirname(os.path.abspath(__file__))
AZUL_TEMPLATE_PATH = os.path.normpath(os.path.join(SERVICE_DIR, "..", "Fotochecks_Limtek_AZUL.pptx"))
AMARILLO_TEMPLATE_PATH = os.path.normpath(os.path.join(SERVICE_DIR, "..", "Fotochecks_Limtek_AMARILLO.pptx"))

SLIDE_WIDTH = 1_944_688
SLIDE_HEIGHT = 3_097_213
PHOTO_WIDTH = 1_440_000
PHOTO_Y = 1_476_599
PHOTO_HEIGHT = SLIDE_HEIGHT - PHOTO_Y
PHOTO_X = (SLIDE_WIDTH - PHOTO_WIDTH) // 2

REL_TYPE_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
REL_TYPE_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
REL_TYPE_NOTES_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
SLIDE_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"

PHOTO_OUTPUT_SIZE = (800, 900)
TOP_NAME_MAX_WIDTH = 1_180_000
SURNAME_MAX_WIDTH = 1_800_225
CARGO_MAX_WIDTH = 900_000
DNI_VALUE_MAX_WIDTH = 1_266_825

FOTOCHECK_PROFILES = {
    "azul": {
        "template_path": AZUL_TEMPLATE_PATH,
        "placeholders": {
            "[NOMBRE]": {
                "field": "_ft_nombres",
                "kind": "name",
                "max_width": TOP_NAME_MAX_WIDTH,
                "shape_cx": TOP_NAME_MAX_WIDTH,
                "align": "l",
                "base_size": 1100,
                "min_size": 820,
                "candidate_min_size": 900,
                "preserve_min_size": 1040,
                "uppercase": True,
            },
            "[APELLIDO]": {
                "field": "_ft_apellidos",
                "kind": "simple",
                "max_width": SURNAME_MAX_WIDTH,
                "shape_cx": SURNAME_MAX_WIDTH,
                "align": "l",
                "base_size": 1100,
                "min_size": 520,
                "safety_ratio": 0.88,
                "uppercase": True,
            },
            "[CARGO]": {
                "field": "_ft_cargo",
                "kind": "simple",
                "max_width": CARGO_MAX_WIDTH,
                "shape_cx": CARGO_MAX_WIDTH,
                "align": "l",
                "base_size": 900,
                "min_size": 620,
                "safety_ratio": 0.92,
                "uppercase": True,
            },
            "[DNI]": {
                "field": "_ft_dni",
                "kind": "simple",
                "max_width": DNI_VALUE_MAX_WIDTH,
                "shape_cx": DNI_VALUE_MAX_WIDTH,
                "align": "l",
                "base_size": 1100,
                "min_size": 900,
                "safety_ratio": 0.92,
                "uppercase": True,
            },
        },
        "static_layout": {
            "DNI": {"align": "l"},
        },
    },
    "amarillo": {
        "template_path": AMARILLO_TEMPLATE_PATH,
        "placeholders": {
            "[NOMBRE]": {
                "field": "_ft_nombres",
                "kind": "name",
                "max_width": 1_250_000,
                "shape_cx": 1_250_000,
                "align": "l",
                "base_size": 1200,
                "min_size": 840,
                "candidate_min_size": 920,
                "preserve_min_size": 1060,
                "uppercase": True,
            },
            "[APELLIDO]": {
                "field": "_ft_apellidos",
                "kind": "simple",
                "max_width": 1_720_000,
                "shape_cx": 1_720_000,
                "align": "l",
                "base_size": 1200,
                "min_size": 500,
                "safety_ratio": 0.87,
                "uppercase": True,
            },
            "[CARGO]": {
                "field": "_ft_cargo",
                "kind": "simple",
                "max_width": 1_360_000,
                "shape_cx": 1_541_432,
                "align": "l",
                "base_size": 700,
                "min_size": 420,
                "safety_ratio": 0.92,
                "uppercase": True,
            },
            "[DNI]": {
                "field": "_ft_dni",
                "kind": "simple",
                "max_width": 971_690,
                "shape_cx": 971_690,
                "align": "l",
                "base_size": 900,
                "min_size": 760,
                "safety_ratio": 0.94,
                "uppercase": True,
            },
            "[AUTORIZADO]": {
                "field": "_ft_autorizacion",
                "kind": "simple",
                "max_width": 1_520_000,
                "shape_cx": 1_541_432,
                "align": "l",
                "base_size": 800,
                "min_size": 360,
                "safety_ratio": 0.92,
                "uppercase": False,
            },
            "[FECHA]": {
                "field": "_ft_fecha",
                "kind": "simple",
                "max_width": 1_000_000,
                "shape_cx": 1_124_798,
                "align": "l",
                "base_size": 800,
                "min_size": 680,
                "safety_ratio": 0.95,
                "uppercase": False,
            },
        },
        "static_layout": {
            "DNI": {"align": "l"},
            "Autorizado:": {"align": "l"},
            "Vigencia:": {"align": "l"},
        },
    },
}

CONNECTOR_TOKENS = {
    "DA", "DAS", "DE", "DEL", "DI", "LA", "LAS", "LE", "LES", "LOS",
    "MAC", "MC", "SAN", "SANTA", "VAN", "VON", "Y",
}


def generar_fotocheck_pptx(data):
    """Genera un fotocheck PPTX individual."""
    return generar_fotocheck_masivo_pptx([data])


def generar_fotocheck_masivo_pptx(items):
    """Genera un PPTX con 2 diapositivas por trabajador."""
    return _generar_fotocheck_masivo_pptx(items, "azul")


def generar_fotocheck_amarillo_pptx(data):
    """Genera un fotocheck amarillo PPTX individual."""
    return generar_fotocheck_amarillo_masivo_pptx([data])


def generar_fotocheck_amarillo_masivo_pptx(items):
    """Genera un PPTX con 2 diapositivas por trabajador usando plantilla amarilla."""
    return _generar_fotocheck_masivo_pptx(items, "amarillo")


def _generar_fotocheck_masivo_pptx(items, profile_key):
    """Genera un PPTX con 2 diapositivas por trabajador usando el perfil indicado."""
    if not items:
        raise ValueError("Se requiere al menos un trabajador para generar fotochecks")
    profile = _get_profile(profile_key)
    template_path = profile["template_path"]
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Plantilla no encontrada: {template_path}")

    with zipfile.ZipFile(template_path) as template_zip:
        template_files = {name: template_zip.read(name) for name in template_zip.namelist()}

    front_template = template_files["ppt/slides/slide1.xml"]
    front_rels_template = template_files["ppt/slides/_rels/slide1.xml.rels"]
    back_template = template_files["ppt/slides/slide2.xml"]
    back_rels_template = template_files["ppt/slides/_rels/slide2.xml.rels"]

    output_files = {}
    slide_targets = []
    media_index = _max_media_index(template_files)

    for idx, raw in enumerate(items):
        slide_front_num = idx * 2 + 1
        slide_back_num = idx * 2 + 2
        media_index += 1
        media_name = f"ppt/media/image{media_index}.png"

        prepared = _normalize_item(raw)
        photo_bytes = _load_photo_png(prepared)

        front_root = ET.fromstring(front_template)
        front_rels_root = ET.fromstring(front_rels_template)
        _remove_notes_slide_relationships(front_rels_root)

        _replace_front_placeholders(front_root, prepared, profile)
        _add_photo_to_front(front_root, front_rels_root, f"../media/image{media_index}.png")

        output_files[f"ppt/slides/slide{slide_front_num}.xml"] = _xml_bytes(front_root)
        output_files[f"ppt/slides/_rels/slide{slide_front_num}.xml.rels"] = _xml_bytes(front_rels_root)
        output_files[f"ppt/slides/slide{slide_back_num}.xml"] = back_template
        back_rels_root = ET.fromstring(back_rels_template)
        _remove_notes_slide_relationships(back_rels_root)
        output_files[f"ppt/slides/_rels/slide{slide_back_num}.xml.rels"] = _xml_bytes(back_rels_root)
        output_files[media_name] = photo_bytes

        slide_targets.append(f"slides/slide{slide_front_num}.xml")
        slide_targets.append(f"slides/slide{slide_back_num}.xml")

    presentation_rels_root = ET.fromstring(template_files["ppt/_rels/presentation.xml.rels"])
    slide_rel_entries = _update_presentation_relationships(presentation_rels_root, slide_targets)
    output_files["ppt/_rels/presentation.xml.rels"] = _xml_bytes(presentation_rels_root)

    presentation_root = ET.fromstring(template_files["ppt/presentation.xml"])
    _update_presentation_xml(presentation_root, slide_rel_entries)
    output_files["ppt/presentation.xml"] = _xml_bytes(presentation_root)

    content_types_root = ET.fromstring(template_files["[Content_Types].xml"])
    _update_content_types(content_types_root, len(slide_targets))
    output_files["[Content_Types].xml"] = _xml_bytes(content_types_root)

    app_root = ET.fromstring(template_files["docProps/app.xml"])
    _update_app_xml(app_root, len(slide_targets))
    output_files["docProps/app.xml"] = _xml_bytes(app_root)

    core_root = ET.fromstring(template_files["docProps/core.xml"])
    _update_core_xml(core_root)
    output_files["docProps/core.xml"] = _xml_bytes(core_root)

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out_zip:
        for name, content in template_files.items():
            if name in output_files:
                continue
            out_zip.writestr(name, content)
        for name, content in output_files.items():
            out_zip.writestr(name, content)

    buffer.seek(0)
    return buffer


def _get_profile(profile_key):
    profile = FOTOCHECK_PROFILES.get((profile_key or "azul").lower())
    if not profile:
        raise ValueError(f"Perfil de fotocheck no soportado: {profile_key}")
    return profile


def _normalize_item(data):
    apellidos = _compact_spaces(
        " ".join(filter(None, [data.get("apellido_paterno"), data.get("apellido_materno")]))
    )
    nombres = _compact_spaces(data.get("nombres"))

    full = _compact_spaces(data.get("apellidos_nombres"))
    if not apellidos and "," in full:
        apellidos = _compact_spaces(full.split(",", 1)[0])
    if not nombres and "," in full:
        nombres = _compact_spaces(full.split(",", 1)[1])

    cargo = _compact_spaces(
        data.get("cargo_actual")
        or data.get("cargo_confirmado")
        or data.get("puesto")
        or data.get("unidad")
        or data.get("empresa")
    )
    autorizacion = _compact_spaces(data.get("autorizacion"))
    fecha = _compact_spaces(data.get("fecha_vigencia") or data.get("fecha"))

    return {
        **data,
        "_ft_apellidos": apellidos.upper(),
        "_ft_nombres": nombres.upper(),
        "_ft_cargo": cargo.upper(),
        "_ft_dni": _compact_spaces(data.get("dni")).upper(),
        "_ft_autorizacion": autorizacion,
        "_ft_fecha": fecha,
    }


def _compact_spaces(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _replace_front_placeholders(slide_root, data, profile):
    text_specs = {}
    layout_specs = dict(profile.get("static_layout", {}))

    for placeholder, spec in profile.get("placeholders", {}).items():
        raw_value = data.get(spec.get("field", ""), "")
        if spec.get("kind") == "name":
            text_specs[placeholder] = _fit_nombre_text(raw_value, spec)
        else:
            text_specs[placeholder] = _fit_simple_text(raw_value, spec)
        layout_specs[placeholder] = {
            "cx": spec.get("shape_cx"),
            "align": spec.get("align", "l"),
        }

    for shape in slide_root.findall(".//p:sp", NS_P):
        text_nodes = shape.findall(".//a:t", NS_P)
        if not text_nodes:
            continue

        original = "".join((node.text or "") for node in text_nodes).strip()
        layout = layout_specs.get(original)
        if layout:
            _set_shape_single_line(shape)
            _set_shape_alignment(shape, layout.get("align", "l"))
            if layout.get("cx"):
                _set_shape_width(shape, layout["cx"])

        spec = text_specs.get(original)
        if not spec:
            continue

        text_nodes[0].text = spec["text"]
        for extra in text_nodes[1:]:
            extra.text = ""
        _set_shape_font_size(shape, spec["font_size"])


def _add_photo_to_front(slide_root, rels_root, image_target):
    rel_id = _append_image_relationship(rels_root, image_target)
    sp_tree = slide_root.find("./p:cSld/p:spTree", NS_P)
    if sp_tree is None:
        raise ValueError("No se encontró spTree en la plantilla del fotocheck")

    shape_id = _next_shape_id(slide_root)
    pic_xml = f"""
    <p:pic xmlns:a="{NS_P['a']}" xmlns:p="{NS_P['p']}" xmlns:r="{NS_P['r']}">
      <p:nvPicPr>
        <p:cNvPr id="{shape_id}" name="Foto trabajador"/>
        <p:cNvPicPr>
          <a:picLocks noChangeAspect="1" noChangeArrowheads="1"/>
        </p:cNvPicPr>
        <p:nvPr/>
      </p:nvPicPr>
      <p:blipFill>
        <a:blip r:embed="{rel_id}"/>
        <a:srcRect/>
        <a:stretch>
          <a:fillRect/>
        </a:stretch>
      </p:blipFill>
      <p:spPr bwMode="auto">
        <a:xfrm>
          <a:off x="{PHOTO_X}" y="{PHOTO_Y}"/>
          <a:ext cx="{PHOTO_WIDTH}" cy="{PHOTO_HEIGHT}"/>
        </a:xfrm>
        <a:prstGeom prst="rect">
          <a:avLst/>
        </a:prstGeom>
        <a:noFill/>
        <a:ln>
          <a:noFill/>
        </a:ln>
      </p:spPr>
    </p:pic>
    """.strip()
    pic_el = ET.fromstring(pic_xml)

    insert_at = 0
    seen_background = False
    for idx, child in enumerate(list(sp_tree)):
        if child.tag == _qname(NS_P["p"], "sp"):
            seen_background = True
            insert_at = idx + 1
            break
    if not seen_background:
        insert_at = 2
    sp_tree.insert(insert_at, pic_el)


def _remove_notes_slide_relationships(rels_root):
    for rel in list(rels_root.findall("./rel:Relationship", NS_REL)):
        if rel.get("Type") == REL_TYPE_NOTES_SLIDE:
            rels_root.remove(rel)


def _append_image_relationship(rels_root, image_target):
    next_id = _next_rel_id(rels_root)
    rel_el = ET.Element(_qname(NS_REL["rel"], "Relationship"))
    rel_el.set("Id", next_id)
    rel_el.set("Type", REL_TYPE_IMAGE)
    rel_el.set("Target", image_target)
    rels_root.append(rel_el)
    return next_id


def _load_photo_png(data):
    foto_url = (data.get("foto_url") or "").strip()
    if not foto_url:
        return _build_placeholder_photo()

    try:
        raw_bytes = _read_photo_bytes(foto_url)
        return _fit_photo(raw_bytes)
    except Exception as exc:
        print(f"[WARN] No se pudo cargar foto para DNI {data.get('dni')}: {exc}")
        return _build_placeholder_photo()


def _read_photo_bytes(source):
    if source.startswith("data:"):
        _, b64_data = source.split(",", 1)
        return base64.b64decode(b64_data)

    local_upload = resolver_archivo_local(source)
    if local_upload and os.path.exists(local_upload):
        with open(local_upload, "rb") as fh:
            return fh.read()

    if source.startswith(("http://", "https://")):
        resp = requests.get(source, timeout=20)
        resp.raise_for_status()
        return resp.content

    parsed = urlparse(source)
    if parsed.scheme == "file" and parsed.path:
        local_path = parsed.path.lstrip("/")
        if os.path.exists(local_path):
            with open(local_path, "rb") as fh:
                return fh.read()

    if os.path.exists(source):
        with open(source, "rb") as fh:
            return fh.read()

    raise FileNotFoundError("Fuente de foto no accesible")


def _fit_photo(raw_bytes):
    with Image.open(io.BytesIO(raw_bytes)) as img:
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")
        elif img.mode == "RGB":
            img = img.convert("RGBA")

        cropped = _crop_photo_subject(img)
        background = Image.new("RGBA", cropped.size, (255, 255, 255, 255))
        background.alpha_composite(cropped)
        fitted = background.convert("RGB").resize(
            PHOTO_OUTPUT_SIZE,
            getattr(Image, "Resampling", Image).LANCZOS,
        )

        out = io.BytesIO()
        fitted.save(out, format="PNG")
        return out.getvalue()


def _crop_photo_subject(img):
    bbox = _subject_bbox(img)
    if not bbox:
        background = Image.new("RGBA", img.size, (255, 255, 255, 255))
        background.alpha_composite(img)
        return ImageOps.fit(
            background,
            PHOTO_OUTPUT_SIZE,
            method=getattr(Image, "Resampling", Image).LANCZOS,
            centering=(0.5, 0.20),
        )

    left, top, right, bottom = bbox
    width, height = img.size
    crop_w = right - left
    crop_h = bottom - top

    # Un pequeño margen evita cortar cabello y hombros, pero elimina
    # el gran bloque blanco que suele quedar sobre la cabeza.
    pad_x = max(8, int(crop_w * 0.10))
    pad_top = max(6, int(crop_h * 0.04))
    pad_bottom = max(10, int(crop_h * 0.03))

    left = max(0, left - pad_x)
    right = min(width, right + pad_x)
    top = max(0, top - pad_top)
    bottom = min(height, bottom + pad_bottom)

    left, top, right, bottom = _expand_crop_to_ratio(
        left,
        top,
        right,
        bottom,
        width,
        height,
        PHOTO_OUTPUT_SIZE[0] / PHOTO_OUTPUT_SIZE[1],
    )
    return img.crop((left, top, right, bottom))


def _subject_bbox(img):
    if img.mode == "RGBA":
        alpha = img.getchannel("A")
        alpha_min, alpha_max = alpha.getextrema()
        if alpha_min < alpha_max:
            mask = alpha.point(lambda px: 255 if px > 10 else 0)
            bbox = mask.getbbox()
            if bbox:
                return bbox

    rgb = img.convert("RGB")
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255)))
    mask = diff.convert("L").point(lambda px: 255 if px > 12 else 0)
    return mask.getbbox()


def _expand_crop_to_ratio(left, top, right, bottom, max_width, max_height, target_ratio):
    crop_w = max(1, right - left)
    crop_h = max(1, bottom - top)
    current_ratio = crop_w / crop_h

    if current_ratio < target_ratio:
        desired_w = int(round(crop_h * target_ratio))
        extra = max(0, desired_w - crop_w)
        add_left = extra // 2
        add_right = extra - add_left
        left -= add_left
        right += add_right
    elif current_ratio > target_ratio:
        desired_h = int(round(crop_w / target_ratio))
        extra = max(0, desired_h - crop_h)
        add_top = int(round(extra * 0.75))
        add_bottom = extra - add_top
        top -= add_top
        bottom += add_bottom

    if left < 0:
        right = min(max_width, right - left)
        left = 0
    if right > max_width:
        overflow = right - max_width
        left = max(0, left - overflow)
        right = max_width
    if top < 0:
        bottom = min(max_height, bottom - top)
        top = 0
    if bottom > max_height:
        overflow = bottom - max_height
        top = max(0, top - overflow)
        bottom = max_height

    return int(left), int(top), int(right), int(bottom)


def _fit_nombre_text(text, spec):
    text = _normalize_fit_text(text, uppercase=spec.get("uppercase", True))
    base_size = spec.get("base_size", 1100)
    min_size = spec.get("min_size", 820)
    candidate_min_size = spec.get("candidate_min_size", min_size)
    preserve_min_size = spec.get("preserve_min_size", base_size)
    max_width = spec["max_width"]
    safety_ratio = spec.get("safety_ratio", 0.90)
    if not text:
        return {"text": "", "font_size": base_size}

    tokens = text.split()
    full_estimate = _estimate_text_width(text, base_size)
    if full_estimate <= max_width * safety_ratio:
        return {
            "text": text,
            "font_size": _fit_font_size(
                text,
                max_width,
                base_size=base_size,
                min_size=max(min_size, preserve_min_size - 180),
                safety_ratio=safety_ratio,
            ),
        }

    full_size = _fit_font_size(
        text,
        max_width,
        base_size=base_size,
        min_size=min_size,
        safety_ratio=safety_ratio,
    )
    if full_size >= preserve_min_size:
        return {"text": text, "font_size": full_size}
    if _is_single_compound_name(tokens):
        return {"text": text, "font_size": full_size}

    candidates = _nombre_candidates(text)
    for candidate in candidates[1:]:
        size = _fit_font_size(
            candidate,
            max_width,
            base_size=base_size,
            min_size=candidate_min_size,
            safety_ratio=safety_ratio,
        )
        if size >= 980 or size >= full_size + 30:
            return {"text": candidate, "font_size": size}

    return {"text": text, "font_size": full_size}


def _fit_simple_text(text, spec):
    text = _normalize_fit_text(text, uppercase=spec.get("uppercase", True))
    return {
        "text": text,
        "font_size": _fit_font_size(
            text,
            spec["max_width"],
            base_size=spec["base_size"],
            min_size=spec["min_size"],
            safety_ratio=spec.get("safety_ratio", 0.92),
        ),
    }


def _normalize_fit_text(text, *, uppercase=True):
    normalized = _compact_spaces(text)
    return normalized.upper() if uppercase else normalized


def _nombre_candidates(text):
    tokens = text.split()
    if not tokens:
        return [text]

    candidates = [text]
    first_group = _first_name_group(tokens)
    if first_group and first_group not in candidates:
        candidates.append(first_group)
    if tokens[0] not in candidates:
        candidates.append(tokens[0])
    return candidates


def _first_name_group(tokens):
    result = [tokens[0]]
    idx = 1
    while idx < len(tokens):
        token = tokens[idx]
        if token not in CONNECTOR_TOKENS:
            break
        result.append(token)
        if idx + 1 < len(tokens):
            result.append(tokens[idx + 1])
            idx += 2
            continue
        break
    return " ".join(result)


def _is_single_compound_name(tokens):
    if len(tokens) < 3:
        return False
    return len(tokens) <= 3 and any(token in CONNECTOR_TOKENS for token in tokens[1:-1])


def _fit_font_size(text, max_width, *, base_size, min_size, safety_ratio=0.97):
    text = _compact_spaces(text).upper()
    if not text:
        return base_size

    for size in range(base_size, min_size - 1, -5):
        if _estimate_text_width(text, size) <= max_width * safety_ratio:
            return size
    return min_size


def _estimate_text_width(text, font_size):
    pt = font_size / 100.0
    total = 0.0
    for char in text:
        if char == " ":
            total += 0.34
        elif char in "IJL1":
            total += 0.36
        elif char in "MWÑ@#%&":
            total += 0.92
        elif char.isdigit():
            total += 0.62
        else:
            total += 0.60
    return total * pt * 12700


def _set_shape_single_line(shape):
    body_pr = shape.find("./p:txBody/a:bodyPr", NS_P)
    if body_pr is None:
        return

    body_pr.set("wrap", "none")
    for child in list(body_pr):
        tag = child.tag.split("}")[-1]
        if tag in {"noAutofit", "normAutofit"}:
            body_pr.remove(child)

    if body_pr.find("./a:spAutoFit", NS_P) is None:
        body_pr.append(ET.Element(_qname(NS_P["a"], "spAutoFit")))


def _set_shape_alignment(shape, align):
    paragraph = shape.find("./p:txBody/a:p", NS_P)
    if paragraph is None:
        return

    p_pr = paragraph.find("./a:pPr", NS_P)
    if p_pr is None:
        p_pr = ET.Element(_qname(NS_P["a"], "pPr"))
        paragraph.insert(0, p_pr)
    p_pr.set("algn", align)


def _set_shape_width(shape, cx):
    ext = shape.find("./p:spPr/a:xfrm/a:ext", NS_P)
    if ext is not None:
        ext.set("cx", str(cx))


def _set_shape_font_size(shape, font_size):
    value = str(int(font_size))
    for node in shape.findall(".//a:rPr", NS_P):
        node.set("sz", value)
    for node in shape.findall(".//a:endParaRPr", NS_P):
        node.set("sz", value)
    for node in shape.findall(".//a:defRPr", NS_P):
        node.set("sz", value)


def _build_placeholder_photo():
    img = Image.new("RGB", PHOTO_OUTPUT_SIZE, (232, 236, 242))
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def _max_media_index(template_files):
    max_idx = 0
    for name in template_files:
        match = re.match(r"ppt/media/image(\d+)\.\w+$", name)
        if match:
            max_idx = max(max_idx, int(match.group(1)))
    return max_idx


def _update_presentation_relationships(rels_root, slide_targets):
    slide_rels = [
        rel for rel in rels_root.findall("./rel:Relationship", NS_REL)
        if rel.get("Type") == REL_TYPE_SLIDE
    ]
    for rel in slide_rels:
        rels_root.remove(rel)

    existing_ids = [
        int(match.group(1))
        for rel in rels_root.findall("./rel:Relationship", NS_REL)
        for match in [re.match(r"rId(\d+)$", rel.get("Id", ""))]
        if match
    ]
    next_id = max(existing_ids, default=0) + 1
    entries = []

    for target in slide_targets:
        rel_id = f"rId{next_id}"
        next_id += 1
        rel_el = ET.Element(_qname(NS_REL["rel"], "Relationship"))
        rel_el.set("Id", rel_id)
        rel_el.set("Type", REL_TYPE_SLIDE)
        rel_el.set("Target", target)
        rels_root.append(rel_el)
        entries.append((rel_id, target))

    return entries


def _update_presentation_xml(presentation_root, slide_rel_entries):
    slide_list = presentation_root.find("./p:sldIdLst", NS_P)
    if slide_list is None:
        raise ValueError("No se encontró sldIdLst en presentation.xml")

    current_ids = [int(node.get("id", "0")) for node in slide_list.findall("./p:sldId", NS_P)]
    for node in list(slide_list):
        slide_list.remove(node)

    next_slide_id = max(current_ids, default=255)
    for rel_id, _target in slide_rel_entries:
        next_slide_id += 1
        slide_el = ET.Element(_qname(NS_P["p"], "sldId"))
        slide_el.set("id", str(next_slide_id))
        slide_el.set(_qname(NS_P["r"], "id"), rel_id)
        slide_list.append(slide_el)


def _update_content_types(content_root, slide_count):
    for override in list(content_root.findall("./ct:Override", NS_CT)):
        if override.get("PartName", "").startswith("/ppt/slides/slide"):
            content_root.remove(override)

    for idx in range(1, slide_count + 1):
        override = ET.Element(_qname(NS_CT["ct"], "Override"))
        override.set("PartName", f"/ppt/slides/slide{idx}.xml")
        override.set("ContentType", SLIDE_CONTENT_TYPE)
        content_root.append(override)


def _update_app_xml(app_root, slide_count):
    slides_node = app_root.find("./app:Slides", NS_APP)
    if slides_node is not None:
        slides_node.text = str(slide_count)

    heading_vector = app_root.find("./app:HeadingPairs/vt:vector", NS_APP)
    if heading_vector is not None:
        for child in list(heading_vector):
            heading_vector.remove(child)
        pairs = [
            ("lpstr", "Fuentes usadas"),
            ("i4", "3"),
            ("lpstr", "Tema"),
            ("i4", "1"),
            ("lpstr", "Títulos de diapositiva"),
            ("i4", str(slide_count)),
        ]
        heading_vector.set("size", str(len(pairs)))
        for tag, value in pairs:
            variant = ET.Element(_qname(NS_APP["vt"], "variant"))
            inner = ET.SubElement(variant, _qname(NS_APP["vt"], tag))
            inner.text = value
            heading_vector.append(variant)

    titles_vector = app_root.find("./app:TitlesOfParts/vt:vector", NS_APP)
    if titles_vector is not None:
        for child in list(titles_vector):
            titles_vector.remove(child)
        values = [
            "Arial Narrow",
            "Basis Grotesque Pro Light",
            "Arial",
            "Diseño predeterminado",
        ] + ["Presentación de PowerPoint"] * slide_count
        titles_vector.set("size", str(len(values)))
        for value in values:
            title = ET.Element(_qname(NS_APP["vt"], "lpstr"))
            title.text = value
            titles_vector.append(title)


def _update_core_xml(core_root):
    modified = core_root.find("./dcterms:modified", NS_CORE)
    if modified is not None:
        modified.text = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _next_shape_id(slide_root):
    ids = []
    for node in slide_root.findall(".//*[@id]"):
        raw = node.get("id")
        if raw and raw.isdigit():
            ids.append(int(raw))
    return max(ids, default=4000) + 1


def _next_rel_id(rels_root):
    ids = []
    for rel in rels_root.findall("./rel:Relationship", NS_REL):
        match = re.match(r"rId(\d+)$", rel.get("Id", ""))
        if match:
            ids.append(int(match.group(1)))
    return f"rId{max(ids, default=0) + 1}"


def _xml_bytes(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _qname(namespace, tag):
    return f"{{{namespace}}}{tag}"
