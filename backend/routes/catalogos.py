"""
Rutas CRUD para catálogos v4.
Cada catálogo es una tabla independiente (distritos, sexo, bancos, etc.)
"""
from flask import Blueprint, request, jsonify
from db import db
from routes.auth import token_requerido, permiso_requerido

catalogos_bp = Blueprint("catalogos", __name__)

# ── Mapeo de tablas de catálogo ──────────────────────────
# Cada tabla tiene: id, descripcion, orden (opcional), activo (opcional)

CATALOG_TABLES = {
    "distritos": "distritos",
    "sexo": "sexo",
    "estado_civil": "estado_civil",
    "bancos": "bancos",
    "tallas_camisa": "tallas_camisa",
    "tallas_pantalon": "tallas_pantalon",
    "tallas_calzado": "tallas_calzado",
    "grados_instruccion": "grados_instruccion",
    "sistemas_pensionarios": "sistemas_pensionarios",
}

CATALOG_LABELS = {
    "distritos": "Distritos",
    "sexo": "Sexo",
    "estado_civil": "Estado Civil",
    "bancos": "Bancos",
    "tallas_camisa": "Tallas Camisa",
    "tallas_pantalon": "Tallas Pantalón",
    "tallas_calzado": "Tallas Calzado",
    "grados_instruccion": "Grados Instrucción",
    "sistemas_pensionarios": "Sistemas Pensionarios",
}


def _get_items(table_name):
    """Consulta genérica a cualquier tabla de catálogo."""
    sql = db.text(f"SELECT id, descripcion FROM {table_name} ORDER BY id")
    rows = db.session.execute(sql).fetchall()
    return [{"id": r[0], "descripcion": r[1]} for r in rows]


# ── GET /api/catalogos ── Retorna TODOS los catálogos ──
@catalogos_bp.route("/api/catalogos", methods=["GET"])
def obtener_todos():
    resultado = {}
    for key, table in CATALOG_TABLES.items():
        try:
            resultado[key] = _get_items(table)
        except Exception as e:
            print(f"[CATALOGOS] Error al leer {table}: {e}")
            resultado[key] = []
    return jsonify(resultado), 200


# ── GET /api/catalogos/tipos ── Lista de catálogos disponibles ──
@catalogos_bp.route("/api/catalogos/tipos", methods=["GET"])
def listar_tipos():
    tipos = [
        {"key": k, "label": CATALOG_LABELS.get(k, k), "table": v}
        for k, v in CATALOG_TABLES.items()
    ]
    return jsonify(tipos), 200


# ── GET /api/catalogos/<tipo> ── Items de un catálogo ──
@catalogos_bp.route("/api/catalogos/<tipo>", methods=["GET"])
def listar_catalogo(tipo):
    table = CATALOG_TABLES.get(tipo)
    if not table:
        return jsonify({"error": f"Catálogo '{tipo}' no existe"}), 404
    try:
        items = _get_items(table)
        return jsonify(items), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── POST /api/catalogos/<tipo> ── Crear item ──
@catalogos_bp.route("/api/catalogos/<tipo>", methods=["POST"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def crear_item(usuario_actual, tipo):
    table = CATALOG_TABLES.get(tipo)
    if not table:
        return jsonify({"error": f"Catálogo '{tipo}' no existe"}), 404

    data = request.get_json()
    descripcion = (data.get("descripcion") or "").strip().upper()
    if not descripcion:
        return jsonify({"error": "Descripción requerida"}), 400

    try:
        sql = db.text(f"INSERT INTO {table} (descripcion) VALUES (:desc) RETURNING id")
        result = db.session.execute(sql, {"desc": descripcion})
        db.session.commit()
        new_id = result.fetchone()[0]
        return jsonify({"id": new_id, "descripcion": descripcion}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ── PUT /api/catalogos/<tipo>/<id> ── Editar item ──
@catalogos_bp.route("/api/catalogos/<tipo>/<int:item_id>", methods=["PUT"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def editar_item(usuario_actual, tipo, item_id):
    table = CATALOG_TABLES.get(tipo)
    if not table:
        return jsonify({"error": f"Catálogo '{tipo}' no existe"}), 404

    data = request.get_json()
    descripcion = (data.get("descripcion") or "").strip().upper()
    if not descripcion:
        return jsonify({"error": "Descripción requerida"}), 400

    try:
        sql = db.text(f"UPDATE {table} SET descripcion = :desc WHERE id = :id")
        db.session.execute(sql, {"desc": descripcion, "id": item_id})
        db.session.commit()
        return jsonify({"id": item_id, "descripcion": descripcion}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ── DELETE /api/catalogos/<tipo>/<id> ── Eliminar item ──
@catalogos_bp.route("/api/catalogos/<tipo>/<int:item_id>", methods=["DELETE"])
@token_requerido
@permiso_requerido("catalogos_gestionar")
def eliminar_item(usuario_actual, tipo, item_id):
    table = CATALOG_TABLES.get(tipo)
    if not table:
        return jsonify({"error": f"Catálogo '{tipo}' no existe"}), 404

    try:
        sql = db.text(f"DELETE FROM {table} WHERE id = :id")
        db.session.execute(sql, {"id": item_id})
        db.session.commit()
        return jsonify({"mensaje": "Eliminado"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"No se puede eliminar: puede estar en uso. {e}"}), 500
