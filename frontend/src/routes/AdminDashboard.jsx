import React, { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'react-toastify'
import {
  FiUsers, FiCalendar, FiCamera, FiLayers, FiSearch, FiDownload, FiLogOut,
  FiFilter, FiCheck, FiX, FiEye, FiGrid, FiFileText, FiPlus, FiEdit2, FiTrash2,
  FiLock,
  FiRefreshCw, FiChevronDown, FiChevronUp, FiUpload, FiFile, FiShield
} from 'react-icons/fi'
import {
  obtenerKPIs, listarPostulantes, obtenerCatalogos, descargarConstancia, verificarAuth,
  asignarGrupo, buscarDniAdmin, crearPostulanteAdmin, eliminarPostulanteAdmin,
  listarCatalogo, crearItemCatalogo, editarItemCatalogo, eliminarItemCatalogo,
  cargarExcelDocumentos, generarDocumentos, descargarPlantillaExcel,
  procesarFotocheckAmarillo, generarFotocheckAmarillo,
  listarUsuariosAdmin, crearUsuarioAdmin, actualizarUsuarioAdmin,
  obtenerRolesPermisos, exportarPostulantesExcel, descargarCuentasBancarias
} from '../api.js'
import {
  ADMIN_PERMISSION_KEYS,
  ROLE_OPTIONS,
  PERMISSION_OPTIONS,
  applyRoleDefaults,
  getStoredAdminUser,
  hasAdminPermission,
} from '../utils/adminAccess.js'
import AccesosTab from '../components/admin/AccesosTab.jsx'

const NAVY = '#1B2A4A'
const GOLD = '#F5C518'

const TAB_DEFS = [
  { key: 'dashboard', label: 'Dashboard', icon: FiGrid, permission: 'dashboard_ver' },
  { key: 'catalogos', label: 'Catálogos', icon: FiLayers, permission: 'catalogos_gestionar' },
  { key: 'documentos', label: 'Documentos', icon: FiFileText, permission: 'documentos_ver' },
  { key: 'accesos', label: 'Accesos', icon: FiLock, permission: 'accesos_gestionar' },
  { key: 'usuarios', label: 'Usuarios', icon: FiShield, permission: 'usuarios_gestionar' },
]

const CATALOGO_TIPOS = [
  { key: 'sexo', label: 'Sexo', tabla: 'sexo' },
  { key: 'estado_civil', label: 'Estado Civil', tabla: 'estado_civil' },
  { key: 'distritos', label: 'Distritos', tabla: 'distritos' },
  { key: 'tallas_camisa', label: 'Tallas Camisa', tabla: 'tallas_camisa' },
  { key: 'tallas_pantalon', label: 'Tallas Pantalón', tabla: 'tallas_pantalon' },
  { key: 'tallas_calzado', label: 'Tallas Calzado', tabla: 'tallas_calzado' },
  { key: 'grados_instruccion', label: 'Grados Instrucción', tabla: 'grados_instruccion' },
  { key: 'bancos', label: 'Bancos', tabla: 'bancos' },
]

const ROLE_LABELS = Object.fromEntries(ROLE_OPTIONS.map(item => [item.key, item.label]))
const PERMISSION_LABELS = Object.fromEntries(PERMISSION_OPTIONS.map(item => [item.key, item.label]))
const PERMISSION_GROUPS = [
  {
    key: 'dashboard',
    label: 'Dashboard y Postulantes',
    permisos: [
      'dashboard_ver',
      'postulantes_ver',
      'postulantes_asignar_grupo',
      'postulantes_gestionar',
      'dashboard_exportar_excel',
      'dashboard_descargar_cuentas',
    ],
  },
  {
    key: 'documentos',
    label: 'Documentos',
    permisos: [
      'documentos_ver',
      'documentos_dj',
      'documentos_contrato',
      'documentos_compromiso',
      'documentos_fotocheck',
      'documentos_fotocheck_amarillo',
    ],
  },
  {
    key: 'catalogos',
    label: 'Catálogos',
    permisos: ['catalogos_gestionar'],
  },
  {
    key: 'accesos',
    label: 'Accesos al Formulario',
    permisos: ['accesos_gestionar'],
  },
  {
    key: 'usuarios',
    label: 'Usuarios',
    permisos: ['usuarios_gestionar'],
  },
]

function normalizarPermisosUsuario(permisos = [], rol = 'PERSONALIZADO') {
  if ((rol || '').toUpperCase() === 'SUPERADMIN') {
    return [...ADMIN_PERMISSION_KEYS]
  }

  const set = new Set((permisos || []).filter(Boolean))

  if (set.has('postulantes_asignar_grupo')) {
    set.add('postulantes_ver')
    set.add('dashboard_ver')
  }
  if (set.has('postulantes_gestionar')) {
    set.add('postulantes_ver')
    set.add('dashboard_ver')
  }
  if (set.has('dashboard_exportar_excel') || set.has('dashboard_descargar_cuentas')) {
    set.add('dashboard_ver')
  }
  if (
    set.has('documentos_dj') ||
    set.has('documentos_contrato') ||
    set.has('documentos_compromiso') ||
    set.has('documentos_fotocheck') ||
    set.has('documentos_fotocheck_amarillo')
  ) {
    set.add('documentos_ver')
  }

  return ADMIN_PERMISSION_KEYS.filter(key => set.has(key))
}

function buildUsuarioForm(usuario = null) {
  if (!usuario) {
    const rol = 'SELECCION_PERSONAL'
    return {
      username: '',
      nombre_completo: '',
      password: '',
      rol,
      permisos: normalizarPermisosUsuario(applyRoleDefaults(rol), rol),
      activo: true,
    }
  }

  const rol = (usuario.rol || 'PERSONALIZADO').toUpperCase()
  const permisos = normalizarPermisosUsuario(usuario.permisos || applyRoleDefaults(rol), rol)

  return {
    username: usuario.username || '',
    nombre_completo: usuario.nombre_completo || '',
    password: '',
    rol,
    permisos,
    activo: usuario.activo !== false,
  }
}

const CONTACTO_PARENTESCO_OPCIONES = ['PADRE', 'MADRE', 'ESPOSO(A)', 'HERMANO(A)', 'HIJO(A)', 'OTRO']

function buildDashboardPostulanteForm() {
  return {
    dni: '',
    nacionalidad: 'PERUANA',
    apellido_paterno: '',
    apellido_materno: '',
    nombres: '',
    fecha_nacimiento: '',
    sexo_id: '',
    estado_civil_id: '',
    direccion: '',
    direccion_referencia: '',
    departamento: '',
    provincia: '',
    distrito_id: '',
    celular: '',
    celular_secundario: '',
    correo: '',
    talla_camisa_id: '',
    talla_pantalon_id: '',
    talla_calzado_id: '',
    grado_instruccion_id: '',
    pension_situacion: '',
    pension_tipo: '',
    banco_modo: '',
    banco_id: '',
    foto_banco_url: '',
    puesto: '',
    empresa: '',
    tiempo_trabajo: '',
    contacto_nombre: '',
    contacto_parentesco: '',
    contacto_celular: '',
    foto_url: '',
    grupo: '',
  }
}

function mapearCatalogoAdmin(valorApi, opciones) {
  if (!valorApi || !opciones) return ''
  const v = String(valorApi).toUpperCase().trim()

  for (const op of opciones) {
    const desc = String(op.descripcion || '').toUpperCase().trim()
    if (v === desc || desc.includes(v) || v.includes(desc.replace('(A)', '').trim())) {
      return op.id?.toString() || ''
    }
  }

  const mapeos = {
    SOLTERO: 'SOLTERO',
    SOLTERA: 'SOLTERO',
    CASADO: 'CASADO',
    CASADA: 'CASADO',
    DIVORCIADO: 'DIVORCIADO',
    DIVORCIADA: 'DIVORCIADO',
    VIUDO: 'VIUDO',
    VIUDA: 'VIUDO',
    CONVIVIENTE: 'CONVIVIENTE',
    FEMENINO: 'FEMENINO',
    MASCULINO: 'MASCULINO',
  }

  const normalizado = mapeos[v] || v
  for (const op of opciones) {
    const desc = String(op.descripcion || '').toUpperCase()
    if (desc.includes(normalizado)) {
      return op.id?.toString() || ''
    }
  }

  return ''
}

function FotoMiniatura({ src, alt = '', nombre = '?', width = 32, height = 32, rounded = '50%' }) {
  const [error, setError] = useState(false)
  const inicial = (nombre || '?').trim()[0] || '?'

  if (!src || error) {
    return (
      <div
        className="bg-secondary d-flex align-items-center justify-content-center text-white"
        style={{ width, height, borderRadius: rounded, fontSize: Math.max(12, Math.round(width * 0.35)) }}
      >
        {inicial}
      </div>
    )
  }

  return (
    <img
      src={src}
      alt={alt}
      onError={() => setError(true)}
      style={{ width, height, borderRadius: rounded, objectFit: 'cover' }}
    />
  )
}

export default function AdminDashboard() {
  const navigate = useNavigate()
  const [usuarioActual, setUsuarioActual] = useState(getStoredAdminUser())
  const [activeTab, setActiveTab] = useState('dashboard')
  const [authChecking, setAuthChecking] = useState(true)

  const tabsVisibles = TAB_DEFS.filter(tab => hasAdminPermission(usuarioActual, tab.permission))
  const tabActivaVisible = tabsVisibles.some(tab => tab.key === activeTab)

  useEffect(() => {
    verificarAuth()
      .then((res) => {
        const user = res.data?.usuario || null
        if (user) {
          localStorage.setItem('usuario', JSON.stringify(user))
          setUsuarioActual(user)
        }
      })
      .catch(() => {
        localStorage.removeItem('token')
        localStorage.removeItem('usuario')
        navigate('/admin/login', { replace: true })
      })
      .finally(() => setAuthChecking(false))
  }, [navigate])

  useEffect(() => {
    if (!tabsVisibles.some(tab => tab.key === activeTab) && tabsVisibles.length > 0) {
      setActiveTab(tabsVisibles[0].key)
    }
  }, [activeTab, tabsVisibles])

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('usuario')
    navigate('/admin/login')
  }

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#f5f6fa' }}>
      {/* Header */}
      <div style={{ backgroundColor: NAVY, color: '#fff', padding: '12px 24px' }}>
        <div className="d-flex justify-content-between align-items-center">
          <div className="d-flex align-items-center gap-3">
            <h5 className="mb-0 fw-bold" style={{ color: GOLD }}>INAFETSE 360</h5>
            <span className="text-white-50 d-none d-md-inline">| Panel Administrativo</span>
          </div>
          <button className="btn btn-sm btn-outline-light" onClick={handleLogout}>
            <FiLogOut className="me-1" /> Salir
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ backgroundColor: '#fff', borderBottom: '2px solid #e0e0e0', padding: '0 24px' }}>
        <div className="d-flex gap-0">
          {tabsVisibles.map(t => (
            <button key={t.key}
              className="btn rounded-0 px-4 py-3 d-flex align-items-center gap-2"
              style={{
                borderBottom: activeTab === t.key ? `3px solid ${GOLD}` : '3px solid transparent',
                color: activeTab === t.key ? NAVY : '#888',
                fontWeight: activeTab === t.key ? 'bold' : 'normal',
                backgroundColor: 'transparent',
              }}
              onClick={() => setActiveTab(t.key)}>
              <t.icon size={16} /> {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="p-3 p-md-4">
        {authChecking ? (
          <div className="card border-0 shadow-sm">
            <div className="card-body py-5 text-center">
              <div className="spinner-border text-primary mb-3" />
              <div className="text-muted">Validando sesión...</div>
            </div>
          </div>
        ) : (
          <>
        {tabsVisibles.length === 0 && (
          <div className="alert alert-warning mb-0">
            Este usuario no tiene módulos habilitados todavía.
          </div>
        )}
        {tabActivaVisible && activeTab === 'dashboard' && <DashboardTab usuarioActual={usuarioActual} />}
        {tabActivaVisible && activeTab === 'catalogos' && <CatalogosTab usuarioActual={usuarioActual} />}
        {tabActivaVisible && activeTab === 'documentos' && <DocumentosTab usuarioActual={usuarioActual} />}
        {tabActivaVisible && activeTab === 'accesos' && <AccesosTab usuarioActual={usuarioActual} />}
        {tabActivaVisible && activeTab === 'usuarios' && (
          <UsuariosTab
            usuarioActual={usuarioActual}
            onUsuarioActualizado={(usuario) => {
              localStorage.setItem('usuario', JSON.stringify(usuario))
              setUsuarioActual(usuario)
            }}
          />
        )}
        {!tabActivaVisible && tabsVisibles.length > 0 && (
          <div className="card border-0 shadow-sm">
            <div className="card-body py-4 text-center text-muted">
              Cargando módulo...
            </div>
          </div>
        )}
          </>
        )}
      </div>
    </div>
  )
}


/* ═══════════════════════════════════════════════════
   TAB 1: DASHBOARD
   ═══════════════════════════════════════════════════ */
function DashboardTab({ usuarioActual }) {
  const [kpis, setKpis] = useState({ total: 0, hoy: 0, con_foto: 0, grupos_asignados: 0 })
  const [postulantes, setPostulantes] = useState([])
  const [catalogos, setCatalogos] = useState({})
  const [loading, setLoading] = useState(true)
  const [filtros, setFiltros] = useState({ fecha_desde: '', fecha_hasta: '', grupo: '', dni: '' })
  const [seleccionados, setSeleccionados] = useState([])
  const [grupoModal, setGrupoModal] = useState(false)
  const [grupoNumero, setGrupoNumero] = useState('')
  const [grupoIds, setGrupoIds] = useState([])
  const [guardandoGrupo, setGuardandoGrupo] = useState(false)
  const [detalleModal, setDetalleModal] = useState(null)
  const [registroModal, setRegistroModal] = useState(false)
  const [registroForm, setRegistroForm] = useState(buildDashboardPostulanteForm())
  const [buscandoDniAdmin, setBuscandoDniAdmin] = useState(false)
  const [guardandoRegistro, setGuardandoRegistro] = useState(false)
  const [grupoAccionId, setGrupoAccionId] = useState(null)
  const [eliminandoId, setEliminandoId] = useState(null)
  const [exportandoExcel, setExportandoExcel] = useState(false)
  const [descargandoCuentas, setDescargandoCuentas] = useState(false)

  const puedeAsignarGrupo = hasAdminPermission(usuarioActual, 'postulantes_asignar_grupo')
  const puedeGestionarPostulantes = hasAdminPermission(usuarioActual, 'postulantes_gestionar')
  const puedeExportarExcel = hasAdminPermission(usuarioActual, 'dashboard_exportar_excel')
  const puedeDescargarCuentas = hasAdminPermission(usuarioActual, 'dashboard_descargar_cuentas')

  const cargarDatos = useCallback(async (filtrosActuales = filtros) => {
    setLoading(true)
    try {
      const [kRes, pRes] = await Promise.all([obtenerKPIs(), listarPostulantes(filtrosActuales)])
      setKpis(kRes.data || { total: 0, hoy: 0, con_foto: 0, grupos_asignados: 0 })
      setPostulantes(pRes.data || [])
    } catch { toast.error('Error al cargar datos') }
    finally { setLoading(false) }
  }, [filtros])

  useEffect(() => { cargarDatos() }, [])

  useEffect(() => {
    if (!puedeGestionarPostulantes) return
    obtenerCatalogos()
      .then((res) => setCatalogos(res.data || {}))
      .catch(() => toast.error('No se pudieron cargar los catálogos del formulario admin'))
  }, [puedeGestionarPostulantes])

  const handleFiltrar = () => cargarDatos()
  const handleLimpiar = () => {
    const filtrosVacios = { fecha_desde: '', fecha_hasta: '', grupo: '', dni: '' }
    setFiltros(filtrosVacios)
    setSeleccionados([])
    cargarDatos(filtrosVacios)
  }

  const toggleSeleccion = (id) => setSeleccionados(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id])
  const toggleTodos = () => setSeleccionados(prev => prev.length === postulantes.length ? [] : postulantes.map(p => p.id))

  const obtenerBancoIdEspecial = useCallback((matcher) => {
    const match = (catalogos.bancos || []).find((item) => item.descripcion?.toUpperCase().includes(matcher))
    return match?.id?.toString() || ''
  }, [catalogos])

  const abrirGrupoModal = (ids, grupoActual = '') => {
    setGrupoIds(ids)
    setGrupoNumero(grupoActual ? String(grupoActual) : '')
    setGrupoModal(true)
  }

  const cerrarGrupoModal = () => {
    setGrupoModal(false)
    setGrupoNumero('')
    setGrupoIds([])
  }

  const handleAsignarGrupo = async () => {
    if (!grupoNumero || grupoIds.length === 0) return
    setGuardandoGrupo(true)
    try {
      const grupo = parseInt(grupoNumero, 10)
      await asignarGrupo(grupoIds, grupo)
      toast.success(`Grupo ${grupo} asignado a ${grupoIds.length} registro(s)`)
      if (detalleModal && grupoIds.includes(detalleModal.id)) {
        setDetalleModal((prev) => prev ? { ...prev, grupo } : prev)
      }
      cerrarGrupoModal()
      setSeleccionados([])
      await cargarDatos()
    } catch (err) {
      toast.error(err.response?.data?.error || 'Error al asignar grupo')
    } finally {
      setGuardandoGrupo(false)
    }
  }

  const handleQuitarGrupo = async (postulante) => {
    setGrupoAccionId(postulante.id)
    try {
      await asignarGrupo([postulante.id], null)
      toast.success(`Grupo retirado para ${postulante.dni}`)
      if (detalleModal?.id === postulante.id) {
        setDetalleModal((prev) => prev ? { ...prev, grupo: null } : prev)
      }
      await cargarDatos()
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo quitar el grupo')
    } finally {
      setGrupoAccionId(null)
    }
  }

  const handleEliminarPostulante = async (postulante) => {
    if (!window.confirm(`¿Eliminar el registro de ${postulante.dni}? Esta acción no se puede deshacer.`)) return
    setEliminandoId(postulante.id)
    try {
      await eliminarPostulanteAdmin(postulante.id)
      toast.success(`Registro ${postulante.dni} eliminado`)
      setSeleccionados((prev) => prev.filter((id) => id !== postulante.id))
      if (detalleModal?.id === postulante.id) {
        setDetalleModal(null)
      }
      await cargarDatos()
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo eliminar el registro')
    } finally {
      setEliminandoId(null)
    }
  }

  const handleRegistroChange = (field, value) => {
    setRegistroForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleRegistroModoBanco = (modo) => {
    const bancoId = modo === 'APERTURA_BCP'
      ? obtenerBancoIdEspecial('BCP')
      : modo === 'APERTURA_INTERBANK'
        ? obtenerBancoIdEspecial('INTERBANK')
        : ''

    setRegistroForm((prev) => ({
      ...prev,
      banco_modo: modo,
      banco_id: modo === 'CUENTA_PROPIA' ? prev.banco_id : bancoId,
      foto_banco_url: modo === 'CUENTA_PROPIA' ? prev.foto_banco_url : '',
    }))
  }

  const handleAbrirRegistroModal = () => {
    setRegistroForm(buildDashboardPostulanteForm())
    setRegistroModal(true)
  }

  const handleCerrarRegistroModal = () => {
    setRegistroModal(false)
    setRegistroForm(buildDashboardPostulanteForm())
  }

  const handleBuscarDniRegistro = async () => {
    const dni = String(registroForm.dni || '').replace(/\D/g, '')
    const longitudEsperada = registroForm.nacionalidad === 'PERUANA' ? 8 : 9

    if (dni.length !== longitudEsperada) {
      toast.warning(`El documento debe tener ${longitudEsperada} dígitos`)
      return
    }

    setBuscandoDniAdmin(true)
    try {
      const res = await buscarDniAdmin({
        dni,
        nacionalidad: registroForm.nacionalidad,
      })

      const { estado, data, reniec, mensaje } = res.data || {}

      if (estado === 'existente') {
        toast.warning(mensaje || 'Ya existe un postulante con ese documento')
        const filtrosSiguiente = { ...filtros, dni }
        setFiltros(filtrosSiguiente)
        handleCerrarRegistroModal()
        await cargarDatos(filtrosSiguiente)
        return
      }

      if (estado === 'reniec' && reniec) {
        const distritoMatch = (catalogos.distritos || []).find(
          (item) => String(item.descripcion || '').toUpperCase().trim() === String(reniec.distrito || '').toUpperCase().trim()
        )

        setRegistroForm((prev) => ({
          ...prev,
          dni,
          nacionalidad: 'PERUANA',
          apellido_paterno: String(reniec.apellido_paterno || '').toUpperCase(),
          apellido_materno: String(reniec.apellido_materno || '').toUpperCase(),
          nombres: String(reniec.nombres || '').toUpperCase(),
          fecha_nacimiento: reniec.fecha_nacimiento || '',
          direccion: String(reniec.direccion || '').toUpperCase().slice(0, 50),
          direccion_referencia: String(reniec.direccion || '').toUpperCase(),
          departamento: String(reniec.departamento || '').toUpperCase(),
          provincia: String(reniec.provincia || '').toUpperCase(),
          distrito_id: distritoMatch?.id?.toString() || prev.distrito_id,
          sexo_id: mapearCatalogoAdmin(reniec.sexo, catalogos.sexo) || prev.sexo_id,
          estado_civil_id: mapearCatalogoAdmin(reniec.estado_civil, catalogos.estado_civil) || prev.estado_civil_id,
        }))
        toast.success(mensaje || 'Datos encontrados')
        return
      }

      toast.info(mensaje || 'Datos no encontrados. Complete manualmente.')
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo buscar el documento')
    } finally {
      setBuscandoDniAdmin(false)
    }
  }

  const handleRegistrarPostulante = async () => {
    const payload = {
      ...registroForm,
      dni: String(registroForm.dni || '').replace(/\D/g, ''),
      celular: String(registroForm.celular || '').replace(/\D/g, '').slice(0, 9),
      celular_secundario: String(registroForm.celular_secundario || '').replace(/\D/g, '').slice(0, 9),
      contacto_celular: String(registroForm.contacto_celular || '').replace(/\D/g, '').slice(0, 9),
      correo: String(registroForm.correo || '').trim().toLowerCase(),
      foto_url: String(registroForm.foto_url || '').trim(),
      foto_banco_url: String(registroForm.foto_banco_url || '').trim(),
      grupo: registroForm.grupo ? parseInt(registroForm.grupo, 10) : null,
    }

    setGuardandoRegistro(true)
    try {
      await crearPostulanteAdmin(payload)
      toast.success(`Postulante ${payload.dni} registrado`)
      handleCerrarRegistroModal()
      await cargarDatos()
    } catch (err) {
      const detalles = err.response?.data?.detalles
      toast.error(Array.isArray(detalles) && detalles.length > 0
        ? detalles[0]
        : (err.response?.data?.error || 'No se pudo registrar el postulante'))
    } finally {
      setGuardandoRegistro(false)
    }
  }

  const renderRegistroInput = (name, label, { type = 'text', col = 'col-md-4', placeholder = '', maxLength, required = false } = {}) => (
    <div className={col}>
      <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
        {label}{required ? ' *' : ''}
      </label>
      <input
        type={type}
        className="form-control form-control-sm"
        value={registroForm[name] || ''}
        maxLength={maxLength}
        placeholder={placeholder}
        onChange={(e) => handleRegistroChange(name, e.target.value)}
      />
    </div>
  )

  const renderRegistroSelect = (name, label, opciones, { col = 'col-md-4', required = false, disabled = false } = {}) => (
    <div className={col}>
      <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
        {label}{required ? ' *' : ''}
      </label>
      <select
        className="form-select form-select-sm"
        value={registroForm[name] || ''}
        disabled={disabled}
        onChange={(e) => handleRegistroChange(name, e.target.value)}
      >
        <option value="">-- Seleccione --</option>
        {(opciones || []).map((item) => (
          <option key={item.id} value={item.id}>{item.descripcion}</option>
        ))}
      </select>
    </div>
  )

  const handleDescargar = async (id, dni) => {
    try {
      const res = await descargarConstancia(id)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a'); a.href = url; a.download = `ficha_${dni}.pdf`
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)
    } catch { toast.error('Error al descargar') }
  }

  const handleExportarExcel = async () => {
    setExportandoExcel(true)
    try {
      const res = await exportarPostulantesExcel(filtros)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `POSTULANTES_${new Date().toISOString().slice(0, 10)}.xlsx`
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)
      toast.success('Excel descargado')
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo exportar el Excel')
    } finally {
      setExportandoExcel(false)
    }
  }

  const handleDescargarCuentas = async () => {
    setDescargandoCuentas(true)
    try {
      const res = await descargarCuentasBancarias(filtros)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `CUENTAS_BANCARIAS_${new Date().toISOString().slice(0, 10)}.zip`
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)
      toast.success('Cuentas bancarias descargadas')
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudieron descargar las cuentas bancarias')
    } finally {
      setDescargandoCuentas(false)
    }
  }

  const kpiCards = [
    { label: 'Total Registros', value: kpis.total, color: NAVY, icon: FiUsers },
    { label: 'Registros Hoy', value: kpis.hoy, color: '#2E7D32', icon: FiCalendar },
    { label: 'Con Foto', value: kpis.con_foto, color: '#E65100', icon: FiCamera },
    { label: 'Con Grupo', value: kpis.grupos_asignados, color: '#6A1B9A', icon: FiLayers },
  ]

  return (<>
    {/* KPIs */}
    <div className="row g-3 mb-4">
      {kpiCards.map((k, i) => (
        <div key={i} className="col-6 col-md-3">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-body d-flex align-items-center gap-3 py-3">
              <div className="rounded-circle d-flex align-items-center justify-content-center"
                style={{ width: 44, height: 44, backgroundColor: k.color, flexShrink: 0 }}>
                <k.icon color="#fff" size={20} />
              </div>
              <div>
                <div className="fw-bold fs-4" style={{ color: k.color }}>{k.value}</div>
                <small className="text-muted">{k.label}</small>
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>

    {/* Filtros */}
    <div className="card border-0 shadow-sm mb-3">
      <div className="card-body py-3">
        <div className="row g-2 align-items-end">
          <div className="col-6 col-md-2">
            <label className="form-label mb-1"><small>Desde</small></label>
            <input type="date" className="form-control form-control-sm" value={filtros.fecha_desde}
              onChange={e => setFiltros(p => ({ ...p, fecha_desde: e.target.value }))} />
          </div>
          <div className="col-6 col-md-2">
            <label className="form-label mb-1"><small>Hasta</small></label>
            <input type="date" className="form-control form-control-sm" value={filtros.fecha_hasta}
              onChange={e => setFiltros(p => ({ ...p, fecha_hasta: e.target.value }))} />
          </div>
          <div className="col-4 col-md-1">
            <label className="form-label mb-1"><small>Grupo</small></label>
            <input type="number" className="form-control form-control-sm" value={filtros.grupo}
              onChange={e => setFiltros(p => ({ ...p, grupo: e.target.value }))} placeholder="#" />
          </div>
          <div className="col-8 col-md-2">
            <label className="form-label mb-1"><small>DNI</small></label>
            <input type="text" className="form-control form-control-sm" value={filtros.dni}
              onChange={e => setFiltros(p => ({ ...p, dni: e.target.value }))} placeholder="Buscar..." />
          </div>
          <div className="col-auto">
            <button className="btn btn-sm text-white me-1" style={{ backgroundColor: NAVY }} onClick={handleFiltrar}>
              <FiFilter size={14} /> Filtrar
            </button>
            <button className="btn btn-sm btn-outline-secondary" onClick={handleLimpiar}>Limpiar</button>
          </div>
          {(seleccionados.length > 0 && puedeAsignarGrupo) || puedeGestionarPostulantes ? (
            <div className="col-auto ms-auto d-flex flex-wrap gap-2">
              {seleccionados.length > 0 && puedeAsignarGrupo && (
                <button className="btn btn-sm text-white" style={{ backgroundColor: '#6A1B9A' }}
                  onClick={() => abrirGrupoModal(seleccionados)}>
                  <FiLayers size={14} /> Asignar Grupo ({seleccionados.length})
                </button>
              )}
              {puedeGestionarPostulantes && (
                <button className="btn btn-sm text-white" style={{ backgroundColor: '#2E7D32' }}
                  onClick={handleAbrirRegistroModal}>
                  <FiPlus size={14} /> Nuevo postulante
                </button>
              )}
            </div>
          ) : null}
        </div>
        {(puedeExportarExcel || puedeDescargarCuentas) && (
          <div className="d-flex flex-wrap gap-2 mt-3">
            {puedeExportarExcel && (
              <button className="btn btn-sm btn-outline-success" onClick={handleExportarExcel} disabled={exportandoExcel}>
                {exportandoExcel ? <span className="spinner-border spinner-border-sm me-1" /> : <FiDownload className="me-1" />}
                Exportar Excel filtrado
              </button>
            )}
            {puedeDescargarCuentas && (
              <button className="btn btn-sm btn-outline-primary" onClick={handleDescargarCuentas} disabled={descargandoCuentas}>
                {descargandoCuentas ? <span className="spinner-border spinner-border-sm me-1" /> : <FiDownload className="me-1" />}
                Descargar cuentas bancarias
              </button>
            )}
          </div>
        )}
      </div>
    </div>

    {/* Tabla */}
    <div className="card border-0 shadow-sm">
      <div className="table-responsive">
        <table className="table table-hover mb-0 align-middle" style={{ fontSize: 13 }}>
          <thead style={{ backgroundColor: NAVY, color: '#fff' }}>
            <tr>
              <th style={{ width: 36 }}>
                <input type="checkbox" checked={seleccionados.length === postulantes.length && postulantes.length > 0}
                  onChange={toggleTodos} />
              </th>
              <th style={{ width: 40 }}>Foto</th>
              <th>DNI</th>
              <th>Apellidos y Nombres</th>
              <th className="d-none d-md-table-cell">Celular</th>
              <th className="d-none d-md-table-cell">Correo</th>
              <th>Grupo</th>
              <th className="d-none d-md-table-cell">Fecha</th>
              <th style={{ width: 130 }}>Acc.</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={9} className="text-center py-4">
                <div className="spinner-border spinner-border-sm text-primary" /> Cargando...
              </td></tr>
            ) : postulantes.length === 0 ? (
              <tr><td colSpan={9} className="text-center py-4 text-muted">Sin registros</td></tr>
            ) : postulantes.map(p => (
              <tr key={p.id}>
                <td><input type="checkbox" checked={seleccionados.includes(p.id)} onChange={() => toggleSeleccion(p.id)} /></td>
                <td>
                  <FotoMiniatura src={p.foto_url} alt="" nombre={p.nombres || p.apellidos_nombres || '?'} width={32} height={32} rounded="50%" />
                </td>
                <td className="fw-semibold">{p.dni}</td>
                <td>{p.apellidos_nombres || `${p.apellido_paterno} ${p.apellido_materno}, ${p.nombres}`}</td>
                <td className="d-none d-md-table-cell">{p.celular || '—'}</td>
                <td className="d-none d-md-table-cell"><small>{p.correo || '—'}</small></td>
                <td>
                  <div className="d-flex align-items-center gap-2 flex-wrap">
                    {p.grupo ? (
                      <span className="badge" style={{ backgroundColor: '#6A1B9A' }}>{p.grupo}</span>
                    ) : (
                      <small className="text-muted">Sin grupo</small>
                    )}
                    {puedeAsignarGrupo && (
                      <>
                        <button
                          className="btn btn-sm btn-outline-secondary py-0 px-2"
                          onClick={() => abrirGrupoModal([p.id], p.grupo || '')}
                          title={p.grupo ? 'Cambiar grupo' : 'Agregar grupo'}
                        >
                          {p.grupo ? 'Editar' : 'Agregar'}
                        </button>
                        {p.grupo ? (
                          <button
                            className="btn btn-sm btn-outline-danger py-0 px-2"
                            onClick={() => handleQuitarGrupo(p)}
                            disabled={grupoAccionId === p.id}
                            title="Quitar grupo"
                          >
                            {grupoAccionId === p.id ? <span className="spinner-border spinner-border-sm" /> : 'Eliminar'}
                          </button>
                        ) : null}
                      </>
                    )}
                  </div>
                </td>
                <td className="d-none d-md-table-cell">
                  <small>{p.fecha_registro ? new Date(p.fecha_registro).toLocaleDateString('es-PE') : '—'}</small>
                </td>
                <td>
                  <button className="btn btn-sm btn-outline-primary me-1 p-1" onClick={() => setDetalleModal(p)} title="Ver">
                    <FiEye size={14} />
                  </button>
                  <button className="btn btn-sm btn-outline-success p-1" onClick={() => handleDescargar(p.id, p.dni)} title="Ficha">
                    <FiDownload size={14} />
                  </button>
                  {puedeGestionarPostulantes && (
                    <button
                      className="btn btn-sm btn-outline-danger ms-1 p-1"
                      onClick={() => handleEliminarPostulante(p)}
                      disabled={eliminandoId === p.id}
                      title="Eliminar"
                    >
                      {eliminandoId === p.id ? <span className="spinner-border spinner-border-sm" /> : <FiTrash2 size={14} />}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>

    {/* Modal Grupo */}
    {grupoModal && puedeAsignarGrupo && (
      <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,.5)' }}>
        <div className="modal-dialog modal-sm modal-dialog-centered">
          <div className="modal-content">
            <div className="modal-header py-2" style={{ backgroundColor: NAVY }}>
              <h6 className="mb-0 text-white">Asignar Grupo</h6>
              <button className="btn-close btn-close-white" onClick={cerrarGrupoModal} />
            </div>
            <div className="modal-body">
              <p className="small text-muted">{grupoIds.length} registro(s) seleccionado(s)</p>
              <input type="number" className="form-control" placeholder="Número de grupo" autoFocus
                value={grupoNumero} onChange={e => setGrupoNumero(e.target.value)} />
            </div>
            <div className="modal-footer py-2">
              <button className="btn btn-sm btn-outline-secondary" onClick={cerrarGrupoModal}>Cancelar</button>
              <button className="btn btn-sm text-white" style={{ backgroundColor: '#6A1B9A' }}
                onClick={handleAsignarGrupo} disabled={!grupoNumero || guardandoGrupo}>
                {guardandoGrupo ? <span className="spinner-border spinner-border-sm me-1" /> : null}
                Asignar
              </button>
            </div>
          </div>
        </div>
      </div>
    )}

    {registroModal && puedeGestionarPostulantes && (
      <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,.5)' }} onClick={handleCerrarRegistroModal}>
        <div className="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable" onClick={e => e.stopPropagation()}>
          <div className="modal-content">
            <div className="modal-header py-2" style={{ backgroundColor: NAVY }}>
              <h6 className="mb-0 text-white">Registrar postulante desde dashboard</h6>
              <button className="btn-close btn-close-white" onClick={handleCerrarRegistroModal} />
            </div>
            <div className="modal-body">
              <div className="alert alert-light border py-2 mb-3" style={{ fontSize: 12 }}>
                Complete los campos obligatorios. Si el trabajador ya tiene cuenta propia, puede pegar la URL del soporte en el campo correspondiente.
              </div>

              <div className="row g-3 mb-3">
                <div className="col-md-4">
                  <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>DNI / Documento *</label>
                  <div className="input-group input-group-sm">
                    <input
                      className="form-control"
                      value={registroForm.dni}
                      maxLength={registroForm.nacionalidad === 'PERUANA' ? 8 : 9}
                      onChange={(e) => handleRegistroChange('dni', e.target.value.replace(/\D/g, '').slice(0, registroForm.nacionalidad === 'PERUANA' ? 8 : 9))}
                      placeholder={registroForm.nacionalidad === 'PERUANA' ? '8 dígitos' : '9 dígitos'}
                    />
                    <button
                      className="btn btn-outline-primary"
                      type="button"
                      onClick={handleBuscarDniRegistro}
                      disabled={buscandoDniAdmin || !registroForm.dni}
                      title="Buscar y autocompletar"
                    >
                      {buscandoDniAdmin ? <span className="spinner-border spinner-border-sm" /> : <FiSearch size={14} />}
                    </button>
                  </div>
                  <small className="text-muted">Busca si ya existe o autocompleta desde RENIEC.</small>
                </div>
                <div className="col-md-2">
                  <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Nacionalidad *</label>
                  <select
                    className="form-select form-select-sm"
                    value={registroForm.nacionalidad}
                    onChange={(e) => handleRegistroChange('nacionalidad', e.target.value)}
                  >
                    <option value="PERUANA">PERUANA</option>
                    <option value="EXTRANJERA">EXTRANJERA</option>
                  </select>
                </div>
                {renderRegistroInput('fecha_nacimiento', 'Fecha Nacimiento', { type: 'date', col: 'col-md-3', required: true })}
                {renderRegistroInput('grupo', 'Grupo', { type: 'number', col: 'col-md-3', placeholder: 'Opcional' })}
              </div>

              <div className="border rounded p-3 mb-3">
                <div className="fw-semibold mb-2" style={{ color: NAVY }}>Identificación</div>
                <div className="row g-3">
                  {renderRegistroInput('apellido_paterno', 'Apellido paterno', { required: true })}
                  {renderRegistroInput('apellido_materno', 'Apellido materno', { required: true })}
                  {renderRegistroInput('nombres', 'Nombres', { required: true })}
                  {renderRegistroSelect('sexo_id', 'Sexo', catalogos.sexo, { required: true })}
                  {renderRegistroSelect('estado_civil_id', 'Estado civil', catalogos.estado_civil, { required: true })}
                </div>
              </div>

              <div className="border rounded p-3 mb-3">
                <div className="fw-semibold mb-2" style={{ color: NAVY }}>Ubicación y contacto</div>
                <div className="row g-3">
                  {renderRegistroInput('direccion', 'Dirección', { col: 'col-md-6', required: true, maxLength: 50 })}
                  {renderRegistroInput('direccion_referencia', 'Referencia', { col: 'col-md-6' })}
                  {renderRegistroInput('departamento', 'Departamento', { required: true })}
                  {renderRegistroInput('provincia', 'Provincia', { required: true })}
                  {renderRegistroSelect('distrito_id', 'Distrito', catalogos.distritos, { required: true })}
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Celular *</label>
                    <input
                      className="form-control form-control-sm"
                      value={registroForm.celular}
                      maxLength={9}
                      onChange={(e) => handleRegistroChange('celular', e.target.value.replace(/\D/g, '').slice(0, 9))}
                      placeholder="987654321"
                    />
                  </div>
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Celular secundario</label>
                    <input
                      className="form-control form-control-sm"
                      value={registroForm.celular_secundario}
                      maxLength={9}
                      onChange={(e) => handleRegistroChange('celular_secundario', e.target.value.replace(/\D/g, '').slice(0, 9))}
                      placeholder="Opcional"
                    />
                  </div>
                  {renderRegistroInput('correo', 'Correo', { type: 'email', col: 'col-md-4', required: true, placeholder: 'correo@dominio.com' })}
                </div>
              </div>

              <div className="border rounded p-3 mb-3">
                <div className="fw-semibold mb-2" style={{ color: NAVY }}>Perfil del postulante</div>
                <div className="row g-3">
                  {renderRegistroSelect('talla_camisa_id', 'Talla camisa', catalogos.tallas_camisa, { required: true })}
                  {renderRegistroSelect('talla_pantalon_id', 'Talla pantalón', catalogos.tallas_pantalon, { required: true })}
                  {renderRegistroSelect('talla_calzado_id', 'Talla calzado', catalogos.tallas_calzado, { required: true })}
                  {renderRegistroSelect('grado_instruccion_id', 'Grado instrucción', catalogos.grados_instruccion, { required: true })}
                </div>
              </div>

              <div className="border rounded p-3 mb-3">
                <div className="fw-semibold mb-2" style={{ color: NAVY }}>Pensión y banco</div>
                <div className="row g-3">
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Situación pensionaria *</label>
                    <select
                      className="form-select form-select-sm"
                      value={registroForm.pension_situacion}
                      onChange={(e) => handleRegistroChange('pension_situacion', e.target.value)}
                    >
                      <option value="">-- Seleccione --</option>
                      <option value="AFILIADO">Ya afiliado</option>
                      <option value="PRIMER_TRABAJO">Primer trabajo</option>
                    </select>
                  </div>
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Tipo de pensión</label>
                    <select
                      className="form-select form-select-sm"
                      value={registroForm.pension_tipo}
                      disabled={registroForm.pension_situacion !== 'PRIMER_TRABAJO'}
                      onChange={(e) => handleRegistroChange('pension_tipo', e.target.value)}
                    >
                      <option value="">-- Seleccione --</option>
                      <option value="ONP">ONP</option>
                      <option value="AFP">AFP</option>
                    </select>
                  </div>
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Modo de cuenta *</label>
                    <select
                      className="form-select form-select-sm"
                      value={registroForm.banco_modo}
                      onChange={(e) => handleRegistroModoBanco(e.target.value)}
                    >
                      <option value="">-- Seleccione --</option>
                      <option value="APERTURA_BCP">Apertura BCP</option>
                      <option value="APERTURA_INTERBANK">Apertura Interbank</option>
                      <option value="CUENTA_PROPIA">Cuenta propia</option>
                    </select>
                  </div>
                  {renderRegistroSelect('banco_id', 'Banco', catalogos.bancos, {
                    required: true,
                    disabled: registroForm.banco_modo && registroForm.banco_modo !== 'CUENTA_PROPIA',
                  })}
                  {registroForm.banco_modo === 'CUENTA_PROPIA' && (
                    renderRegistroInput('foto_banco_url', 'URL imagen/PDF cuenta', {
                      col: 'col-md-8',
                      required: true,
                      placeholder: 'https://... o ruta pública del archivo',
                    })
                  )}
                </div>
              </div>

              <div className="border rounded p-3 mb-3">
                <div className="fw-semibold mb-2" style={{ color: NAVY }}>Experiencia y contacto de emergencia</div>
                <div className="row g-3">
                  {renderRegistroInput('puesto', 'Puesto', { required: true })}
                  {renderRegistroInput('empresa', 'Empresa', { required: true })}
                  {renderRegistroInput('tiempo_trabajo', 'Tiempo trabajado', { required: true })}
                  {renderRegistroInput('contacto_nombre', 'Nombre contacto', { required: true })}
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Parentesco *</label>
                    <select
                      className="form-select form-select-sm"
                      value={registroForm.contacto_parentesco}
                      onChange={(e) => handleRegistroChange('contacto_parentesco', e.target.value)}
                    >
                      <option value="">-- Seleccione --</option>
                      {CONTACTO_PARENTESCO_OPCIONES.map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-md-4">
                    <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Celular contacto *</label>
                    <input
                      className="form-control form-control-sm"
                      value={registroForm.contacto_celular}
                      maxLength={9}
                      onChange={(e) => handleRegistroChange('contacto_celular', e.target.value.replace(/\D/g, '').slice(0, 9))}
                      placeholder="987654321"
                    />
                  </div>
                  {renderRegistroInput('foto_url', 'URL foto postulante', {
                    col: 'col-md-8',
                    placeholder: 'Opcional',
                  })}
                </div>
              </div>
            </div>
            <div className="modal-footer py-2">
              <button className="btn btn-sm btn-outline-secondary" onClick={handleCerrarRegistroModal} disabled={guardandoRegistro}>
                Cancelar
              </button>
              <button className="btn btn-sm text-white" style={{ backgroundColor: '#2E7D32' }}
                onClick={handleRegistrarPostulante} disabled={guardandoRegistro}>
                {guardandoRegistro ? <span className="spinner-border spinner-border-sm me-1" /> : <FiCheck className="me-1" />}
                Registrar postulante
              </button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Modal Detalle */}
    {detalleModal && (
      <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,.5)' }} onClick={() => setDetalleModal(null)}>
        <div className="modal-dialog modal-lg modal-dialog-centered modal-dialog-scrollable" onClick={e => e.stopPropagation()}>
          <div className="modal-content">
            <div className="modal-header py-2" style={{ backgroundColor: NAVY }}>
              <h6 className="mb-0 text-white">Detalle — {detalleModal.dni}</h6>
              <button className="btn-close btn-close-white" onClick={() => setDetalleModal(null)} />
            </div>
            <div className="modal-body">
              <div className="row">
                <div className="col-md-4 text-center mb-3">
                  <FotoMiniatura
                    src={detalleModal.foto_url}
                    alt="Foto"
                    nombre={detalleModal.nombres || detalleModal.apellidos_nombres || '?'}
                    width={140}
                    height={180}
                    rounded="0.375rem"
                  />
                </div>
                <div className="col-md-8">
                  <table className="table table-sm table-bordered" style={{ fontSize: 12 }}>
                    <tbody>
                      {[
                        ['DNI', detalleModal.dni],
                        ['Nombres', detalleModal.apellidos_nombres],
                        ['F. Nacimiento', detalleModal.fecha_nacimiento],
                        ['Edad', detalleModal.edad],
                        ['Sexo', detalleModal.sexo],
                        ['Estado Civil', detalleModal.estado_civil],
                        ['Dirección', detalleModal.direccion],
                        ['Departamento', detalleModal.departamento],
                        ['Provincia', detalleModal.provincia],
                        ['Distrito', detalleModal.distrito],
                        ['Celular', detalleModal.celular],
                        ['Correo', detalleModal.correo],
                        ['T. Camisa', detalleModal.talla_camisa],
                        ['T. Pantalón', detalleModal.talla_pantalon],
                        ['T. Calzado', detalleModal.talla_calzado],
                        ['Grado Instrucción', detalleModal.grado_instruccion],
                        ['Pensión', detalleModal.pension_situacion === 'AFILIADO' ? 'Ya afiliado'
                          : detalleModal.pension_situacion === 'PRIMER_TRABAJO'
                            ? `Primer trabajo - ${detalleModal.pension_tipo || ''}` : '—'],
                        ['Banco', detalleModal.banco],
                        ['Puesto', detalleModal.puesto],
                        ['Empresa', detalleModal.empresa],
                        ['Tiempo', detalleModal.tiempo_trabajo],
                        ['Contacto', detalleModal.contacto_nombre],
                        ['Parentesco', detalleModal.contacto_parentesco],
                        ['Cel. Contacto', detalleModal.contacto_celular],
                        ['Grupo', detalleModal.grupo],
                      ].map(([k, v], i) => (
                        <tr key={i}><td className="fw-semibold" style={{ width: 130, color: NAVY }}>{k}</td><td>{v || '—'}</td></tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              {detalleModal.foto_banco_url && (
                <div className="mt-2">
                  <small className="fw-semibold" style={{ color: NAVY }}>Imagen bancaria:</small>
                  <img src={detalleModal.foto_banco_url} alt="Banco" className="d-block rounded border mt-1" style={{ maxWidth: 280 }} />
                </div>
              )}
            </div>
            <div className="modal-footer py-2">
              {puedeGestionarPostulantes && (
                <button
                  className="btn btn-sm btn-outline-danger me-auto"
                  onClick={() => handleEliminarPostulante(detalleModal)}
                  disabled={eliminandoId === detalleModal.id}
                >
                  {eliminandoId === detalleModal.id ? <span className="spinner-border spinner-border-sm me-1" /> : <FiTrash2 size={14} className="me-1" />}
                  Eliminar registro
                </button>
              )}
              <button className="btn btn-sm text-white" style={{ backgroundColor: NAVY }}
                onClick={() => handleDescargar(detalleModal.id, detalleModal.dni)}>
                <FiDownload size={14} /> Descargar Ficha
              </button>
              <button className="btn btn-sm btn-outline-secondary" onClick={() => setDetalleModal(null)}>Cerrar</button>
            </div>
          </div>
        </div>
      </div>
    )}
  </>)
}


/* ═══════════════════════════════════════════════════
   TAB 2: CATÁLOGOS
   ═══════════════════════════════════════════════════ */
function CatalogosTab() {
  const [tipoActivo, setTipoActivo] = useState(CATALOGO_TIPOS[0].key)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)
  const [editando, setEditando] = useState(null) // {id, descripcion, orden}
  const [nuevo, setNuevo] = useState({ descripcion: '', orden: '' })
  const [agregando, setAgregando] = useState(false)

  const cargar = useCallback(async () => {
    setLoading(true)
    try {
      const res = await listarCatalogo(tipoActivo)
      setItems(res.data || [])
    } catch { toast.error('Error al cargar catálogo') }
    finally { setLoading(false) }
  }, [tipoActivo])

  useEffect(() => { cargar(); setAgregando(false); setEditando(null) }, [tipoActivo])

  const handleAgregar = async () => {
    if (!nuevo.descripcion.trim()) return toast.warning('Descripción requerida')
    try {
      await crearItemCatalogo(tipoActivo, { descripcion: nuevo.descripcion.trim().toUpperCase(), orden: parseInt(nuevo.orden) || 0 })
      toast.success('Agregado')
      setNuevo({ descripcion: '', orden: '' }); setAgregando(false); cargar()
    } catch (e) { toast.error(e.response?.data?.error || 'Error') }
  }

  const handleEditar = async () => {
    if (!editando || !editando.descripcion.trim()) return
    try {
      await editarItemCatalogo(tipoActivo, editando.id, { descripcion: editando.descripcion.trim().toUpperCase(), orden: parseInt(editando.orden) || 0 })
      toast.success('Actualizado'); setEditando(null); cargar()
    } catch (e) { toast.error(e.response?.data?.error || 'Error') }
  }

  const handleEliminar = async (id) => {
    if (!window.confirm('¿Eliminar este item?')) return
    try {
      await eliminarItemCatalogo(tipoActivo, id)
      toast.success('Eliminado'); cargar()
    } catch (e) { toast.error(e.response?.data?.error || 'No se puede eliminar (en uso)') }
  }

  const tipoLabel = CATALOGO_TIPOS.find(t => t.key === tipoActivo)?.label || ''

  return (
    <div className="row g-3">
      {/* Sidebar catálogos */}
      <div className="col-md-3">
        <div className="card border-0 shadow-sm">
          <div className="card-header py-2 fw-bold" style={{ backgroundColor: NAVY, color: '#fff', fontSize: 13 }}>
            Catálogos
          </div>
          <div className="list-group list-group-flush">
            {CATALOGO_TIPOS.map(t => (
              <button key={t.key}
                className={`list-group-item list-group-item-action py-2 ${tipoActivo === t.key ? 'active' : ''}`}
                style={tipoActivo === t.key ? { backgroundColor: GOLD, color: NAVY, borderColor: GOLD, fontWeight: 'bold' } : { fontSize: 13 }}
                onClick={() => setTipoActivo(t.key)}>
                {t.label}
                <span className="float-end badge bg-secondary rounded-pill" style={{ fontSize: 10 }}>
                  {tipoActivo === t.key ? items.length : ''}
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Contenido */}
      <div className="col-md-9">
        <div className="card border-0 shadow-sm">
          <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
            <span className="fw-bold" style={{ fontSize: 14 }}>{tipoLabel} ({items.length})</span>
            <div className="d-flex gap-1">
              <button className="btn btn-sm" style={{ backgroundColor: GOLD, color: NAVY }} onClick={() => setAgregando(!agregando)}>
                <FiPlus size={14} /> Agregar
              </button>
              <button className="btn btn-sm btn-outline-light" onClick={cargar}><FiRefreshCw size={14} /></button>
            </div>
          </div>

          {/* Agregar nuevo */}
          {agregando && (
            <div className="card-body border-bottom py-2" style={{ backgroundColor: '#f0f7ff' }}>
              <div className="row g-2 align-items-end">
                <div className="col">
                  <input className="form-control form-control-sm" placeholder="Descripción" value={nuevo.descripcion}
                    onChange={e => setNuevo(p => ({ ...p, descripcion: e.target.value }))}
                    onKeyDown={e => e.key === 'Enter' && handleAgregar()} autoFocus />
                </div>
                <div className="col-2">
                  <input type="number" className="form-control form-control-sm" placeholder="Orden" value={nuevo.orden}
                    onChange={e => setNuevo(p => ({ ...p, orden: e.target.value }))} />
                </div>
                <div className="col-auto">
                  <button className="btn btn-sm btn-success me-1" onClick={handleAgregar}><FiCheck size={14} /></button>
                  <button className="btn btn-sm btn-outline-secondary" onClick={() => setAgregando(false)}><FiX size={14} /></button>
                </div>
              </div>
            </div>
          )}

          {/* Lista */}
          <div className="table-responsive">
            <table className="table table-hover table-sm mb-0" style={{ fontSize: 13 }}>
              <thead className="table-light">
                <tr>
                  <th style={{ width: 50 }}>ID</th>
                  <th>Descripción</th>
                  <th style={{ width: 70 }}>Orden</th>
                  <th style={{ width: 90 }}>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={4} className="text-center py-3"><div className="spinner-border spinner-border-sm" /></td></tr>
                ) : items.length === 0 ? (
                  <tr><td colSpan={4} className="text-center py-3 text-muted">Sin items</td></tr>
                ) : items.map(item => (
                  <tr key={item.id}>
                    <td className="text-muted">{item.id}</td>
                    <td>
                      {editando?.id === item.id ? (
                        <input className="form-control form-control-sm" value={editando.descripcion}
                          onChange={e => setEditando(p => ({ ...p, descripcion: e.target.value }))}
                          onKeyDown={e => e.key === 'Enter' && handleEditar()} autoFocus />
                      ) : (
                        <span className="fw-semibold">{item.descripcion}</span>
                      )}
                    </td>
                    <td>
                      {editando?.id === item.id ? (
                        <input type="number" className="form-control form-control-sm" value={editando.orden}
                          onChange={e => setEditando(p => ({ ...p, orden: e.target.value }))} style={{ width: 60 }} />
                      ) : (
                        <span className="text-muted">{item.orden ?? '—'}</span>
                      )}
                    </td>
                    <td>
                      {editando?.id === item.id ? (
                        <>
                          <button className="btn btn-sm btn-success p-1 me-1" onClick={handleEditar}><FiCheck size={12} /></button>
                          <button className="btn btn-sm btn-outline-secondary p-1" onClick={() => setEditando(null)}><FiX size={12} /></button>
                        </>
                      ) : (
                        <>
                          <button className="btn btn-sm btn-outline-primary p-1 me-1"
                            onClick={() => setEditando({ id: item.id, descripcion: item.descripcion, orden: item.orden || 0 })}>
                            <FiEdit2 size={12} />
                          </button>
                          <button className="btn btn-sm btn-outline-danger p-1" onClick={() => handleEliminar(item.id)}>
                            <FiTrash2 size={12} />
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}



/* ═══════════════════════════════════════════════════
   TAB 3: DOCUMENTOS (DJ + Fotocheck + Contrato + Compromiso)
   ═══════════════════════════════════════════════════ */

const DOC_TIPOS = [
  { key: 'dj', label: 'DJ Autorización', desc: 'Correo + Banco + Pensión + Cartas', color: '#1565C0', icon: '📋', excel: false, permission: 'documentos_dj' },
  { key: 'fotocheck', label: 'Fotocheck Limtek', desc: 'Desde plantilla PPTX con foto', color: '#00838F', icon: '🪪', excel: false, permission: 'documentos_fotocheck' },
  { key: 'contrato', label: 'Contrato de Trabajo', desc: 'Desde plantilla DOCX', color: '#E65100', icon: '📄', excel: true, permission: 'documentos_contrato' },
  { key: 'compromiso', label: 'Compromiso Conformidad', desc: 'Desde plantilla DOCX', color: '#6A1B9A', icon: '📝', excel: true, permission: 'documentos_compromiso' },
]

function DocumentosTab({ usuarioActual }) {
  // Estado principal
  const [postulantes, setPostulantes] = useState([])
  const [loading, setLoading] = useState(true)
  const [filtroGrupo, setFiltroGrupo] = useState('')
  const [filtroDni, setFiltroDni] = useState('')
  const [seleccionados, setSeleccionados] = useState([])
  const [generando, setGenerando] = useState(false)

  // Tipos de documento seleccionados
  const [tiposSeleccionados, setTiposSeleccionados] = useState(['dj'])

  // Formato de salida
  const [formato, setFormato] = useState('zip')

  // Excel
  const [excelCargado, setExcelCargado] = useState(false)
  const [excelData, setExcelData] = useState({}) // { dni: { fecha_inicio, ... } }
  const [excelErrores, setExcelErrores] = useState([])
  const [subiendoExcel, setSubiendoExcel] = useState(false)

  // Fotocheck amarillo por texto pegado
  const [amarilloTexto, setAmarilloTexto] = useState('')
  const [amarilloRegistros, setAmarilloRegistros] = useState([])
  const [amarilloProcesando, setAmarilloProcesando] = useState(false)
  const [amarilloGenerando, setAmarilloGenerando] = useState(false)

  const tiposDisponibles = DOC_TIPOS.filter(t => hasAdminPermission(usuarioActual, t.permission))
  const puedeFotocheckAmarillo = hasAdminPermission(usuarioActual, 'documentos_fotocheck_amarillo')

  // Cargar postulantes
  const cargar = async () => {
    setLoading(true)
    try {
      const params = {}
      if (filtroGrupo) params.grupo = filtroGrupo
      if (filtroDni) params.dni = filtroDni
      const res = await listarPostulantes(params)
      setPostulantes(res.data || [])
    } catch { toast.error('Error al cargar') }
    finally { setLoading(false) }
  }

  useEffect(() => { cargar() }, [])

  const toggleSel = (id) => setSeleccionados(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id])
  const toggleTodos = () => setSeleccionados(p => p.length === postulantes.length ? [] : postulantes.map(x => x.id))

  const toggleTipo = (key) => {
    setTiposSeleccionados(prev =>
      prev.includes(key) ? prev.filter(t => t !== key) : [...prev, key]
    )
  }

  useEffect(() => {
    const visibles = new Set(tiposDisponibles.map(t => t.key))
    setTiposSeleccionados(prev => prev.filter(key => visibles.has(key)))
  }, [tiposDisponibles])

  // ── Upload Excel ──
  const handleExcelUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setSubiendoExcel(true)
    try {
      const res = await cargarExcelDocumentos(file)
      const { registros, errores, total } = res.data

      // Construir mapa DNI → datos excel
      const mapa = {}
      registros.forEach(r => {
        mapa[r.dni] = {
          fecha_inicio: r.excel_fecha_inicio,
          fecha_fin: r.excel_fecha_fin,
          fecha_texto: r.excel_fecha_texto,
          unidad: r.excel_unidad,
          direccion_unidad: r.excel_direccion_unidad,
          horario: r.excel_horario,
        }
      })
      setExcelData(mapa)
      setExcelCargado(true)
      setExcelErrores(errores || [])
      toast.success(`Excel cargado: ${total} registros cruzados`)
      if (errores?.length > 0) {
        toast.warning(`${errores.length} DNIs con error`)
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Error al cargar Excel')
    } finally {
      setSubiendoExcel(false)
      e.target.value = ''
    }
  }

  const handleDescargarPlantilla = async () => {
    try {
      const res = await descargarPlantillaExcel(seleccionados)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = seleccionados.length > 0
        ? 'PLANTILLA_CONTRATOS_SELECCIONADOS.xlsx'
        : 'PLANTILLA_CONTRATOS.xlsx'
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)
      if (seleccionados.length > 0) {
        toast.success(`Plantilla descargada con ${seleccionados.length} DNI(s) precargados`)
      }
    } catch { toast.error('Error al descargar plantilla') }
  }

  // ── Generar documentos ──
  const necesitaExcel = tiposSeleccionados.some(t => ['contrato', 'compromiso'].includes(t))
  const soloFotocheck = tiposSeleccionados.length === 1 && tiposSeleccionados[0] === 'fotocheck'

  useEffect(() => {
    if (soloFotocheck && formato !== 'unico') {
      setFormato('unico')
    }
  }, [soloFotocheck, formato])

  const handleGenerar = async () => {
    if (seleccionados.length === 0) return toast.warning('Seleccione al menos un trabajador')
    if (tiposSeleccionados.length === 0) return toast.warning('Seleccione al menos un tipo de documento')
    if (necesitaExcel && !excelCargado) return toast.warning('Cargue el Excel para generar contratos/compromisos')

    setGenerando(true)
    try {
      const formatoEnvio = soloFotocheck ? 'unico' : formato
      const res = await generarDocumentos(seleccionados, tiposSeleccionados, formatoEnvio, excelData)

      // Detectar tipo de archivo
      const contentType = res.headers['content-type'] || ''
      let ext = 'zip'
      let nombre = `DOCUMENTOS_${new Date().toISOString().slice(0, 10)}.zip`

      if (contentType.includes('pdf')) {
        ext = 'pdf'; nombre = `DJ_${new Date().toISOString().slice(0, 10)}.pdf`
      } else if (contentType.includes('presentationml')) {
        ext = 'pptx'; nombre = `FOTOCHECKS_${new Date().toISOString().slice(0, 10)}.pptx`
      } else if (contentType.includes('wordprocessing')) {
        ext = 'docx'; nombre = `DOCUMENTO_${new Date().toISOString().slice(0, 10)}.docx`
      }

      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a'); a.href = url; a.download = nombre
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)

      toast.success(`Documentos generados (${seleccionados.length} trabajadores)`)
    } catch (err) {
      toast.error('Error al generar documentos')
      console.error(err)
    } finally {
      setGenerando(false)
    }
  }

  const handleProcesarAmarillo = async () => {
    if (!amarilloTexto.trim()) return toast.warning('Pegue el texto del correo para procesarlo')

    setAmarilloProcesando(true)
    try {
      const res = await procesarFotocheckAmarillo(amarilloTexto)
      const data = res.data || {}
      setAmarilloRegistros(data.registros || [])
      toast.success(`Texto procesado: ${data.total || 0} registro(s) detectado(s)`)
      if (data.total_invalidos > 0) {
        toast.warning(`${data.total_invalidos} registro(s) con DNI inválido`)
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo procesar el texto')
      setAmarilloRegistros([])
    } finally {
      setAmarilloProcesando(false)
    }
  }

  const handleGenerarAmarillo = async () => {
    const generables = amarilloRegistros.filter(item => item.puede_generar)
    if (generables.length === 0) return toast.warning('No hay registros válidos para generar')

    setAmarilloGenerando(true)
    try {
      const res = await generarFotocheckAmarillo(generables)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const fecha = new Date().toISOString().slice(0, 10)
      const nombre = generables.length === 1
        ? `FOTOCHECK_AMARILLO_${generables[0].dni}.pptx`
        : `FOTOCHECKS_AMARILLOS_${fecha}.pptx`
      const a = document.createElement('a')
      a.href = url
      a.download = nombre
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(url)
      toast.success(`Fotocheck amarillo generado (${generables.length})`)
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo generar el fotocheck amarillo')
      console.error(err)
    } finally {
      setAmarilloGenerando(false)
    }
  }

  const limpiarAmarillo = () => {
    setAmarilloTexto('')
    setAmarilloRegistros([])
  }

  // Verificar si un DNI tiene datos de Excel
  const tieneExcel = (dni) => !!excelData[dni]

  return (<>
    {/* ── CARD 1: Tipos de Documento ── */}
    <div className="card border-0 shadow-sm mb-3">
      <div className="card-header py-2 fw-bold d-flex align-items-center gap-2" style={{ backgroundColor: NAVY, color: '#fff', fontSize: 14 }}>
        <FiFileText size={16} /> Generación de Documentos
      </div>
      <div className="card-body py-3">
        <label className="form-label mb-2 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
          1. Seleccione tipos de documento a generar
        </label>
        <div className="d-flex flex-wrap gap-2 mb-3">
          {tiposDisponibles.map(t => {
            const activo = tiposSeleccionados.includes(t.key)
            return (
              <button key={t.key}
                className="btn btn-sm d-flex align-items-center gap-2 position-relative"
                style={{
                  backgroundColor: activo ? t.color : '#fff',
                  color: activo ? '#fff' : '#555',
                  border: `2px solid ${activo ? t.color : '#ddd'}`,
                  fontWeight: activo ? 'bold' : 'normal',
                  fontSize: 12, borderRadius: 10, padding: '8px 16px',
                  transition: 'all .2s'
                }}
                onClick={() => toggleTipo(t.key)}>
                <span style={{ fontSize: 16 }}>{t.icon}</span>
                <div className="text-start">
                  <div>{t.label}</div>
                  <div style={{ fontSize: 10, opacity: 0.8 }}>{t.desc}</div>
                </div>
                {activo && <FiCheck size={14} className="ms-1" />}
                {t.excel && (
                  <span className="position-absolute top-0 end-0 translate-middle badge rounded-pill"
                    style={{ backgroundColor: '#FF6F00', fontSize: 8 }}>
                    Excel
                  </span>
                )}
              </button>
            )
          })}
        </div>

        {tiposDisponibles.length === 0 && (
          <div className="alert alert-warning py-2 mb-3">
            <small>Este usuario no tiene permisos para generar documentos.</small>
          </div>
        )}

        {/* ── Carga de Excel (si se necesita) ── */}
        {necesitaExcel && (
          <div className="mb-3 p-3 rounded" style={{ backgroundColor: '#FFF3E0', border: '1px solid #FFE0B2' }}>
            <label className="form-label mb-2 fw-semibold" style={{ color: '#E65100', fontSize: 13 }}>
              2. Cargar Excel con datos de contrato
              <small className="d-block text-muted fw-normal mt-1">
                La plantilla puede salir precargada con DNI y nombre de los seleccionados. Solo completas FECHA_INICIO, UNIDAD, DIRECCION_UNIDAD y HORARIO.
              </small>
            </label>
            <div className="d-flex flex-wrap gap-2 align-items-center">
              <label className="btn btn-sm text-white d-flex align-items-center gap-1"
                style={{ backgroundColor: '#E65100', cursor: 'pointer', borderRadius: 8 }}>
                <FiUpload size={14} />
                {subiendoExcel ? 'Subiendo...' : 'Subir Excel'}
                <input type="file" accept=".xlsx,.xls" hidden onChange={handleExcelUpload} disabled={subiendoExcel} />
              </label>
              <button className="btn btn-sm btn-outline-secondary d-flex align-items-center gap-1"
                onClick={handleDescargarPlantilla} style={{ borderRadius: 8 }}>
                <FiDownload size={14} /> {seleccionados.length > 0 ? `Plantilla (${seleccionados.length})` : 'Plantilla'}
              </button>
              {excelCargado && (
                <span className="badge d-flex align-items-center gap-1" style={{ backgroundColor: '#2E7D32', fontSize: 11 }}>
                  <FiCheck size={12} /> {Object.keys(excelData).length} DNIs cargados
                </span>
              )}
            </div>
            {excelErrores.length > 0 && (
              <div className="mt-2">
                <small className="text-danger fw-semibold">Errores:</small>
                {excelErrores.slice(0, 5).map((e, i) => (
                  <small key={i} className="d-block text-danger">DNI {e.dni}: {e.error}</small>
                ))}
                {excelErrores.length > 5 && <small className="text-muted">...y {excelErrores.length - 5} más</small>}
              </div>
            )}
          </div>
        )}

        {/* ── Formato de salida ── */}
        <div className="d-flex gap-3 align-items-center mb-3">
          <label className="form-label mb-0 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
            {necesitaExcel ? '3.' : '2.'} Formato:
          </label>
          <div className="btn-group btn-group-sm">
            <button className={`btn ${formato === 'unico' ? 'text-white' : 'btn-outline-secondary'}`}
              style={formato === 'unico' ? { backgroundColor: NAVY } : {}}
              onClick={() => setFormato('unico')}>
              <FiFile size={13} className="me-1" /> Archivo único
            </button>
            <button className={`btn ${formato === 'zip' ? 'text-white' : 'btn-outline-secondary'}`}
              style={formato === 'zip' ? { backgroundColor: NAVY } : {}}
              onClick={() => setFormato('zip')}
              disabled={soloFotocheck}>
              <FiDownload size={13} className="me-1" /> ZIP individual
            </button>
          </div>
          {soloFotocheck && (
            <small className="text-muted">Para fotocheck masivo se genera un solo PPTX.</small>
          )}
        </div>

        {/* ── Filtros ── */}
        <div className="row g-2 align-items-end mb-3">
          <div className="col-3 col-md-1">
            <label className="form-label mb-1"><small>Grupo</small></label>
            <input type="number" className="form-control form-control-sm" value={filtroGrupo}
              onChange={e => setFiltroGrupo(e.target.value)} placeholder="#" />
          </div>
          <div className="col-5 col-md-2">
            <label className="form-label mb-1"><small>DNI</small></label>
            <input type="text" className="form-control form-control-sm" value={filtroDni}
              onChange={e => setFiltroDni(e.target.value)} placeholder="Buscar..." />
          </div>
          <div className="col-auto">
            <button className="btn btn-sm text-white" style={{ backgroundColor: NAVY }} onClick={cargar}>
              <FiSearch size={14} /> Buscar
            </button>
          </div>
        </div>

        {/* ── Botón generar ── */}
        <div className="d-flex flex-wrap gap-2 mb-3 align-items-center">
          <button className="btn btn-sm text-white d-flex align-items-center gap-1 px-4 py-2"
            style={{ backgroundColor: seleccionados.length > 0 ? '#2E7D32' : '#999', borderRadius: 10, fontSize: 13 }}
            onClick={handleGenerar}
            disabled={seleccionados.length === 0 || tiposSeleccionados.length === 0 || generando}>
            {generando
              ? <><span className="spinner-border spinner-border-sm me-1" />Generando...</>
              : <><FiDownload size={15} /> Generar {tiposSeleccionados.map(t => tiposDisponibles.find(d => d.key === t)?.icon).join(' ')} ({seleccionados.length})</>}
          </button>
          <small className="text-muted">
            {seleccionados.length > 0
              ? `${seleccionados.length} de ${postulantes.length} seleccionados · ${tiposSeleccionados.length} tipo(s)`
              : 'Seleccione trabajadores en la tabla'}
          </small>
        </div>

        {/* ── Tabla de trabajadores ── */}
        <div className="table-responsive">
          <table className="table table-hover table-sm mb-0" style={{ fontSize: 13 }}>
            <thead style={{ backgroundColor: NAVY, color: '#fff' }}>
              <tr>
                <th style={{ width: 36 }}>
                  <input type="checkbox" checked={seleccionados.length === postulantes.length && postulantes.length > 0}
                    onChange={toggleTodos} />
                </th>
                <th>DNI</th>
                <th>Apellidos y Nombres</th>
                <th>Grupo</th>
                <th className="d-none d-md-table-cell">Correo</th>
                <th className="d-none d-md-table-cell">Banco</th>
                {necesitaExcel && <th>Excel</th>}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={necesitaExcel ? 7 : 6} className="text-center py-3">
                  <div className="spinner-border spinner-border-sm" />
                </td></tr>
              ) : postulantes.length === 0 ? (
                <tr><td colSpan={necesitaExcel ? 7 : 6} className="text-center py-3 text-muted">Sin registros</td></tr>
              ) : postulantes.map(p => {
                const hasExcel = tieneExcel(p.dni)
                return (
                  <tr key={p.id} style={seleccionados.includes(p.id) ? { backgroundColor: '#E3F2FD' } : {}}>
                    <td><input type="checkbox" checked={seleccionados.includes(p.id)} onChange={() => toggleSel(p.id)} /></td>
                    <td className="fw-semibold">{p.dni}</td>
                    <td>{p.apellidos_nombres || `${p.apellido_paterno || ''} ${p.apellido_materno || ''}, ${p.nombres || ''}`}</td>
                    <td>{p.grupo ? <span className="badge" style={{ backgroundColor: '#6A1B9A' }}>{p.grupo}</span> : '—'}</td>
                    <td className="d-none d-md-table-cell"><small>{p.correo || '—'}</small></td>
                    <td className="d-none d-md-table-cell"><small>{p.banco || '—'}</small></td>
                    {necesitaExcel && (
                      <td>
                        {hasExcel ? (
                          <span className="badge" style={{ backgroundColor: '#2E7D32', fontSize: 10 }} title={`${excelData[p.dni]?.unidad} | ${excelData[p.dni]?.fecha_inicio}`}>
                            <FiCheck size={10} /> Sí
                          </span>
                        ) : (
                          <span className="badge bg-secondary" style={{ fontSize: 10 }}>No</span>
                        )}
                      </td>
                    )}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    {puedeFotocheckAmarillo && (
    <div className="card border-0 shadow-sm">
      <div className="card-header py-2 fw-bold d-flex align-items-center gap-2" style={{ backgroundColor: '#B8860B', color: '#fff', fontSize: 14 }}>
        <FiCamera size={16} /> Fotocheck Amarillo por Correo
      </div>
      <div className="card-body py-3">
        <label className="form-label mb-2 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
          Pega el texto tal como llega por correo. El sistema reconocerá el DNI, buscará la foto y generará el formato amarillo.
        </label>
        <textarea
          className="form-control mb-3"
          rows={9}
          value={amarilloTexto}
          onChange={e => setAmarilloTexto(e.target.value)}
          placeholder={`Nombre del Trabajador\nGONZALO ELEAZAR ROSALES ANTON\nDNI\n62433806\nCargo actual\nOPERARIO\nAutorización\nTrabajos en Altura: NIVEL 1\nFecha de vigencia\n10/03/2027`}
          style={{ fontSize: 12, fontFamily: 'Consolas, monospace' }}
        />

        <div className="d-flex flex-wrap gap-2 align-items-center mb-3">
          <button
            className="btn btn-sm text-white d-flex align-items-center gap-1"
            style={{ backgroundColor: '#B8860B', borderRadius: 8 }}
            onClick={handleProcesarAmarillo}
            disabled={amarilloProcesando}
          >
            {amarilloProcesando ? <><span className="spinner-border spinner-border-sm me-1" />Procesando...</> : <><FiSearch size={14} /> Procesar texto</>}
          </button>
          <button className="btn btn-sm btn-outline-secondary d-flex align-items-center gap-1" onClick={limpiarAmarillo}>
            <FiRefreshCw size={14} /> Limpiar
          </button>
          <button
            className="btn btn-sm text-white d-flex align-items-center gap-1"
            style={{ backgroundColor: amarilloRegistros.some(item => item.puede_generar) ? '#2E7D32' : '#999', borderRadius: 8 }}
            onClick={handleGenerarAmarillo}
            disabled={!amarilloRegistros.some(item => item.puede_generar) || amarilloGenerando}
          >
            {amarilloGenerando ? <><span className="spinner-border spinner-border-sm me-1" />Generando...</> : <><FiDownload size={14} /> Generar amarillo ({amarilloRegistros.filter(item => item.puede_generar).length})</>}
          </button>
          <small className="text-muted">
            Si no encuentra foto, igual sale con placeholder para que no tengas que rehacer el formato.
          </small>
        </div>

        <div className="table-responsive">
          <table className="table table-hover table-sm mb-0" style={{ fontSize: 12 }}>
            <thead style={{ backgroundColor: NAVY, color: '#fff' }}>
              <tr>
                <th style={{ width: 42 }}>#</th>
                <th>DNI</th>
                <th>Nombre</th>
                <th>Cargo</th>
                <th className="d-none d-lg-table-cell">Autorización</th>
                <th>Vigencia</th>
                <th>BD</th>
                <th>Foto</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {amarilloRegistros.length === 0 ? (
                <tr>
                  <td colSpan={9} className="text-center py-3 text-muted">
                    Sin registros procesados aún
                  </td>
                </tr>
              ) : amarilloRegistros.map(item => {
                const badgeStyle = item.status === 'ok'
                  ? { backgroundColor: '#2E7D32' }
                  : item.status === 'warning'
                    ? { backgroundColor: '#EF6C00' }
                    : { backgroundColor: '#C62828' }
                return (
                  <tr key={`${item.idx}-${item.dni}`}>
                    <td className="text-muted">{item.idx}</td>
                    <td className="fw-semibold">{item.dni || '—'}</td>
                    <td>
                      <div className="fw-semibold">{item.nombre_resuelto || item.nombre_input || '—'}</div>
                      {item.nombre_input && item.nombre_input !== item.nombre_resuelto && (
                        <small className="text-muted">Correo: {item.nombre_input}</small>
                      )}
                    </td>
                    <td>{item.cargo_actual || '—'}</td>
                    <td className="d-none d-lg-table-cell" style={{ maxWidth: 260 }}>{item.autorizacion || '—'}</td>
                    <td>{item.fecha_vigencia || '—'}</td>
                    <td>
                      <span className="badge" style={item.encontrado ? { backgroundColor: '#2E7D32' } : { backgroundColor: '#6c757d' }}>
                        {item.encontrado ? 'Sí' : 'No'}
                      </span>
                    </td>
                    <td>
                      <span className="badge" style={item.foto_encontrada ? { backgroundColor: '#1565C0' } : { backgroundColor: '#EF6C00' }}>
                        {item.foto_encontrada ? 'Sí' : 'Placeholder'}
                      </span>
                    </td>
                    <td>
                      <span className="badge" style={badgeStyle}>{item.estado}</span>
                      {item.observaciones?.length > 0 && (
                        <small className="d-block text-muted mt-1">{item.observaciones.join(' · ')}</small>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
    )}
  </>)
}


/* ═══════════════════════════════════════════════════
   TAB 4: USUARIOS Y PERMISOS
   ═══════════════════════════════════════════════════ */
function UsuariosTab({ usuarioActual, onUsuarioActualizado }) {
  const [usuarios, setUsuarios] = useState([])
  const [loading, setLoading] = useState(true)
  const [guardando, setGuardando] = useState(false)
  const [actualizandoEstadoId, setActualizandoEstadoId] = useState(null)
  const [editandoId, setEditandoId] = useState(null)
  const [filtroTexto, setFiltroTexto] = useState('')
  const [rolesDisponibles, setRolesDisponibles] = useState(ROLE_OPTIONS)
  const [permisosDisponibles, setPermisosDisponibles] = useState(PERMISSION_OPTIONS)
  const [form, setForm] = useState(buildUsuarioForm())

  const cargarUsuarios = useCallback(async () => {
    setLoading(true)
    try {
      const [usuariosRes, metaRes] = await Promise.all([
        listarUsuariosAdmin(),
        obtenerRolesPermisos().catch(() => null),
      ])

      const meta = metaRes?.data || {}
      const backendRoles = Array.isArray(meta.roles) ? meta.roles : []
      const backendPermisos = Array.isArray(meta.permisos) ? meta.permisos : []

      const roleKeys = [...new Set([
        ...ROLE_OPTIONS.map(item => item.key),
        ...backendRoles.map(item => item.key).filter(Boolean),
      ])]
      const permissionKeys = [...new Set([
        ...ADMIN_PERMISSION_KEYS,
        ...backendPermisos.filter(Boolean),
      ])]

      setRolesDisponibles(
        roleKeys.map((key) => ({
          key,
          label: ROLE_LABELS[key] || key.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()),
        }))
      )
      setPermisosDisponibles(
        permissionKeys.map((key) => ({
          key,
          label: PERMISSION_LABELS[key] || key.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()),
        }))
      )
      setUsuarios(usuariosRes.data?.data || [])
    } catch (err) {
      const status = err.response?.status
      if (status === 401) {
        toast.error('La sesión venció. Vuelve a ingresar.')
      } else if (status === 403) {
        toast.error('Este usuario no tiene permiso para gestionar usuarios.')
      } else {
        toast.error(err.response?.data?.error || 'No se pudieron cargar los usuarios')
      }
      console.error('Error cargando usuarios:', err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    cargarUsuarios()
  }, [cargarUsuarios])

  const resetForm = () => {
    setEditandoId(null)
    setForm(buildUsuarioForm())
  }

  const handleSeleccionarUsuario = (usuario) => {
    setEditandoId(usuario.id)
    setForm(buildUsuarioForm(usuario))
  }

  const handleChange = (field, value) => {
    setForm(prev => ({ ...prev, [field]: value }))
  }

  const handleChangeRol = (rol) => {
    setForm(prev => {
      const rolUpper = (rol || 'PERSONALIZADO').toUpperCase()
      const basePermisos = rolUpper === 'PERSONALIZADO'
        ? prev.permisos
        : applyRoleDefaults(rolUpper)
      return {
        ...prev,
        rol: rolUpper,
        permisos: normalizarPermisosUsuario(basePermisos, rolUpper),
      }
    })
  }

  const handleTogglePermiso = (permiso) => {
    setForm(prev => {
      if (prev.rol === 'SUPERADMIN') {
        return prev
      }

      const next = new Set(prev.permisos)
      if (next.has(permiso)) next.delete(permiso)
      else next.add(permiso)

      return {
        ...prev,
        rol: prev.rol === 'PERSONALIZADO' ? prev.rol : 'PERSONALIZADO',
        permisos: normalizarPermisosUsuario([...next], 'PERSONALIZADO'),
      }
    })
  }

  const aplicarUsuarioActualizado = useCallback((usuarioGuardado) => {
    if (!usuarioGuardado) return

    setUsuarios((prev) => prev.map((usuario) => (
      usuario.id === usuarioGuardado.id ? usuarioGuardado : usuario
    )))

    if (editandoId === usuarioGuardado.id) {
      setForm(buildUsuarioForm(usuarioGuardado))
    }

    if (usuarioActual?.id === usuarioGuardado.id && onUsuarioActualizado) {
      onUsuarioActualizado(usuarioGuardado)
    }
  }, [editandoId, onUsuarioActualizado, usuarioActual?.id])

  const handleToggleActivo = async (usuario) => {
    if (usuarioActual?.id === usuario.id) {
      toast.info('No puede desactivar su propia sesión desde este panel.')
      return
    }

    const siguienteEstado = !usuario.activo
    setActualizandoEstadoId(usuario.id)

    try {
      const res = await actualizarUsuarioAdmin(usuario.id, { activo: siguienteEstado })
      const usuarioGuardado = res.data?.data
      aplicarUsuarioActualizado(usuarioGuardado)
      toast.success(`Usuario ${siguienteEstado ? 'activado' : 'desactivado'}`)
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo actualizar el estado del usuario')
    } finally {
      setActualizandoEstadoId(null)
    }
  }

  const handleGuardar = async () => {
    const payload = {
      username: form.username.trim(),
      nombre_completo: form.nombre_completo.trim(),
      password: form.password,
      rol: form.rol,
      permisos: normalizarPermisosUsuario(form.permisos, form.rol),
      activo: form.activo,
    }

    if (!payload.username) return toast.warning('Ingrese el usuario')
    if (!payload.nombre_completo) return toast.warning('Ingrese el nombre completo')
    if (!editandoId && payload.password.trim().length < 6) {
      return toast.warning('La contraseña debe tener al menos 6 caracteres')
    }
    if (editandoId && payload.password && payload.password.trim().length > 0 && payload.password.trim().length < 6) {
      return toast.warning('La nueva contraseña debe tener al menos 6 caracteres')
    }
    if (!editandoId && !payload.password.trim()) {
      return toast.warning('Ingrese la contraseña inicial')
    }

    if (!payload.password.trim()) {
      delete payload.password
    } else {
      payload.password = payload.password.trim()
    }

    setGuardando(true)
    try {
      const res = editandoId
        ? await actualizarUsuarioAdmin(editandoId, payload)
        : await crearUsuarioAdmin(payload)

      const usuarioGuardado = res.data?.data
      toast.success(editandoId ? 'Usuario actualizado' : 'Usuario creado')
      await cargarUsuarios()

      if (usuarioGuardado && usuarioActual?.id === usuarioGuardado.id && onUsuarioActualizado) {
        onUsuarioActualizado(usuarioGuardado)
      }

      resetForm()
    } catch (err) {
      const detalles = err.response?.data?.detalles
      toast.error(Array.isArray(detalles) && detalles.length > 0
        ? detalles[0]
        : (err.response?.data?.error || 'No se pudo guardar el usuario'))
    } finally {
      setGuardando(false)
    }
  }

  const usuariosFiltrados = usuarios.filter((usuario) => {
    const term = filtroTexto.trim().toLowerCase()
    if (!term) return true
    return [
      usuario.username,
      usuario.nombre_completo,
      ROLE_LABELS[(usuario.rol || '').toUpperCase()] || usuario.rol,
    ].some(value => String(value || '').toLowerCase().includes(term))
  })

  return (
    <div className="row g-3">
      <div className="col-lg-5">
        <div className="card border-0 shadow-sm h-100">
          <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
            <span className="fw-bold" style={{ fontSize: 14 }}>
              {editandoId ? 'Editar usuario' : 'Nuevo usuario'}
            </span>
            <button className="btn btn-sm" style={{ backgroundColor: GOLD, color: NAVY }} onClick={resetForm}>
              <FiPlus size={14} className="me-1" /> Nuevo
            </button>
          </div>
          <form
            className="card-body"
            onSubmit={(e) => {
              e.preventDefault()
              handleGuardar()
            }}
          >
            <div className="mb-3">
              <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Usuario</label>
              <input
                className="form-control"
                value={form.username}
                onChange={(e) => handleChange('username', e.target.value)}
                placeholder="seleccion.personal"
              />
            </div>
            <div className="mb-3">
              <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Nombre completo</label>
              <input
                className="form-control"
                value={form.nombre_completo}
                onChange={(e) => handleChange('nombre_completo', e.target.value)}
                placeholder="Nombre y apellidos"
              />
            </div>
            <div className="mb-3">
              <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>
                {editandoId ? 'Nueva contraseña' : 'Contraseña inicial'}
              </label>
              <input
                type="password"
                className="form-control"
                value={form.password}
                onChange={(e) => handleChange('password', e.target.value)}
                placeholder={editandoId ? 'Déjelo vacío para conservar la actual' : 'Mínimo 6 caracteres'}
              />
            </div>
            <div className="row g-3 align-items-end mb-3">
              <div className="col-sm-8">
                <label className="form-label mb-1 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Rol</label>
                <select className="form-select" value={form.rol} onChange={(e) => handleChangeRol(e.target.value)}>
                  {rolesDisponibles.map((rol) => (
                    <option key={rol.key} value={rol.key}>{rol.label}</option>
                  ))}
                </select>
              </div>
              <div className="col-sm-4">
                <div className="form-check form-switch mt-4 pt-1">
                  <input
                    className="form-check-input"
                    type="checkbox"
                    checked={form.activo}
                    onChange={(e) => handleChange('activo', e.target.checked)}
                    id="usuario-activo"
                  />
                  <label className="form-check-label" htmlFor="usuario-activo">Activo</label>
                </div>
              </div>
            </div>

            <div className="alert alert-light border py-2 mb-3" style={{ fontSize: 12 }}>
              <div className="fw-semibold" style={{ color: NAVY }}>Lógica recomendada</div>
              <div className="text-muted">
                Selecciona un rol para precargar permisos y, si necesitas ajustar alguno, el usuario pasa a rol personalizado.
              </div>
            </div>

            <div className="mb-3">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <label className="form-label mb-0 fw-semibold" style={{ color: NAVY, fontSize: 13 }}>Permisos</label>
                <small className="text-muted">
                  {form.rol === 'SUPERADMIN'
                    ? 'Acceso total'
                    : `${form.permisos.length} permiso(s) activo(s)`}
                </small>
              </div>
              <div className="d-grid gap-2">
                {PERMISSION_GROUPS.map((group) => (
                  <div key={group.key} className="border rounded p-2">
                    <div className="fw-semibold mb-2" style={{ color: NAVY, fontSize: 12 }}>{group.label}</div>
                    <div className="row g-2">
                      {group.permisos
                        .filter((permiso) => permisosDisponibles.some((item) => item.key === permiso))
                        .map((permiso) => (
                          <div key={permiso} className="col-12">
                            <div className="form-check">
                              <input
                                className="form-check-input"
                                type="checkbox"
                                id={`perm-${permiso}`}
                                checked={form.permisos.includes(permiso) || form.rol === 'SUPERADMIN'}
                                disabled={form.rol === 'SUPERADMIN'}
                                onChange={() => handleTogglePermiso(permiso)}
                              />
                              <label className="form-check-label" htmlFor={`perm-${permiso}`} style={{ fontSize: 13 }}>
                                {PERMISSION_LABELS[permiso] || permiso}
                              </label>
                            </div>
                          </div>
                        ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="d-flex gap-2">
              <button type="submit" className="btn text-white" style={{ backgroundColor: NAVY }} disabled={guardando}>
                {guardando ? <span className="spinner-border spinner-border-sm me-1" /> : <FiCheck className="me-1" />}
                {editandoId ? 'Guardar cambios' : 'Crear usuario'}
              </button>
              <button type="button" className="btn btn-outline-secondary" onClick={resetForm} disabled={guardando}>
                Cancelar
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="col-lg-7">
        <div className="card border-0 shadow-sm h-100">
          <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
            <span className="fw-bold" style={{ fontSize: 14 }}>Usuarios creados</span>
            <div className="d-flex gap-1">
              <button className="btn btn-sm" style={{ backgroundColor: GOLD, color: NAVY }} onClick={cargarUsuarios}>
                <FiRefreshCw size={14} />
              </button>
            </div>
          </div>
          <div className="card-body">
            <div className="mb-3">
              <input
                className="form-control"
                value={filtroTexto}
                onChange={(e) => setFiltroTexto(e.target.value)}
                placeholder="Buscar por usuario, nombre o rol"
              />
            </div>
            <div className="table-responsive">
              <table className="table table-hover align-middle" style={{ fontSize: 13 }}>
                <thead className="table-light">
                  <tr>
                    <th>Usuario</th>
                    <th>Nombre</th>
                    <th>Rol</th>
                    <th>Estado</th>
                    <th>Permisos</th>
                    <th style={{ width: 180 }}>Acc.</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="text-center py-4">
                        <div className="spinner-border spinner-border-sm me-2" />
                        Cargando...
                      </td>
                    </tr>
                  ) : usuariosFiltrados.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="text-center py-4 text-muted">Sin usuarios registrados</td>
                    </tr>
                  ) : usuariosFiltrados.map((usuario) => (
                    <tr key={usuario.id} style={editandoId === usuario.id ? { backgroundColor: '#FFF8E1' } : {}}>
                      <td className="fw-semibold">
                        {usuario.username}
                        {usuarioActual?.id === usuario.id && (
                          <small className="d-block text-muted">Tu sesión actual</small>
                        )}
                      </td>
                      <td>{usuario.nombre_completo}</td>
                      <td>
                        <span className="badge" style={{
                          backgroundColor: (usuario.rol || '').toUpperCase() === 'SUPERADMIN'
                            ? '#6A1B9A'
                            : (usuario.rol || '').toUpperCase() === 'SELECCION_PERSONAL'
                              ? '#1565C0'
                              : '#455A64',
                        }}>
                          {ROLE_LABELS[(usuario.rol || '').toUpperCase()] || usuario.rol}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${usuario.activo ? 'bg-success' : 'bg-secondary'}`}>
                          {usuario.activo ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td>
                        {(usuario.rol || '').toUpperCase() === 'SUPERADMIN' ? (
                          <small className="text-muted">Todos los permisos</small>
                        ) : (
                          <small className="text-muted">
                            {(usuario.permisos || []).length === 0
                              ? 'Sin permisos'
                              : (usuario.permisos || [])
                                .slice(0, 3)
                                .map((permiso) => PERMISSION_LABELS[permiso] || permiso)
                                .join(' · ')}
                            {(usuario.permisos || []).length > 3 ? ` +${usuario.permisos.length - 3}` : ''}
                          </small>
                        )}
                      </td>
                      <td>
                        <div className="d-flex gap-1">
                          <button
                            className="btn btn-sm btn-outline-primary p-1"
                            onClick={() => handleSeleccionarUsuario(usuario)}
                            title="Editar usuario"
                          >
                            <FiEdit2 size={14} />
                          </button>
                          <button
                            className={`btn btn-sm ${usuario.activo ? 'btn-outline-secondary' : 'btn-outline-success'}`}
                            onClick={() => handleToggleActivo(usuario)}
                            disabled={actualizandoEstadoId === usuario.id || usuarioActual?.id === usuario.id}
                            title={usuarioActual?.id === usuario.id
                              ? 'No puede cambiar el estado de su propia sesión'
                              : (usuario.activo ? 'Desactivar usuario' : 'Activar usuario')}
                          >
                            {actualizandoEstadoId === usuario.id ? (
                              <span className="spinner-border spinner-border-sm" />
                            ) : (
                              <>
                                {usuario.activo ? <FiX size={13} className="me-1" /> : <FiCheck size={13} className="me-1" />}
                                {usuario.activo ? 'Desactivar' : 'Activar'}
                              </>
                            )}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
