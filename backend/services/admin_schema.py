from db import db


def ensure_admin_schema():
    statements = [
        "ALTER TABLE admin_usuarios ADD COLUMN IF NOT EXISTS rol VARCHAR(50) DEFAULT 'SUPERADMIN'",
        "ALTER TABLE admin_usuarios ADD COLUMN IF NOT EXISTS permisos TEXT",
        "UPDATE admin_usuarios SET rol = 'SUPERADMIN' WHERE rol IS NULL OR rol = ''",
    ]

    try:
        for stmt in statements:
            db.session.execute(db.text(stmt))
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print(f"[Admin Schema] No se pudo asegurar esquema de usuarios: {exc}")
