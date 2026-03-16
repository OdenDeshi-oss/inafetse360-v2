import React, { useState, useEffect, useRef } from 'react'
import { toast } from 'react-toastify'
import { FiSearch, FiSave, FiDownload, FiAlertCircle, FiCheckCircle, FiLock, FiUpload, FiImage, FiCamera, FiFileText } from 'react-icons/fi'
import Navbar from '../components/Navbar.jsx'
import Loading from '../components/Loading.jsx'
import CameraCapture from '../components/CameraCapture.jsx'
import { obtenerCatalogos, buscarPorDni, crearPostulante, actualizarPostulante, descargarConstanciaPublica, procesarFotoDni, subirFotoBanco, validarAccesoFormulario } from '../api.js'
import { getRecaptchaToken } from '../utils/recaptcha.js'

const PASOS = [
  { titulo: 'Identificación', icono: '🪪' },
  { titulo: 'Datos Personales', icono: '👤' },
  { titulo: 'Formación y Previsión', icono: '👔' },
  { titulo: 'Experiencia y Contacto', icono: '💼' },
  { titulo: 'Foto del Postulante', icono: '📸' },
]

const DOMINIOS_SUGERIDOS = ['gmail.com', 'hotmail.com', 'outlook.com', 'yahoo.com', 'live.com', 'icloud.com']

const INITIAL_FORM = {
  dni: '', apellido_paterno: '', apellido_materno: '', nombres: '',
  apellidos_nombres: '', fecha_nacimiento: '', nacionalidad: 'PERUANA',
  direccion: '', direccion_referencia: '', departamento: '',
  provincia: '', distrito_id: '', celular: '',
  celular_secundario: '', correo: '', estado_civil_id: '', sexo_id: '',
  talla_camisa_id: '', talla_pantalon_id: '', talla_calzado_id: '',
  grado_instruccion_id: '', pension_situacion: '', pension_tipo: '',
  banco_id: '', banco_modo: '', foto_banco_url: '',
  puesto: '', empresa: '', tiempo_trabajo: '',
  contacto_nombre: '', contacto_parentesco: '', contacto_celular: '',
  foto_url: '', edad: '',
}

function mapearCatalogo(valorApi, opciones) {
  if (!valorApi || !opciones) return ''
  const v = valorApi.toUpperCase().trim()
  for (const op of opciones) {
    const d = op.descripcion.toUpperCase().trim()
    if (v === d || d.includes(v) || v.includes(d.replace('(A)', '').trim())) return op.id.toString()
  }
  const mapeos = {
    'SOLTERO': 'SOLTERO', 'SOLTERA': 'SOLTERO',
    'CASADO': 'CASADO', 'CASADA': 'CASADO',
    'DIVORCIADO': 'DIVORCIADO', 'DIVORCIADA': 'DIVORCIADO',
    'VIUDO': 'VIUDO', 'VIUDA': 'VIUDO',
    'CONVIVIENTE': 'CONVIVIENTE',
  }
  const norm = mapeos[v] || v
  for (const op of opciones) {
    if (op.descripcion.toUpperCase().includes(norm)) return op.id.toString()
  }
  return ''
}

function detectarModoBanco(data = {}, bancos = []) {
  const bancoDesc = (data.banco || bancos.find(b => b.id?.toString() === data.banco_id?.toString())?.descripcion || '').toUpperCase()
  if (data.foto_banco_url) return 'CUENTA_PROPIA'
  if (bancoDesc.includes('BCP')) return 'APERTURA_BCP'
  if (bancoDesc.includes('INTERBANK')) return 'APERTURA_INTERBANK'
  if (data.banco_id) return 'CUENTA_PROPIA'
  return ''
}

export default function PublicForm() {
  const [catalogos, setCatalogos] = useState({})
  const [form, setForm] = useState({ ...INITIAL_FORM })
  const [paso, setPaso] = useState(0)
  const [loading, setLoading] = useState(true)
  const [enviando, setEnviando] = useState(false)
  const [bloqueado, setBloqueado] = useState(false)
  const [registroExitoso, setRegistroExitoso] = useState(null)
  const [modoEdicion, setModoEdicion] = useState(false)
  const [postulanteId, setPostulanteId] = useState(null)
  const [editToken, setEditToken] = useState('')
  const [accessGranted, setAccessGranted] = useState(false)
  const [accessToken, setAccessToken] = useState('')
  const [accessMeta, setAccessMeta] = useState(null)
  const [validandoAcceso, setValidandoAcceso] = useState(false)
  const [dniValidado, setDniValidado] = useState(false)
  const [errores, setErrores] = useState({})
  const [datosEncontrados, setDatosEncontrados] = useState(false)
  const [fotoProcesando, setFotoProcesando] = useState(false)
  const [fotoError, setFotoError] = useState('')
  const [bancoPreviewing, setBancoPreviewing] = useState(null)
  const [bancoSubiendo, setBancoSubiendo] = useState(false)
  const [bancoArchivoTipo, setBancoArchivoTipo] = useState('')
  const [bancoArchivoNombre, setBancoArchivoNombre] = useState('')
  const [sugerenciasCorreo, setSugerenciasCorreo] = useState([])
  const [mostrarSugerencias, setMostrarSugerencias] = useState(false)
  const [honeypot, setHoneypot] = useState('')
  const [formStartedAt, setFormStartedAt] = useState(Date.now())
  const bancoInputRef = useRef(null)
  const correoRef = useRef(null)

  const obtenerBancoIdEspecial = (matcher) => {
    const match = (catalogos.bancos || []).find(b => b.descripcion?.toUpperCase().includes(matcher))
    return match?.id?.toString() || ''
  }

  const limpiarCargaBancaria = () => {
    setBancoPreviewing(null)
    setBancoArchivoTipo('')
    setBancoArchivoNombre('')
  }

  const seleccionarModoBanco = (modo) => {
    const bancoId = modo === 'APERTURA_BCP'
      ? obtenerBancoIdEspecial('BCP')
      : modo === 'APERTURA_INTERBANK'
        ? obtenerBancoIdEspecial('INTERBANK')
        : ''

    setForm((p) => ({
      ...p,
      banco_modo: modo,
      banco_id: bancoId,
      foto_banco_url: modo === 'CUENTA_PROPIA' ? p.foto_banco_url : '',
    }))

    if (modo !== 'CUENTA_PROPIA') limpiarCargaBancaria()
    setErrores((p) => ({ ...p, banco_modo: null, banco_id: null, foto_banco_url: null }))
  }

  const esPdfBanco = (value) => String(value || '').startsWith('data:application/pdf') || /\.pdf($|\?)/i.test(String(value || ''))

  // Restaurar estado guardado (por si cámara nativa recargó)
  useEffect(() => {
    try {
      const saved = sessionStorage.getItem('formState')
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed.form) setForm(parsed.form)
        if (parsed.paso !== undefined) setPaso(parsed.paso)
        if (parsed.dniValidado) setDniValidado(true)
        if (parsed.datosEncontrados) setDatosEncontrados(true)
        if (parsed.modoEdicion) { setModoEdicion(true); setPostulanteId(parsed.postulanteId) }
        if (parsed.editToken) setEditToken(parsed.editToken)
        if (parsed.accessGranted) setAccessGranted(true)
        if (parsed.accessToken) setAccessToken(parsed.accessToken)
        if (parsed.accessMeta) setAccessMeta(parsed.accessMeta)
        if (parsed.formStartedAt) setFormStartedAt(parsed.formStartedAt)
        sessionStorage.removeItem('formState')
      }
    } catch (e) { /* ignore */ }
  }, [])

  const guardarEstado = () => {
    try {
      sessionStorage.setItem('formState', JSON.stringify({
        form, paso, dniValidado, datosEncontrados, modoEdicion, postulanteId, editToken,
        accessGranted, accessToken, accessMeta, formStartedAt,
      }))
    } catch (e) { /* ignore */ }
  }

  const buildSecurityPayload = async (action) => ({
    website: honeypot,
    form_started_at: formStartedAt,
    captcha_token: await getRecaptchaToken(action),
  })

  const handleValidarAcceso = async () => {
    const dni = (form.dni || '').replace(/\D/g, '')
    if (![8, 9].includes(dni.length)) {
      toast.warning('El documento debe tener 8 o 9 dígitos para continuar')
      return
    }

    setValidandoAcceso(true)
    try {
      const seguridad = await buildSecurityPayload('public_form_access')
      const res = await validarAccesoFormulario({
        dni,
        ...seguridad,
      })
      const convocatoria = res.data?.convocatoria || null
      setAccessGranted(true)
      setAccessToken(res.data?.access_token || '')
      setAccessMeta(convocatoria)
      setForm((prev) => ({
        ...prev,
        dni,
        nacionalidad: dni.length === 8 ? 'PERUANA' : 'EXTRANJERA',
      }))
      setBloqueado(false)
      setRegistroExitoso(null)
      setDatosEncontrados(false)
      setDniValidado(false)
      setModoEdicion(false)
      setPostulanteId(null)
      setEditToken('')
      toast.success(`Acceso habilitado${convocatoria?.nombre ? `: ${convocatoria.nombre}` : ''}`)
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo validar el acceso')
    } finally {
      setValidandoAcceso(false)
    }
  }

  useEffect(() => {
    obtenerCatalogos()
      .then((res) => setCatalogos(res.data))
      .catch(() => toast.error('Error al cargar catálogos'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (form.fecha_nacimiento) {
      const n = new Date(form.fecha_nacimiento + 'T00:00:00')
      const h = new Date()
      let e = h.getFullYear() - n.getFullYear()
      if (h.getMonth() < n.getMonth() || (h.getMonth() === n.getMonth() && h.getDate() < n.getDate())) e--
      setForm((p) => ({ ...p, edad: e }))
    }
  }, [form.fecha_nacimiento])

  const handleChange = (e) => {
    const { name, value } = e.target
    setForm((p) => ({ ...p, [name]: value.toUpperCase() }))
    if (errores[name]) setErrores((p) => ({ ...p, [name]: null }))
  }

  const handleChangeNoUpper = (e) => {
    const { name, value } = e.target
    setForm((p) => ({ ...p, [name]: value }))
    if (errores[name]) setErrores((p) => ({ ...p, [name]: null }))
  }

  // ── Correo con sugerencias ──
  const handleCorreoChange = (e) => {
    const val = e.target.value.toLowerCase().replace(/\s/g, '')
    setForm((p) => ({ ...p, correo: val }))
    if (errores.correo) setErrores((p) => ({ ...p, correo: null }))

    if (val.includes('@')) {
      const partes = val.split('@')
      const dominio = partes[1] || ''
      if (dominio.length > 0 && !dominio.includes('.')) {
        const sugs = DOMINIOS_SUGERIDOS.filter(d => d.startsWith(dominio))
        setSugerenciasCorreo(sugs.map(d => `${partes[0]}@${d}`))
        setMostrarSugerencias(sugs.length > 0)
      } else if (dominio === '') {
        setSugerenciasCorreo(DOMINIOS_SUGERIDOS.map(d => `${partes[0]}@${d}`))
        setMostrarSugerencias(true)
      } else {
        setMostrarSugerencias(false)
      }
    } else {
      setMostrarSugerencias(false)
    }
  }

  const seleccionarCorreo = (email) => {
    setForm((p) => ({ ...p, correo: email }))
    setMostrarSugerencias(false)
    if (errores.correo) setErrores((p) => ({ ...p, correo: null }))
  }

  // ── Buscar DNI ──
  const handleBuscarDni = async () => {
    if (!accessToken) {
      toast.info('Primero valide su acceso al formulario')
      return
    }
    const esExtranjero = form.nacionalidad !== 'PERUANA'
    const len = esExtranjero ? 9 : 8
    if (form.dni.length !== len) {
      toast.warning(`El DNI debe tener ${len} dígitos`)
      return
    }
    setLoading(true)
    setDatosEncontrados(false)
    try {
      const seguridad = await buildSecurityPayload('lookup_dni')
      const res = await buscarPorDni({
        dni: form.dni,
        nacionalidad: form.nacionalidad,
        access_token: accessToken,
        ...seguridad,
      })
      const { estado, data, reniec, mensaje } = res.data

      if (estado === 'mismo_dia') {
        setBloqueado(true)
        setRegistroExitoso(data || { dni: form.dni })
        setEditToken('')
        toast.info(mensaje)
      } else if (estado === 'otro_dia') {
        const d = data
        setForm({
          ...INITIAL_FORM, ...d,
          fecha_nacimiento: d.fecha_nacimiento || '',
          distrito_id: d.distrito_id?.toString() || '',
          estado_civil_id: d.estado_civil_id?.toString() || '',
          sexo_id: d.sexo_id?.toString() || '',
          talla_camisa_id: d.talla_camisa_id?.toString() || '',
          talla_pantalon_id: d.talla_pantalon_id?.toString() || '',
          talla_calzado_id: d.talla_calzado_id?.toString() || '',
          grado_instruccion_id: d.grado_instruccion_id?.toString() || '',
          pension_situacion: d.pension_situacion || '',
          pension_tipo: d.pension_tipo || '',
          banco_id: d.banco_id?.toString() || '',
          banco_modo: detectarModoBanco(d, catalogos.bancos),
        })
        setModoEdicion(true)
        setPostulanteId(d.id)
        setEditToken(res.data.edit_token || '')
        setDniValidado(true)
        setDatosEncontrados(true)
        toast.info(mensaje)
      } else {
        setEditToken('')
        setDniValidado(true)
        if (reniec) {
          setDatosEncontrados(true)
          const nf = { ...INITIAL_FORM, dni: form.dni, nacionalidad: form.nacionalidad }
          nf.apellido_paterno = (reniec.apellido_paterno || '').toUpperCase()
          nf.apellido_materno = (reniec.apellido_materno || '').toUpperCase()
          nf.nombres = (reniec.nombres || '').toUpperCase()
          nf.apellidos_nombres = (reniec.apellidos_nombres || '').toUpperCase()
          if (reniec.fecha_nacimiento) nf.fecha_nacimiento = reniec.fecha_nacimiento
          nf.direccion = (reniec.direccion || '').toUpperCase().slice(0, 50)
          nf.direccion_referencia = (reniec.direccion || '').toUpperCase()
          nf.departamento = (reniec.departamento || '').toUpperCase()
          nf.provincia = (reniec.provincia || '').toUpperCase()
          if (reniec.sexo) nf.sexo_id = mapearCatalogo(reniec.sexo, catalogos.sexo)
          if (reniec.estado_civil) nf.estado_civil_id = mapearCatalogo(reniec.estado_civil, catalogos.estado_civil)
          if (reniec.distrito && catalogos.distritos) {
            const dr = reniec.distrito.toUpperCase().trim()
            const match = catalogos.distritos.find(d => d.descripcion.toUpperCase().trim() === dr)
            if (match) nf.distrito_id = match.id.toString()
          }
          nf.banco_modo = ''
          setForm(nf)
          toast.success('✅ Datos encontrados')
        } else {
          setDatosEncontrados(false)
          toast.info('Datos no encontrados. Complete manualmente sus datos.')
        }
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Error al consultar DNI')
    } finally {
      setLoading(false)
    }
  }

  // ── Foto DNI ──
  const handleFotoCapturada = async (base64) => {
    setFotoProcesando(true)
    setFotoError('')
    try {
      const res = await procesarFotoDni(base64, form.dni, accessToken)
      setForm((p) => ({ ...p, foto_url: res.data.foto_url }))
      toast.success('Foto procesada correctamente')
    } catch (err) {
      const msg = err.response?.data?.error || 'Error al procesar foto'
      setFotoError(msg)
      toast.error(msg)
    } finally {
      setFotoProcesando(false)
    }
  }

  // ── Foto Banco ──
  const handleBancoSelect = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (file.size > 10 * 1024 * 1024) { toast.warning('Máximo 10MB'); return }
    const reader = new FileReader()
    reader.onload = (ev) => {
      setBancoPreviewing(ev.target.result)
      setBancoArchivoTipo(file.type || '')
      setBancoArchivoNombre(file.name || '')
      setErrores((p) => ({ ...p, foto_banco_url: null }))
    }
    reader.readAsDataURL(file)
    e.target.value = ''
  }

  const handleBancoSubir = async () => {
    if (!bancoPreviewing) return
    setBancoSubiendo(true)
    try {
      const res = await subirFotoBanco(bancoPreviewing, form.dni, accessToken)
      setForm((p) => ({ ...p, foto_banco_url: res.data.foto_banco_url }))
      limpiarCargaBancaria()
      toast.success('Imagen bancaria subida')
    } catch (err) {
      toast.error(err.response?.data?.error || 'Error al subir imagen')
    } finally {
      setBancoSubiendo(false)
    }
  }

  // ── Validaciones ──
  const validarCorreo = (correo) => {
    if (!correo) return 'Correo electrónico obligatorio'
    const c = correo.trim().toLowerCase()
    if (/\s/.test(c)) return 'No debe contener espacios'
    if (!c.includes('@')) return 'Debe contener @'
    const partes = c.split('@')
    if (partes.length !== 2) return 'Formato inválido'
    if (!partes[0]) return 'Falta nombre antes del @'
    const dominio = partes[1]
    if (!dominio.includes('.')) return 'Dominio incompleto (falta .com, .pe, etc.)'
    if (c.includes('..')) return 'No puede contener puntos consecutivos'
    if (partes[0].startsWith('.') || partes[0].endsWith('.')) return 'Nombre de correo inválido'
    if (dominio.startsWith('.') || dominio.endsWith('.')) return 'Dominio inválido'
    if (dominio.startsWith('-') || dominio.endsWith('-')) return 'Dominio inválido'
    const ext = dominio.split('.').pop()
    if (ext.length < 2) return 'Extensión de dominio inválida'
    if (!/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(c)) return 'Formato inválido'
    return null
  }

  const validarPaso = (p) => {
    const e = {}
    if (p === 0) {
      const esExtr = form.nacionalidad !== 'PERUANA'
      const len = esExtr ? 9 : 8
      if (!form.dni || form.dni.length !== len || !/^\d+$/.test(form.dni)) e.dni = `Debe tener ${len} dígitos numéricos`
      if (!dniValidado) e.dni = 'Debe validar el DNI primero'
      if (!form.apellido_paterno || form.apellido_paterno.trim().length < 2) e.apellido_paterno = 'Obligatorio'
      if (!form.apellido_materno || form.apellido_materno.trim().length < 2) e.apellido_materno = 'Obligatorio'
      if (!form.nombres || form.nombres.trim().length < 2) e.nombres = 'Obligatorio'
      if (!form.fecha_nacimiento) e.fecha_nacimiento = 'Obligatorio'
      else {
        const n = new Date(form.fecha_nacimiento + 'T00:00:00')
        if (n > new Date()) e.fecha_nacimiento = 'No puede ser futura'
        else if ((form.edad || 0) < 18) e.fecha_nacimiento = 'Debe ser mayor de 18 años'
      }
      if (!form.sexo_id) e.sexo_id = 'Obligatorio'
      if (!form.estado_civil_id) e.estado_civil_id = 'Obligatorio'
    }
    if (p === 1) {
      if (!form.direccion || !form.direccion.trim()) e.direccion = 'Obligatorio'
      else if (form.direccion.length > 50) e.direccion = 'Máximo 50 caracteres'
      if (!form.departamento || !form.departamento.trim()) e.departamento = 'Obligatorio'
      if (!form.provincia || !form.provincia.trim()) e.provincia = 'Obligatorio'
      if (!form.distrito_id) e.distrito_id = 'Obligatorio'
      if (!/^\d{9}$/.test(form.celular)) e.celular = '9 dígitos'
      if (form.celular_secundario && !/^\d{9}$/.test(form.celular_secundario)) e.celular_secundario = '9 dígitos'
      const errCorreo = validarCorreo(form.correo)
      if (errCorreo) e.correo = errCorreo
    }
    if (p === 2) {
      if (!form.talla_camisa_id) e.talla_camisa_id = 'Obligatorio'
      if (!form.talla_pantalon_id) e.talla_pantalon_id = 'Obligatorio'
      if (!form.talla_calzado_id) e.talla_calzado_id = 'Obligatorio'
      if (!form.grado_instruccion_id) e.grado_instruccion_id = 'Obligatorio'
      if (!form.pension_situacion) e.pension_situacion = 'Seleccione una opción'
      if (form.pension_situacion === 'PRIMER_TRABAJO' && !form.pension_tipo) e.pension_tipo = 'Seleccione ONP o AFP'
      if (!form.banco_modo) e.banco_modo = 'Seleccione una opción'
      if (form.banco_modo === 'CUENTA_PROPIA') {
        if (!form.banco_id) e.banco_id = 'Seleccione el banco'
        if (!form.foto_banco_url) e.foto_banco_url = 'Adjunte la imagen o PDF de la cuenta bancaria'
      }
    }
    if (p === 3) {
      if (!form.puesto || form.puesto.trim().length < 2) e.puesto = 'Obligatorio'
      if (!form.empresa || form.empresa.trim().length < 2) e.empresa = 'Obligatorio'
      if (!form.tiempo_trabajo || form.tiempo_trabajo.trim().length < 1) e.tiempo_trabajo = 'Obligatorio'
      if (!form.contacto_nombre || form.contacto_nombre.trim().length < 3) e.contacto_nombre = 'Mín. 3 caracteres'
      if (!form.contacto_parentesco) e.contacto_parentesco = 'Obligatorio'
      if (!/^\d{9}$/.test(form.contacto_celular)) e.contacto_celular = '9 dígitos'
    }
    setErrores(e)
    return Object.keys(e).length === 0
  }

  const avanzar = () => { if (validarPaso(paso)) setPaso((p) => Math.min(p + 1, PASOS.length - 1)) }
  const retroceder = () => setPaso((p) => Math.max(p - 1, 0))

  // ── Submit ──
  const handleSubmit = async () => {
    if (!validarPaso(paso)) return
    const fullName = `${form.apellido_paterno} ${form.apellido_materno}, ${form.nombres}`.toUpperCase()
    setEnviando(true)
    try {
      const seguridad = await buildSecurityPayload(modoEdicion ? 'update_postulante' : 'create_postulante')
      const dataToSend = {
        ...form,
        apellidos_nombres: fullName,
        access_token: accessToken,
        ...seguridad,
        ...(modoEdicion ? { edit_token: editToken } : {}),
      }
      let res
      if (modoEdicion && postulanteId) {
        res = await actualizarPostulante(postulanteId, dataToSend)
        toast.success('Datos actualizados')
      } else {
        res = await crearPostulante(dataToSend)
        toast.success('¡Registro exitoso!')
      }
      setRegistroExitoso(res.data.data)
      setEditToken('')
    } catch (err) {
      const msg = err.response?.data?.error || 'Error al guardar'
      const det = err.response?.data?.detalles
      toast.error(det ? det.join('. ') : msg)
    } finally {
      setEnviando(false)
    }
  }

  const handleDescargar = async () => {
    if (!registroExitoso?.constancia_token) {
      toast.info('La constancia solo está disponible justo después del registro o actualización.')
      return
    }
    try {
      const res = await descargarConstanciaPublica(registroExitoso.constancia_token)
      const blob = new Blob([res.data], { type: 'application/pdf' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = `ficha_${registroExitoso.dni}.pdf`
      document.body.appendChild(a); a.click(); a.remove()
      window.URL.revokeObjectURL(url)
    } catch { toast.error('Error al descargar la ficha') }
  }

  const handleNuevo = () => {
    setForm({ ...INITIAL_FORM }); setPaso(0); setBloqueado(false); setRegistroExitoso(null)
    setModoEdicion(false); setPostulanteId(null); setDniValidado(false)
    setEditToken(''); setAccessGranted(false); setAccessToken(''); setAccessMeta(null)
    setDatosEncontrados(false); setFotoError(''); setBancoPreviewing(null); setErrores({})
    setBancoArchivoTipo(''); setBancoArchivoNombre('')
    setSugerenciasCorreo([]); setMostrarSugerencias(false)
    setHoneypot(''); setFormStartedAt(Date.now())
  }

  // ── Helpers ──
  const renderSelect = (name, label, opciones, obl = true, locked = false) => (
    <div className="mb-3">
      <label className="form-label fw-semibold">{label} {obl && <span className="text-danger">*</span>}</label>
      <select className={`form-select ${errores[name] ? 'is-invalid' : ''}`}
        name={name} value={form[name]} onChange={handleChangeNoUpper}
        disabled={locked && !!form[name]}>
        <option value="">-- Seleccione --</option>
        {(opciones || []).map((o) => <option key={o.id} value={o.id}>{o.descripcion}</option>)}
      </select>
      {errores[name] && <div className="invalid-feedback">{errores[name]}</div>}
    </div>
  )

  const renderInput = (name, label, tipo = 'text', obl = true, props = {}) => (
    <div className="mb-3">
      <label className="form-label fw-semibold">{label} {obl && <span className="text-danger">*</span>}</label>
      <input type={tipo} className={`form-control ${errores[name] ? 'is-invalid' : ''}`}
        name={name} value={form[name] || ''} onChange={handleChange}
        style={{ textTransform: 'uppercase' }} {...props} />
      {errores[name] && <div className="invalid-feedback">{errores[name]}</div>}
    </div>
  )

  if (loading && !Object.keys(catalogos).length) return <Loading mensaje="Cargando formulario..." />

  // ── Bloqueado ──
  if (bloqueado && registroExitoso) {
    return (<><Navbar /><div className="container py-5"><div className="row justify-content-center"><div className="col-md-8 col-lg-6"><div className="card border-0 shadow-sm"><div className="card-body text-center p-5">
      <FiLock size={48} className="mb-3" style={{ color: '#1B2A4A' }} />
      <h4 style={{ color: '#1B2A4A' }}>Registro del día completado</h4>
      <p className="text-muted">DNI <strong>{registroExitoso.dni}</strong> — podrá actualizar mañana.</p>
      <div className="d-grid gap-2">
        {registroExitoso.constancia_token && (
          <button className="btn btn-lg text-white" style={{ backgroundColor: '#1B2A4A' }} onClick={handleDescargar}><FiDownload className="me-2" />Descargar Ficha</button>
        )}
        <button className="btn btn-outline-secondary" onClick={handleNuevo}>Nuevo Registro</button>
      </div></div></div></div></div></div></>)
  }

  // ── Éxito ──
  if (registroExitoso && !bloqueado) {
    return (<><Navbar /><div className="container py-5"><div className="row justify-content-center"><div className="col-md-8 col-lg-6"><div className="card border-0 shadow-sm"><div className="card-body text-center p-5">
      <FiCheckCircle size={56} className="text-success mb-3" />
      <h4 style={{ color: '#1B2A4A' }}>{modoEdicion ? '¡Datos Actualizados!' : '¡Registro Exitoso!'}</h4>
      <p className="text-muted mb-1"><strong>{registroExitoso.apellidos_nombres}</strong></p>
      <p className="text-muted mb-4">DNI: {registroExitoso.dni}</p>
      {registroExitoso.foto_url && (
        <img src={registroExitoso.foto_url} alt="Foto" className="rounded mb-3"
          style={{ width: 120, height: 150, objectFit: 'cover', border: '3px solid #1B2A4A' }} />
      )}
      <div className="d-grid gap-2">
        <button className="btn btn-lg text-white" style={{ backgroundColor: '#1B2A4A' }} onClick={handleDescargar} disabled={!registroExitoso.constancia_token}>
          <FiDownload className="me-2" />Descargar Ficha Completa (PDF)
        </button>
        <button className="btn btn-outline-secondary" onClick={handleNuevo}>Nuevo Registro</button>
      </div></div></div></div></div></div></>)
  }

  if (!accessGranted) {
    return (
      <>
        <Navbar />
        <div className="container py-5">
          <div className="row justify-content-center">
            <div className="col-md-8 col-lg-6">
              <div className="card border-0 shadow-sm">
                <div className="card-header py-3" style={{ backgroundColor: '#1B2A4A' }}>
                  <h5 className="mb-0 text-white">
                    <FiLock className="me-2" /> Validación de acceso
                  </h5>
                </div>
                <div className="card-body p-4 p-md-5">
                  <p className="text-muted mb-4">
                    Ingrese su DNI para verificar si su acceso al formulario ya fue habilitado por selección de personal.
                  </p>

                  <input
                    type="text"
                    name="website"
                    value={honeypot}
                    onChange={(e) => setHoneypot(e.target.value)}
                    autoComplete="off"
                    tabIndex={-1}
                    style={{ position: 'absolute', left: '-9999px', opacity: 0, pointerEvents: 'none' }}
                    aria-hidden="true"
                  />

                  <div className="mb-3">
                    <label className="form-label fw-semibold">DNI</label>
                    <input
                      type="text"
                      className="form-control form-control-lg"
                      value={form.dni}
                      onChange={(e) => {
                        const v = e.target.value.replace(/\D/g, '').slice(0, 9)
                        setForm((prev) => ({ ...prev, dni: v }))
                      }}
                      placeholder="Ingrese su DNI"
                      maxLength={9}
                    />
                  </div>

                  <div className="d-grid gap-2">
                    <button
                      className="btn btn-lg text-white"
                      style={{ backgroundColor: '#1B2A4A' }}
                      onClick={handleValidarAcceso}
                      disabled={validandoAcceso || !form.dni}
                    >
                      {validandoAcceso ? <span className="spinner-border spinner-border-sm me-2" /> : <FiSearch className="me-2" />}
                      Validar acceso
                    </button>
                  </div>

                  <div className="alert alert-light border mt-4 mb-0">
                    <small className="text-muted">
                      Si su DNI aún no figura habilitado o la fecha de convocatoria no está vigente, el formulario permanecerá cerrado.
                    </small>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </>
    )
  }

  // ══════════════════════════════════════
  // FORMULARIO PRINCIPAL - 5 PASOS
  // ══════════════════════════════════════
  return (<><Navbar />
    <div className="container py-4"><div className="row justify-content-center"><div className="col-lg-10 col-xl-9">

      {/* Progress */}
      <div className="mb-4">
        <div className="d-flex justify-content-between mb-2">
          {PASOS.map((p, i) => (
            <div key={i} className={`text-center flex-fill ${i <= paso ? 'fw-bold' : 'text-muted'}`}
              style={{ cursor: i < paso ? 'pointer' : 'default', fontSize: '0.8rem' }}
              onClick={() => i < paso && setPaso(i)}>
              <div className="rounded-circle mx-auto mb-1 d-flex align-items-center justify-content-center"
                style={{ width: 32, height: 32, backgroundColor: i <= paso ? '#1B2A4A' : '#e0e0e0',
                  color: i <= paso ? '#F5C518' : '#999', fontSize: 13, fontWeight: 'bold' }}>
                {i < paso ? '✓' : i + 1}
              </div>
              <small>{p.titulo}</small>
            </div>
          ))}
        </div>
        <div className="progress" style={{ height: 5 }}>
          <div className="progress-bar" style={{ width: `${((paso + 1) / PASOS.length) * 100}%`, backgroundColor: '#F5C518' }} />
        </div>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="card-header py-3" style={{ backgroundColor: '#1B2A4A' }}>
          <h5 className="mb-0 text-white">{PASOS[paso].icono} {PASOS[paso].titulo}
            {modoEdicion && <span className="badge bg-warning text-dark ms-2">Actualización</span>}
          </h5>
        </div>
        <div className="card-body p-4">
          {accessMeta && (
            <div className="alert alert-success py-2 d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-1">
              <div>
                <strong>Acceso habilitado.</strong> {accessMeta.nombre ? `Convocatoria: ${accessMeta.nombre}.` : ''}
              </div>
              {accessMeta.fecha_fin && (
                <small className="text-muted">
                  Vigente hasta {new Date(accessMeta.fecha_fin).toLocaleString('es-PE')}
                </small>
              )}
            </div>
          )}
          <input
            type="text"
            name="website"
            value={honeypot}
            onChange={(e) => setHoneypot(e.target.value)}
            autoComplete="off"
            tabIndex={-1}
            style={{ position: 'absolute', left: '-9999px', opacity: 0, pointerEvents: 'none' }}
            aria-hidden="true"
          />

          {/* ═══ PASO 1: Identificación ═══ */}
          {paso === 0 && (<>
            <div className="mb-3">
              <label className="form-label fw-semibold">Nacionalidad</label>
              <select className="form-select" name="nacionalidad" value={form.nacionalidad}
                disabled={accessGranted}
                onChange={(e) => { handleChangeNoUpper(e); setDniValidado(false); setDatosEncontrados(false)
                  setForm((p) => ({ ...p, dni: '', apellido_paterno: '', apellido_materno: '', nombres: '',
                    apellidos_nombres: '', fecha_nacimiento: '', sexo_id: '', estado_civil_id: '', edad: '' })) }}>
                <option value="PERUANA">Peruana</option>
                <option value="EXTRANJERA">Extranjera</option>
              </select>
            </div>

            <div className="mb-3">
              <label className="form-label fw-semibold">DNI <span className="text-danger">*</span>
                <small className="text-muted ms-2">({form.nacionalidad === 'PERUANA' ? '8' : '9'} dígitos)</small>
              </label>
              <div className="input-group">
                <input type="text"
                  className={`form-control ${errores.dni ? 'is-invalid' : ''} ${dniValidado ? 'is-valid' : ''}`}
                  value={form.dni}
                  onChange={(e) => {
                    const v = e.target.value.replace(/\D/g, '').slice(0, form.nacionalidad === 'PERUANA' ? 8 : 9)
                    setForm((p) => ({ ...p, dni: v })); setDniValidado(false); setDatosEncontrados(false)
                  }}
                  disabled={modoEdicion || accessGranted} maxLength={form.nacionalidad === 'PERUANA' ? 8 : 9} />
                <button className="btn text-white" style={{ backgroundColor: '#1B2A4A' }}
                  onClick={handleBuscarDni} disabled={!form.dni || modoEdicion}>
                  <FiSearch className="me-1" /> Validar
                </button>
                {errores.dni && <div className="invalid-feedback">{errores.dni}</div>}
              </div>
            </div>

            {dniValidado && datosEncontrados && (
              <div className="alert alert-success py-2 mb-3">
                <FiCheckCircle className="me-2" /><strong>Datos encontrados.</strong> Verifique que la información sea correcta.
              </div>
            )}
            {dniValidado && !datosEncontrados && !modoEdicion && (
              <div className="alert alert-warning py-2 mb-3">
                <FiAlertCircle className="me-2" /><strong>Datos no encontrados.</strong> Complete manualmente sus datos.
              </div>
            )}

            <div className="row">
              <div className="col-md-4">
                {renderInput('apellido_paterno', 'Apellido Paterno', 'text', true, {
                  readOnly: datosEncontrados && !modoEdicion, placeholder: 'APELLIDO PATERNO'
                })}
              </div>
              <div className="col-md-4">
                {renderInput('apellido_materno', 'Apellido Materno', 'text', true, {
                  readOnly: datosEncontrados && !modoEdicion, placeholder: 'APELLIDO MATERNO'
                })}
              </div>
              <div className="col-md-4">
                {renderInput('nombres', 'Nombres', 'text', true, {
                  readOnly: datosEncontrados && !modoEdicion, placeholder: 'NOMBRES'
                })}
              </div>
            </div>

            <div className="row">
              <div className="col-md-4">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Fecha de Nacimiento <span className="text-danger">*</span></label>
                  <input type="date" className={`form-control ${errores.fecha_nacimiento ? 'is-invalid' : ''}`}
                    name="fecha_nacimiento" value={form.fecha_nacimiento || ''}
                    onChange={handleChangeNoUpper}
                    readOnly={datosEncontrados && !modoEdicion}
                    max={new Date().toISOString().split('T')[0]} />
                  {errores.fecha_nacimiento && <div className="invalid-feedback">{errores.fecha_nacimiento}</div>}
                </div>
              </div>
              <div className="col-md-2">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Edad</label>
                  <input type="text" className="form-control bg-light text-center fw-bold" value={form.edad || ''} disabled />
                </div>
              </div>
              <div className="col-md-3">
                {renderSelect('sexo_id', 'Sexo', catalogos.sexo, true, datosEncontrados && !modoEdicion)}
              </div>
              <div className="col-md-3">
                {renderSelect('estado_civil_id', 'Estado Civil', catalogos.estado_civil, true, false)}
              </div>
            </div>
          </>)}

          {/* ═══ PASO 2: Datos Personales ═══ */}
          {paso === 1 && (<>
            <div className="mb-3">
              <label className="form-label fw-semibold">Dirección <span className="text-danger">*</span></label>
              {datosEncontrados && (
                <small className="text-muted d-block mb-1">Si no es tu dirección actual, puedes actualizarla.</small>
              )}
              <input type="text" className={`form-control ${errores.direccion ? 'is-invalid' : ''}`}
                name="direccion" value={form.direccion || ''} onChange={handleChange}
                maxLength={50} style={{ textTransform: 'uppercase' }} placeholder="INGRESE SU DIRECCIÓN ACTUAL" />
              <small className="text-muted">{(form.direccion || '').length}/50 caracteres</small>
              {errores.direccion && <div className="invalid-feedback">{errores.direccion}</div>}
            </div>

            <div className="row">
              <div className="col-md-4">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Departamento <span className="text-danger">*</span></label>
                  <input type="text" className={`form-control ${errores.departamento ? 'is-invalid' : ''}`}
                    name="departamento" value={form.departamento || ''} onChange={handleChange}
                    style={{ textTransform: 'uppercase' }} placeholder="DEPARTAMENTO" />
                  {errores.departamento && <div className="invalid-feedback">{errores.departamento}</div>}
                </div>
              </div>
              <div className="col-md-4">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Provincia <span className="text-danger">*</span></label>
                  <input type="text" className={`form-control ${errores.provincia ? 'is-invalid' : ''}`}
                    name="provincia" value={form.provincia || ''} onChange={handleChange}
                    style={{ textTransform: 'uppercase' }} placeholder="PROVINCIA" />
                  {errores.provincia && <div className="invalid-feedback">{errores.provincia}</div>}
                </div>
              </div>
              <div className="col-md-4">
                {renderSelect('distrito_id', 'Distrito', catalogos.distritos)}
              </div>
            </div>

            <div className="row">
              <div className="col-md-4">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Celular <span className="text-danger">*</span></label>
                  <input type="tel" className={`form-control ${errores.celular ? 'is-invalid' : ''}`}
                    value={form.celular || ''} placeholder="987654321" maxLength={9}
                    onChange={(e) => { const v = e.target.value.replace(/\D/g, '').slice(0, 9); setForm((p) => ({ ...p, celular: v })) }} />
                  {errores.celular && <div className="invalid-feedback">{errores.celular}</div>}
                </div>
              </div>
              <div className="col-md-4">
                <div className="mb-3">
                  <label className="form-label fw-semibold">Celular Secundario</label>
                  <input type="tel" className={`form-control ${errores.celular_secundario ? 'is-invalid' : ''}`}
                    value={form.celular_secundario || ''} placeholder="Opcional" maxLength={9}
                    onChange={(e) => { const v = e.target.value.replace(/\D/g, '').slice(0, 9); setForm((p) => ({ ...p, celular_secundario: v })) }} />
                  {errores.celular_secundario && <div className="invalid-feedback">{errores.celular_secundario}</div>}
                </div>
              </div>
              <div className="col-md-4">
                <div className="mb-3 position-relative">
                  <label className="form-label fw-semibold">Correo Electrónico <span className="text-danger">*</span></label>
                  <input type="email" ref={correoRef}
                    className={`form-control ${errores.correo ? 'is-invalid' : ''}`}
                    value={form.correo || ''} onChange={handleCorreoChange}
                    onBlur={() => setTimeout(() => setMostrarSugerencias(false), 200)}
                    onFocus={() => { if (form.correo?.includes('@') && !form.correo?.includes('.')) setMostrarSugerencias(true) }}
                    placeholder="ejemplo@gmail.com"
                    autoComplete="off" />
                  {errores.correo && <div className="invalid-feedback">{errores.correo}</div>}
                  {/* Sugerencias de dominio */}
                  {mostrarSugerencias && sugerenciasCorreo.length > 0 && (
                    <div className="position-absolute w-100 bg-white border rounded shadow-sm" style={{ zIndex: 10, top: '100%', maxHeight: 180, overflowY: 'auto' }}>
                      {sugerenciasCorreo.map((sug, i) => (
                        <div key={i} className="px-3 py-2 cursor-pointer"
                          style={{ cursor: 'pointer', fontSize: '0.9rem' }}
                          onMouseDown={(e) => { e.preventDefault(); seleccionarCorreo(sug) }}>
                          {sug}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>)}

          {/* ═══ PASO 3: Formación y Previsión ═══ */}
          {paso === 2 && (<>
            {/* Tallas */}
            <div className="border rounded-3 p-4 mb-4" style={{ backgroundColor: '#F8FAFC' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>👔 Tallas de Uniforme</h6>
              <div className="row">
                <div className="col-md-4">{renderSelect('talla_camisa_id', 'Camisa', catalogos.tallas_camisa, true)}</div>
                <div className="col-md-4">{renderSelect('talla_pantalon_id', 'Pantalón', catalogos.tallas_pantalon, true)}</div>
                <div className="col-md-4">{renderSelect('talla_calzado_id', 'Calzado', catalogos.tallas_calzado, true)}</div>
              </div>
            </div>

            {/* Grado Instrucción */}
            <div className="border rounded-3 p-4 mb-4" style={{ backgroundColor: '#FFF7ED' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>🎓 Grado de Instrucción</h6>
              {renderSelect('grado_instruccion_id', 'Grado de Instrucción', catalogos.grados_instruccion, true)}
            </div>

            {/* Sistema Pensionario */}
            <div className="border rounded-3 p-4 mb-4" style={{ backgroundColor: '#EFF6FF' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>🏛️ Sistema Pensionario</h6>
              <div className="mb-3">
                <label className="form-label fw-semibold">Situación <span className="text-danger">*</span></label>
                <div className="d-flex gap-3 flex-wrap">
                  <div className={`border rounded-3 p-3 flex-fill text-center ${form.pension_situacion === 'AFILIADO' ? 'border-primary bg-primary bg-opacity-10' : ''}`}
                    style={{ cursor: 'pointer', minWidth: 160 }}
                    onClick={() => { setForm((p) => ({ ...p, pension_situacion: 'AFILIADO', pension_tipo: '' })); setErrores((p) => ({ ...p, pension_situacion: null, pension_tipo: null })) }}>
                    <input type="radio" className="form-check-input me-2" checked={form.pension_situacion === 'AFILIADO'} readOnly />
                    <span className="fw-semibold">Ya estoy afiliado</span>
                  </div>
                  <div className={`border rounded-3 p-3 flex-fill text-center ${form.pension_situacion === 'PRIMER_TRABAJO' ? 'border-primary bg-primary bg-opacity-10' : ''}`}
                    style={{ cursor: 'pointer', minWidth: 160 }}
                    onClick={() => { setForm((p) => ({ ...p, pension_situacion: 'PRIMER_TRABAJO', pension_tipo: '' })); setErrores((p) => ({ ...p, pension_situacion: null, pension_tipo: null })) }}>
                    <input type="radio" className="form-check-input me-2" checked={form.pension_situacion === 'PRIMER_TRABAJO'} readOnly />
                    <span className="fw-semibold">Es mi primer trabajo en planilla</span>
                  </div>
                </div>
                {errores.pension_situacion && <small className="text-danger">{errores.pension_situacion}</small>}
              </div>

              {form.pension_situacion === 'PRIMER_TRABAJO' && (
                <div className="mt-3">
                  <label className="form-label fw-semibold">Autorizo afiliarme a: <span className="text-danger">*</span></label>
                  <small className="text-muted d-block mb-2">Aplica SOLO para primer trabajo en planilla.</small>
                  <div className="d-flex gap-3">
                    <div className={`border rounded-3 p-3 flex-fill text-center ${form.pension_tipo === 'ONP' ? 'border-success bg-success bg-opacity-10' : ''}`}
                      style={{ cursor: 'pointer' }}
                      onClick={() => { setForm((p) => ({ ...p, pension_tipo: 'ONP' })); setErrores((p) => ({ ...p, pension_tipo: null })) }}>
                      <input type="radio" className="form-check-input me-2" checked={form.pension_tipo === 'ONP'} readOnly />
                      <span className="fw-semibold">Sistema Nacional de Pensiones<br/><small className="text-muted">ONP</small></span>
                    </div>
                    <div className={`border rounded-3 p-3 flex-fill text-center ${form.pension_tipo === 'AFP' ? 'border-success bg-success bg-opacity-10' : ''}`}
                      style={{ cursor: 'pointer' }}
                      onClick={() => { setForm((p) => ({ ...p, pension_tipo: 'AFP' })); setErrores((p) => ({ ...p, pension_tipo: null })) }}>
                      <input type="radio" className="form-check-input me-2" checked={form.pension_tipo === 'AFP'} readOnly />
                      <span className="fw-semibold">Sistema Privado de Pensiones<br/><small className="text-muted">AFP</small></span>
                    </div>
                  </div>
                  {errores.pension_tipo && <small className="text-danger">{errores.pension_tipo}</small>}
                </div>
              )}
            </div>

            {/* Banco + Foto bancaria */}
            <div className="border rounded-3 p-4" style={{ backgroundColor: '#F0FDF4' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>🏦 Cuenta Bancaria</h6>
              <div className="alert alert-info py-2 mb-3">
                <small>
                  <strong>Apertura de cuenta:</strong> si el trabajador ya tiene cuenta en BCP o Interbank, el banco nos puede adjuntar esa misma cuenta.
                  Si <strong>no desea apertura</strong>, seleccione el banco donde ya tiene cuenta y adjunte la imagen o PDF en el campo inferior.
                </small>
              </div>

              <div className="row g-3 mb-3">
                {[
                  { key: 'APERTURA_BCP', title: 'APERTURA DE CUENTA BCP', subtitle: 'Sin adjuntar cuenta bancaria' },
                  { key: 'APERTURA_INTERBANK', title: 'APERTURA DE CUENTA INTERBANK', subtitle: 'Sin adjuntar cuenta bancaria' },
                  { key: 'CUENTA_PROPIA', title: 'YA TENGO CUENTA / NO QUIERO APERTURA', subtitle: 'Adjunta imagen o PDF de tu cuenta' },
                ].map(op => (
                  <div className="col-md-4" key={op.key}>
                    <div
                      className={`border rounded-3 p-3 h-100 ${form.banco_modo === op.key ? 'border-success bg-success bg-opacity-10' : ''}`}
                      style={{ cursor: 'pointer' }}
                      onClick={() => seleccionarModoBanco(op.key)}
                    >
                      <div className="d-flex align-items-start gap-2">
                        <input type="radio" className="form-check-input mt-1" checked={form.banco_modo === op.key} readOnly />
                        <div>
                          <div className="fw-semibold">{op.title}</div>
                          <small className="text-muted">{op.subtitle}</small>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              {errores.banco_modo && <small className="text-danger d-block mb-3">{errores.banco_modo}</small>}

              {form.banco_modo === 'CUENTA_PROPIA' && (
                <>
                  {renderSelect('banco_id', 'Banco donde adjuntará su cuenta', catalogos.bancos, true)}

                  <label className="form-label fw-semibold mt-2">Imagen o PDF de Cuenta Bancaria <span className="text-danger">*</span></label>
                  <p className="text-muted mb-2"><small>Puede subir una captura, foto o PDF de la cuenta bancaria.</small></p>
                  {errores.foto_banco_url && <small className="text-danger d-block mb-2">{errores.foto_banco_url}</small>}
                  {form.foto_banco_url ? (
                    <div className="text-center">
                      {esPdfBanco(form.foto_banco_url) ? (
                        <div className="rounded border p-3 mb-2 bg-white d-inline-block">
                          <FiFileText size={36} className="mb-2" style={{ color: '#1B2A4A' }} />
                          <div><small className="fw-semibold">PDF cargado correctamente</small></div>
                        </div>
                      ) : (
                        <img src={form.foto_banco_url} alt="Cuenta bancaria" className="rounded border mb-2"
                          style={{ maxWidth: 280, maxHeight: 180 }} />
                      )}
                      <div><span className="badge bg-success"><FiCheckCircle className="me-1" /> Archivo subido</span></div>
                      <button className="btn btn-sm btn-outline-secondary mt-2"
                        onClick={() => { setForm((p) => ({ ...p, foto_banco_url: '' })); limpiarCargaBancaria() }}>
                        Cambiar archivo
                      </button>
                    </div>
                  ) : bancoPreviewing ? (
                    <div className="text-center">
                      {esPdfBanco(bancoPreviewing) ? (
                        <div className="rounded border p-3 mb-2 bg-white d-inline-block">
                          <FiFileText size={36} className="mb-2" style={{ color: '#1B2A4A' }} />
                          <div><small className="fw-semibold">{bancoArchivoNombre || 'PDF seleccionado'}</small></div>
                        </div>
                      ) : (
                        <img src={bancoPreviewing} alt="Preview" className="rounded border mb-2"
                          style={{ maxWidth: 280, maxHeight: 180 }} />
                      )}
                      <div className="d-flex justify-content-center gap-2">
                        <button className="btn btn-sm text-white" style={{ backgroundColor: '#1B2A4A' }}
                          onClick={handleBancoSubir} disabled={bancoSubiendo}>
                          {bancoSubiendo ? <><span className="spinner-border spinner-border-sm me-1" />Subiendo...</>
                            : <><FiUpload className="me-1" />Confirmar y Subir</>}
                        </button>
                        <button className="btn btn-sm btn-outline-secondary" onClick={limpiarCargaBancaria}>Cancelar</button>
                      </div>
                    </div>
                  ) : (
                    <div className="text-center py-2">
                      <button className="btn btn-outline-secondary"
                        onClick={() => { guardarEstado(); bancoInputRef.current?.click() }}>
                        <FiUpload className="me-1" /> Cargar Cuenta Bancaria
                      </button>
                      <input ref={bancoInputRef} type="file" accept="image/*,.pdf,application/pdf" className="d-none" onChange={handleBancoSelect} />
                    </div>
                  )}
                </>
              )}

              {(form.banco_modo === 'APERTURA_BCP' || form.banco_modo === 'APERTURA_INTERBANK') && (
                <div className="alert alert-success py-2 mb-0 mt-2">
                  <small>No es necesario adjuntar imagen de cuenta bancaria cuando elige apertura de cuenta.</small>
                </div>
              )}
            </div>
          </>)}

          {/* ═══ PASO 4: Experiencia + Contacto ═══ */}
          {paso === 3 && (<>
            <div className="border rounded-3 p-4 mb-4" style={{ backgroundColor: '#FFFBEB' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>💼 Experiencia Laboral</h6>
              <div className="alert alert-warning py-2 mb-3">
                <FiAlertCircle className="me-2" /><small>Todos los campos son <strong>obligatorios</strong>.</small>
              </div>
              <div className="row">
                <div className="col-md-4">{renderInput('puesto', 'Último Puesto', 'text', true, { placeholder: 'OPERARIO, ALMACENERO...' })}</div>
                <div className="col-md-4">{renderInput('empresa', 'Empresa', 'text', true, { placeholder: 'NOMBRE DE LA EMPRESA' })}</div>
                <div className="col-md-4">{renderInput('tiempo_trabajo', 'Tiempo Trabajado', 'text', true, { placeholder: 'EJ: 2 AÑOS, 6 MESES' })}</div>
              </div>
            </div>

            <div className="border rounded-3 p-4" style={{ backgroundColor: '#EFF6FF' }}>
              <h6 className="mb-3 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>📞 Contacto de Emergencia</h6>
              {renderInput('contacto_nombre', 'Nombre Completo', 'text', true, { placeholder: 'APELLIDOS Y NOMBRES' })}
              <div className="row">
                <div className="col-md-6">
                  <div className="mb-3">
                    <label className="form-label fw-semibold">Parentesco <span className="text-danger">*</span></label>
                    <select className={`form-select ${errores.contacto_parentesco ? 'is-invalid' : ''}`}
                      name="contacto_parentesco" value={form.contacto_parentesco} onChange={handleChangeNoUpper}>
                      <option value="">-- Seleccione --</option>
                      <option value="PADRE">Padre</option><option value="MADRE">Madre</option>
                      <option value="ESPOSO(A)">Esposo(a)</option><option value="HERMANO(A)">Hermano(a)</option>
                      <option value="HIJO(A)">Hijo(a)</option><option value="OTRO">Otro</option>
                    </select>
                    {errores.contacto_parentesco && <div className="invalid-feedback">{errores.contacto_parentesco}</div>}
                  </div>
                </div>
                <div className="col-md-6">
                  <div className="mb-3">
                    <label className="form-label fw-semibold">Celular <span className="text-danger">*</span></label>
                    <input type="tel" className={`form-control ${errores.contacto_celular ? 'is-invalid' : ''}`}
                      value={form.contacto_celular || ''} placeholder="987654321" maxLength={9}
                      onChange={(e) => { const v = e.target.value.replace(/\D/g, '').slice(0, 9); setForm((p) => ({ ...p, contacto_celular: v })) }} />
                    {errores.contacto_celular && <div className="invalid-feedback">{errores.contacto_celular}</div>}
                  </div>
                </div>
              </div>
            </div>
          </>)}

          {/* ═══ PASO 5: Foto del Postulante ═══ */}
          {paso === 4 && (<>
            <div className="border rounded-3 p-4" style={{ backgroundColor: '#F0FDF4' }}>
              <h6 className="mb-2 pb-2 border-bottom" style={{ color: '#1B2A4A' }}>📸 Foto del Postulante</h6>
              <div className="alert alert-info py-2 mb-3">
                <small>
                  <strong>Antes de tomar la foto:</strong><br/>
                  • Quítese los <strong>lentes</strong><br/>
                  • Retírese el <strong>tapaboca</strong><br/>
                  • El <strong>rostro debe estar completamente descubierto</strong><br/>
                  • Mire <strong>directamente a la cámara</strong>, sin inclinar la cabeza
                </small>
              </div>
              <CameraCapture
                onCapture={handleFotoCapturada}
                procesando={fotoProcesando}
                error={fotoError}
                fotoUrl={form.foto_url}
                onBeforeCapture={guardarEstado}
                onClear={() => setForm((p) => ({ ...p, foto_url: '' }))}
              />
            </div>
          </>)}

        </div>

        {/* Botones */}
        <div className="card-footer bg-white d-flex justify-content-between py-3">
          <button className="btn btn-outline-secondary" onClick={retroceder} disabled={paso === 0}>← Anterior</button>
          {paso < PASOS.length - 1 ? (
            <button className="btn text-white" style={{ backgroundColor: '#1B2A4A' }} onClick={avanzar}>Siguiente →</button>
          ) : (
            <button className="btn text-dark fw-bold" style={{ backgroundColor: '#F5C518' }}
              onClick={handleSubmit} disabled={enviando}>
              {enviando ? <><span className="spinner-border spinner-border-sm me-2" />Guardando...</>
                : <><FiSave className="me-2" />{modoEdicion ? 'Actualizar' : 'Registrar'}</>}
            </button>
          )}
        </div>
      </div>
    </div></div></div></>)
}
