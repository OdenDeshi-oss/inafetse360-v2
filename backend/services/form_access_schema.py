from db import db


def ensure_form_access_schema():
    statements = [
        """
        CREATE TABLE IF NOT EXISTS formulario_convocatorias (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(150) NOT NULL,
            descripcion TEXT,
            fecha_inicio TIMESTAMP NOT NULL,
            fecha_fin TIMESTAMP NOT NULL,
            activo BOOLEAN DEFAULT TRUE NOT NULL,
            creado_por VARCHAR(50),
            fecha_creacion TIMESTAMP DEFAULT NOW() NOT NULL,
            fecha_actualizacion TIMESTAMP DEFAULT NOW() NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS formulario_convocatoria_dnis (
            id SERIAL PRIMARY KEY,
            convocatoria_id INT NOT NULL REFERENCES formulario_convocatorias(id) ON DELETE CASCADE,
            dni VARCHAR(15) NOT NULL,
            nombre_referencia VARCHAR(200),
            activo BOOLEAN DEFAULT TRUE NOT NULL,
            intentos INT DEFAULT 0 NOT NULL,
            primer_acceso TIMESTAMP NULL,
            ultimo_acceso TIMESTAMP NULL,
            fecha_completado TIMESTAMP NULL,
            postulante_id INT NULL,
            fecha_carga TIMESTAMP DEFAULT NOW() NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_formulario_convocatorias_fechas ON formulario_convocatorias(fecha_inicio, fecha_fin)",
        "CREATE INDEX IF NOT EXISTS idx_formulario_convocatorias_activo ON formulario_convocatorias(activo)",
        "CREATE INDEX IF NOT EXISTS idx_formulario_convocatoria_dnis_dni ON formulario_convocatoria_dnis(dni)",
        "CREATE INDEX IF NOT EXISTS idx_formulario_convocatoria_dnis_convocatoria ON formulario_convocatoria_dnis(convocatoria_id)",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'uq_formulario_convocatoria_dni'
            ) THEN
                ALTER TABLE formulario_convocatoria_dnis
                ADD CONSTRAINT uq_formulario_convocatoria_dni UNIQUE (convocatoria_id, dni);
            END IF;
        END $$;
        """,
    ]

    try:
        for stmt in statements:
            db.session.execute(db.text(stmt))
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print(f"[Form Access Schema] No se pudo asegurar esquema de convocatorias: {exc}")
