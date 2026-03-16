"""
Modelo de usuarios administradores.
Maneja autenticación JWT para el panel admin.
"""
import json
from datetime import datetime
from db import db

PERMISOS_DISPONIBLES = [
    "dashboard_ver",
    "postulantes_ver",
    "postulantes_asignar_grupo",
    "postulantes_gestionar",
    "dashboard_exportar_excel",
    "dashboard_descargar_cuentas",
    "documentos_ver",
    "documentos_dj",
    "documentos_contrato",
    "documentos_compromiso",
    "documentos_fotocheck",
    "documentos_fotocheck_amarillo",
    "accesos_gestionar",
    "catalogos_gestionar",
    "usuarios_gestionar",
]

ROLES_PREDETERMINADOS = {
    "SUPERADMIN": list(PERMISOS_DISPONIBLES),
    "SELECCION_PERSONAL": [
        "dashboard_ver",
        "postulantes_ver",
        "postulantes_gestionar",
        "documentos_ver",
        "documentos_dj",
        "documentos_contrato",
        "documentos_compromiso",
        "accesos_gestionar",
    ],
    "PERSONALIZADO": [],
}


class AdminUsuario(db.Model):
    __tablename__ = "admin_usuarios"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    nombre_completo = db.Column(db.String(150), nullable=False)
    rol = db.Column(db.String(50), default="SUPERADMIN")
    permisos = db.Column(db.Text)
    activo = db.Column(db.Boolean, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

    def permisos_lista(self):
        if (self.rol or "").upper() == "SUPERADMIN":
            return list(PERMISOS_DISPONIBLES)

        raw = (self.permisos or "").strip()
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    cleaned = [str(item).strip() for item in parsed if str(item).strip()]
                    return [perm for perm in cleaned if perm in PERMISOS_DISPONIBLES]
            except json.JSONDecodeError:
                cleaned = [item.strip() for item in raw.split(",") if item.strip()]
                return [perm for perm in cleaned if perm in PERMISOS_DISPONIBLES]

        return list(ROLES_PREDETERMINADOS.get((self.rol or "PERSONALIZADO").upper(), []))

    def set_permisos(self, permisos):
        cleaned = []
        for permiso in permisos or []:
            perm = str(permiso).strip()
            if perm and perm in PERMISOS_DISPONIBLES and perm not in cleaned:
                cleaned.append(perm)
        self.permisos = json.dumps(cleaned, ensure_ascii=True)

    def tiene_permiso(self, permiso):
        return permiso in self.permisos_lista()

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "nombre_completo": self.nombre_completo,
            "rol": self.rol or "PERSONALIZADO",
            "permisos": self.permisos_lista(),
            "activo": self.activo,
        }
