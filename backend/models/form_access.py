"""
Modelos para controlar el acceso temporal al formulario publico.
"""
from datetime import datetime

from db import db


class FormularioConvocatoria(db.Model):
    __tablename__ = "formulario_convocatorias"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text)
    fecha_inicio = db.Column(db.DateTime, nullable=False)
    fecha_fin = db.Column(db.DateTime, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado_por = db.Column(db.String(50))
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    fecha_actualizacion = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    registros = db.relationship(
        "FormularioConvocatoriaDni",
        back_populates="convocatoria",
        lazy="selectin",
        cascade="all, delete-orphan",
    )


class FormularioConvocatoriaDni(db.Model):
    __tablename__ = "formulario_convocatoria_dnis"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    convocatoria_id = db.Column(
        db.Integer,
        db.ForeignKey("formulario_convocatorias.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dni = db.Column(db.String(15), nullable=False, index=True)
    nombre_referencia = db.Column(db.String(200))
    activo = db.Column(db.Boolean, default=True, nullable=False)
    intentos = db.Column(db.Integer, default=0, nullable=False)
    primer_acceso = db.Column(db.DateTime)
    ultimo_acceso = db.Column(db.DateTime)
    fecha_completado = db.Column(db.DateTime)
    postulante_id = db.Column(db.Integer)
    fecha_carga = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    convocatoria = db.relationship("FormularioConvocatoria", back_populates="registros")
