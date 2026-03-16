export const ADMIN_PERMISSION_KEYS = [
  'dashboard_ver',
  'postulantes_ver',
  'postulantes_asignar_grupo',
  'postulantes_gestionar',
  'dashboard_exportar_excel',
  'dashboard_descargar_cuentas',
  'documentos_ver',
  'documentos_dj',
  'documentos_contrato',
  'documentos_compromiso',
  'documentos_fotocheck',
  'documentos_fotocheck_amarillo',
  'accesos_gestionar',
  'catalogos_gestionar',
  'usuarios_gestionar',
]

export const ROLE_OPTIONS = [
  { key: 'SUPERADMIN', label: 'Superadmin' },
  { key: 'SELECCION_PERSONAL', label: 'Seleccion de Personal' },
  { key: 'PERSONALIZADO', label: 'Personalizado' },
]

export const PERMISSION_OPTIONS = [
  { key: 'dashboard_ver', label: 'Ver dashboard' },
  { key: 'postulantes_ver', label: 'Ver postulantes y ficha' },
  { key: 'postulantes_asignar_grupo', label: 'Asignar grupo' },
  { key: 'postulantes_gestionar', label: 'Gestionar postulantes' },
  { key: 'dashboard_exportar_excel', label: 'Exportar Excel filtrado' },
  { key: 'dashboard_descargar_cuentas', label: 'Descargar cuentas bancarias' },
  { key: 'documentos_ver', label: 'Ver modulo documentos' },
  { key: 'documentos_dj', label: 'Generar DJ' },
  { key: 'documentos_contrato', label: 'Generar contratos' },
  { key: 'documentos_compromiso', label: 'Generar compromisos' },
  { key: 'documentos_fotocheck', label: 'Generar fotocheck azul' },
  { key: 'documentos_fotocheck_amarillo', label: 'Generar fotocheck amarillo' },
  { key: 'accesos_gestionar', label: 'Gestionar accesos al formulario' },
  { key: 'catalogos_gestionar', label: 'Gestionar catalogos' },
  { key: 'usuarios_gestionar', label: 'Gestionar usuarios' },
]

export const ROLE_DEFAULTS = {
  SUPERADMIN: [...ADMIN_PERMISSION_KEYS],
  SELECCION_PERSONAL: [
    'dashboard_ver',
    'postulantes_ver',
    'postulantes_gestionar',
    'documentos_ver',
    'documentos_dj',
    'documentos_contrato',
    'documentos_compromiso',
    'accesos_gestionar',
  ],
  PERSONALIZADO: [],
}

export function getStoredAdminUser() {
  try {
    const raw = localStorage.getItem('usuario')
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object') return null
    if (!Array.isArray(parsed.permisos) || !parsed.rol) {
      return { ...parsed, rol: 'SUPERADMIN', permisos: [...ADMIN_PERMISSION_KEYS] }
    }
    return parsed
  } catch {
    return null
  }
}

export function hasAdminPermission(usuario, permiso) {
  if (!usuario) return false
  if ((usuario.rol || '').toUpperCase() === 'SUPERADMIN') return true
  return Array.isArray(usuario.permisos) && usuario.permisos.includes(permiso)
}

export function applyRoleDefaults(role) {
  return [...(ROLE_DEFAULTS[role] || [])]
}
