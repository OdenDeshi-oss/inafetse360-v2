import axios from 'axios'

const buildApiBaseUrl = () => {
  const rawBaseUrl = String(import.meta.env.VITE_API_URL || '').trim()
  if (!rawBaseUrl) return '/api'

  const normalized = rawBaseUrl.replace(/\/+$/, '')
  return normalized.endsWith('/api') ? normalized : `${normalized}/api`
}

const api = axios.create({ baseURL: buildApiBaseUrl() })

// Interceptor para token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('usuario')

      if (typeof window !== 'undefined' && window.location.pathname !== '/admin/login') {
        window.location.replace('/admin/login')
      }
    }
    return Promise.reject(error)
  }
)

// ── Auth ──
export const login = (username, password) => api.post('/login', { username, password })
export const verificarAuth = () => api.get('/auth/verificar')

// ── Catálogos ──
export const obtenerCatalogos = () => api.get('/catalogos')
export const listarTiposCatalogo = () => api.get('/catalogos/tipos')
export const listarCatalogo = (tipo) => api.get(`/catalogos/${tipo}`)
export const crearItemCatalogo = (tipo, data) => api.post(`/catalogos/${tipo}`, data)
export const editarItemCatalogo = (tipo, id, data) => api.put(`/catalogos/${tipo}/${id}`, data)
export const eliminarItemCatalogo = (tipo, id) => api.delete(`/catalogos/${tipo}/${id}`)

// ── Postulantes (público) ──
export const buscarPorDni = (data) => api.post('/postulante/buscar', data)
export const crearPostulante = (data) => api.post('/postulante', data)
export const actualizarPostulante = (id, data) => api.put(`/postulante/${id}`, data)
export const descargarConstanciaPublica = (token) =>
  api.get(`/postulante/constancia-publica/${token}`, { responseType: 'blob' })

// ── Postulantes (admin) ──
export const listarPostulantes = (filtros = {}) => {
  const params = {}
  if (filtros.fecha_desde) params.fecha_desde = filtros.fecha_desde
  if (filtros.fecha_hasta) params.fecha_hasta = filtros.fecha_hasta
  if (filtros.grupo) params.grupo = filtros.grupo
  if (filtros.dni) params.dni = filtros.dni
  return api.get('/postulantes', { params })
}
export const obtenerKPIs = () => api.get('/postulantes/kpis')
export const asignarGrupo = (ids, grupo) => api.post('/postulantes/asignar-grupo', { ids, grupo })
export const buscarDniAdmin = (data) => api.post('/admin/postulantes/buscar-dni', data)
export const crearPostulanteAdmin = (data) => api.post('/admin/postulantes', data)
export const eliminarPostulanteAdmin = (id) => api.delete(`/admin/postulantes/${id}`)

// ── Fotos ──
export const procesarFotoDni = (imagen, dni, accessToken) =>
  api.post('/foto/dni', { imagen, dni, access_token: accessToken })
export const subirFotoBanco = (imagen, dni, accessToken) =>
  api.post('/foto/banco', { imagen, dni, access_token: accessToken })

// ── PDF Constancia ──
export const descargarConstancia = (id) => api.get(`/postulante/${id}/constancia`, { responseType: 'blob' })

// ── Documentos v5 ──
export const listarTiposDocumento = () => api.get('/documentos/tipos')

export const descargarPlantillaExcel = (ids = []) =>
  api.get('/documentos/plantilla-excel', {
    responseType: 'blob',
    params: ids.length ? { ids: ids.join(',') } : {}
  })

export const cargarExcelDocumentos = (file) => {
  const formData = new FormData()
  formData.append('archivo', file)
  return api.post('/documentos/cargar-excel', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const generarDocumentos = (ids, tipos, formato, excelData) =>
  api.post('/documentos/generar', { ids, tipos, formato, excel_data: excelData }, { responseType: 'blob' })

export const procesarFotocheckAmarillo = (texto) =>
  api.post('/documentos/fotocheck-amarillo/procesar', { texto })

export const generarFotocheckAmarillo = (registros) =>
  api.post('/documentos/fotocheck-amarillo/generar', { registros }, { responseType: 'blob' })

export const listarUsuariosAdmin = () => api.get('/admin/usuarios')
export const crearUsuarioAdmin = (data) => api.post('/admin/usuarios', data)
export const actualizarUsuarioAdmin = (id, data) => api.put(`/admin/usuarios/${id}`, data)
export const obtenerRolesPermisos = () => api.get('/admin/roles-permisos')
export const listarAccesosFormulario = (filtros = {}) => api.get('/admin/formulario-accesos', { params: filtros })
export const obtenerAccesoFormulario = (id) => api.get(`/admin/formulario-accesos/${id}`)
export const crearAccesoFormulario = (data) => api.post('/admin/formulario-accesos', data)
export const actualizarAccesoFormulario = (id, data) => api.put(`/admin/formulario-accesos/${id}`, data)
export const agregarDnisAccesoFormulario = (id, dnisText) =>
  api.post(`/admin/formulario-accesos/${id}/dnis`, { dnis_text: dnisText })
export const eliminarDniAccesoFormulario = (id, registroId) =>
  api.delete(`/admin/formulario-accesos/${id}/dnis/${registroId}`)
export const validarAccesoFormulario = (data) => api.post('/formulario-acceso/validar', data)

export const exportarPostulantesExcel = (filtros = {}) =>
  api.get('/admin/exportar/postulantes', {
    params: filtros,
    responseType: 'blob',
  })

export const descargarCuentasBancarias = (filtros = {}) =>
  api.get('/admin/exportar/cuentas-bancarias', {
    params: filtros,
    responseType: 'blob',
  })

export default api
