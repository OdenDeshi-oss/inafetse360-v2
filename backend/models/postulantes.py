"""
Modelo de PostulantePreliminar v4.
"""
from db import db
from datetime import datetime


class PostulantePreliminar(db.Model):
    __tablename__ = "postulantes_preliminar"

    id = db.Column(db.Integer, primary_key=True)
    dni = db.Column(db.String(12), nullable=False, index=True)
    nacionalidad = db.Column(db.String(20), default="PERUANA")
    apellido_paterno = db.Column(db.String(100), nullable=False)
    apellido_materno = db.Column(db.String(100), nullable=False)
    nombres = db.Column(db.String(150), nullable=False)
    apellidos_nombres = db.Column(db.String(300))
    fecha_nacimiento = db.Column(db.Date)
    edad = db.Column(db.Integer)
    sexo_id = db.Column(db.Integer, db.ForeignKey("sexo.id"))
    estado_civil_id = db.Column(db.Integer, db.ForeignKey("estado_civil.id"))

    direccion = db.Column(db.String(50))
    direccion_referencia = db.Column(db.String(200))
    departamento = db.Column(db.String(50))
    provincia = db.Column(db.String(50))
    distrito_id = db.Column(db.Integer, db.ForeignKey("distritos.id"))

    celular = db.Column(db.String(9))
    celular_secundario = db.Column(db.String(9))
    correo = db.Column(db.String(150))

    talla_camisa_id = db.Column(db.Integer, db.ForeignKey("tallas_camisa.id"))
    talla_pantalon_id = db.Column(db.Integer, db.ForeignKey("tallas_pantalon.id"))
    talla_calzado_id = db.Column(db.Integer, db.ForeignKey("tallas_calzado.id"))

    grado_instruccion_id = db.Column(db.Integer, db.ForeignKey("grados_instruccion.id"))

    pension_situacion = db.Column(db.String(20))
    pension_tipo = db.Column(db.String(10))

    banco_id = db.Column(db.Integer, db.ForeignKey("bancos.id"))

    puesto = db.Column(db.String(100))
    empresa = db.Column(db.String(150))
    tiempo_trabajo = db.Column(db.String(50))

    contacto_nombre = db.Column(db.String(200))
    contacto_parentesco = db.Column(db.String(50))
    contacto_celular = db.Column(db.String(9))

    foto_url = db.Column(db.String(500))
    foto_banco_url = db.Column(db.String(500))

    grupo = db.Column(db.Integer)

    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relaciones
    distrito_rel = db.relationship("Distrito", foreign_keys=[distrito_id], lazy="joined")
    estado_civil_rel = db.relationship("EstadoCivil", foreign_keys=[estado_civil_id], lazy="joined")
    sexo_rel = db.relationship("Sexo", foreign_keys=[sexo_id], lazy="joined")
    talla_camisa_rel = db.relationship("TallaCamisa", foreign_keys=[talla_camisa_id], lazy="joined")
    talla_pantalon_rel = db.relationship("TallaPantalon", foreign_keys=[talla_pantalon_id], lazy="joined")
    talla_calzado_rel = db.relationship("TallaCalzado", foreign_keys=[talla_calzado_id], lazy="joined")
    grado_instruccion_rel = db.relationship("GradoInstruccion", foreign_keys=[grado_instruccion_id], lazy="joined")
    banco_rel = db.relationship("Banco", foreign_keys=[banco_id], lazy="joined")

    def to_dict(self):
        return {
            "id": self.id,
            "dni": self.dni,
            "nacionalidad": self.nacionalidad,
            "apellido_paterno": self.apellido_paterno,
            "apellido_materno": self.apellido_materno,
            "nombres": self.nombres,
            "apellidos_nombres": self.apellidos_nombres,
            "fecha_nacimiento": self.fecha_nacimiento.isoformat() if self.fecha_nacimiento else None,
            "edad": self.edad,
            "sexo_id": self.sexo_id,
            "sexo": self.sexo_rel.descripcion if self.sexo_rel else None,
            "estado_civil_id": self.estado_civil_id,
            "estado_civil": self.estado_civil_rel.descripcion if self.estado_civil_rel else None,
            "direccion": self.direccion,
            "direccion_referencia": self.direccion_referencia,
            "departamento": self.departamento,
            "provincia": self.provincia,
            "distrito_id": self.distrito_id,
            "distrito": self.distrito_rel.descripcion if self.distrito_rel else None,
            "celular": self.celular,
            "celular_secundario": self.celular_secundario,
            "correo": self.correo,
            "talla_camisa_id": self.talla_camisa_id,
            "talla_camisa": self.talla_camisa_rel.descripcion if self.talla_camisa_rel else None,
            "talla_pantalon_id": self.talla_pantalon_id,
            "talla_pantalon": self.talla_pantalon_rel.descripcion if self.talla_pantalon_rel else None,
            "talla_calzado_id": self.talla_calzado_id,
            "talla_calzado": self.talla_calzado_rel.descripcion if self.talla_calzado_rel else None,
            "grado_instruccion_id": self.grado_instruccion_id,
            "grado_instruccion": self.grado_instruccion_rel.descripcion if self.grado_instruccion_rel else None,
            "pension_situacion": self.pension_situacion,
            "pension_tipo": self.pension_tipo,
            "banco_id": self.banco_id,
            "banco": self.banco_rel.descripcion if self.banco_rel else None,
            "puesto": self.puesto,
            "empresa": self.empresa,
            "tiempo_trabajo": self.tiempo_trabajo,
            "contacto_nombre": self.contacto_nombre,
            "contacto_parentesco": self.contacto_parentesco,
            "contacto_celular": self.contacto_celular,
            "foto_url": self.foto_url,
            "foto_banco_url": self.foto_banco_url,
            "grupo": self.grupo,
            "fecha_registro": self.fecha_registro.isoformat() if self.fecha_registro else None,
            "fecha_actualizacion": self.fecha_actualizacion.isoformat() if self.fecha_actualizacion else None,
        }