import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import {
  FiCalendar,
  FiCheck,
  FiCopy,
  FiEdit2,
  FiEye,
  FiFilter,
  FiLock,
  FiPlus,
  FiRefreshCw,
  FiTrash2,
  FiUsers,
} from 'react-icons/fi'

import {
  agregarDnisAccesoFormulario,
  actualizarAccesoFormulario,
  crearAccesoFormulario,
  eliminarDniAccesoFormulario,
  listarAccesosFormulario,
  obtenerAccesoFormulario,
} from '../../api.js'

const NAVY = '#1B2A4A'
const GOLD = '#F5C518'

const EMPTY_FORM = {
  nombre: '',
  descripcion: '',
  fecha_inicio: '',
  fecha_fin: '',
  activo: true,
  dnis_text: '',
}

function formatDateTimeInput(value) {
  if (!value) return ''
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return ''
  const year = parsed.getFullYear()
  const month = String(parsed.getMonth() + 1).padStart(2, '0')
  const day = String(parsed.getDate()).padStart(2, '0')
  const hours = String(parsed.getHours()).padStart(2, '0')
  const minutes = String(parsed.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day}T${hours}:${minutes}`
}

function formatDateTimeDisplay(value) {
  if (!value) return '—'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return parsed.toLocaleString('es-PE', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function buildFormFromConvocatoria(convocatoria) {
  return {
    nombre: convocatoria?.nombre || '',
    descripcion: convocatoria?.descripcion || '',
    fecha_inicio: formatDateTimeInput(convocatoria?.fecha_inicio),
    fecha_fin: formatDateTimeInput(convocatoria?.fecha_fin),
    activo: convocatoria?.activo !== false,
    dnis_text: '',
  }
}

function estadoBadge(estado) {
  const config = {
    ACTIVA: { className: 'bg-success', label: 'Activa' },
    PROGRAMADA: { className: 'bg-primary', label: 'Programada' },
    VENCIDA: { className: 'bg-secondary', label: 'Vencida' },
    INACTIVA: { className: 'bg-dark', label: 'Inactiva' },
    PENDIENTE: { className: 'bg-warning text-dark', label: 'Pendiente' },
    EN_PROCESO: { className: 'bg-info text-dark', label: 'En proceso' },
    COMPLETADO: { className: 'bg-success', label: 'Completado' },
  }
  const meta = config[String(estado || '').toUpperCase()] || {
    className: 'bg-light text-dark border',
    label: estado || '—',
  }
  return <span className={`badge ${meta.className}`}>{meta.label}</span>
}

function resumenDesdeCampanas(campanas) {
  return campanas.reduce((acc, item) => {
    acc.total += 1
    acc.dnis += Number(item?.resumen?.total || 0)
    const estado = String(item.estado || '').toUpperCase()
    if (estado === 'ACTIVA') acc.activas += 1
    if (estado === 'PROGRAMADA') acc.programadas += 1
    if (estado === 'VENCIDA') acc.vencidas += 1
    return acc
  }, { total: 0, activas: 0, programadas: 0, vencidas: 0, dnis: 0 })
}

function cargaResumen(carga = {}) {
  const parts = []
  if (carga.agregados) parts.push(`${carga.agregados} agregados`)
  if (carga.reactivados) parts.push(`${carga.reactivados} reactivados`)
  if (carga.sin_cambios) parts.push(`${carga.sin_cambios} ya existentes`)
  if (carga.duplicados) parts.push(`${carga.duplicados} duplicados ignorados`)
  if (carga.invalidos) parts.push(`${carga.invalidos} inválidos`)
  return parts.join(' · ')
}

export default function AccesosTab() {
  const [campanas, setCampanas] = useState([])
  const [loadingLista, setLoadingLista] = useState(true)
  const [loadingDetalle, setLoadingDetalle] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [agregandoDnis, setAgregandoDnis] = useState(false)
  const [eliminandoId, setEliminandoId] = useState(null)
  const [selectedId, setSelectedId] = useState(null)
  const [detalle, setDetalle] = useState(null)
  const [filtros, setFiltros] = useState({ fecha_desde: '', fecha_hasta: '', estado: '' })
  const [form, setForm] = useState(EMPTY_FORM)
  const [nuevosDnis, setNuevosDnis] = useState('')

  const resumen = useMemo(() => resumenDesdeCampanas(campanas), [campanas])
  const shareLink = typeof window !== 'undefined' ? `${window.location.origin}/` : '/'

  const cargarCampanas = useCallback(async (filtrosActuales = filtros) => {
    setLoadingLista(true)
    try {
      const res = await listarAccesosFormulario(filtrosActuales)
      setCampanas(res.data?.data || [])
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudieron cargar las convocatorias')
    } finally {
      setLoadingLista(false)
    }
  }, [filtros])

  const cargarDetalle = useCallback(async (id, { syncForm = false } = {}) => {
    if (!id) return
    setLoadingDetalle(true)
    try {
      const res = await obtenerAccesoFormulario(id)
      const item = res.data?.data || null
      setSelectedId(id)
      setDetalle(item)
      if (syncForm && item) setForm(buildFormFromConvocatoria(item))
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo cargar la convocatoria')
    } finally {
      setLoadingDetalle(false)
    }
  }, [])

  useEffect(() => {
    cargarCampanas()
  }, [])

  const resetForm = () => {
    setSelectedId(null)
    setDetalle(null)
    setForm(EMPTY_FORM)
    setNuevosDnis('')
  }

  const handleGuardar = async () => {
    const payload = {
      nombre: form.nombre.trim(),
      descripcion: form.descripcion.trim(),
      fecha_inicio: form.fecha_inicio,
      fecha_fin: form.fecha_fin,
      activo: form.activo,
    }

    if (!payload.nombre) return toast.warning('Ingrese un nombre para la convocatoria')
    if (!payload.fecha_inicio || !payload.fecha_fin) return toast.warning('Defina la vigencia de inicio y fin')
    if (!selectedId && !form.dnis_text.trim()) {
      return toast.warning('Pegue al menos un DNI para crear la convocatoria')
    }

    setGuardando(true)
    try {
      let res
      if (selectedId) {
        res = await actualizarAccesoFormulario(selectedId, payload)
        toast.success('Convocatoria actualizada')
      } else {
        res = await crearAccesoFormulario({
          ...payload,
          dnis_text: form.dnis_text,
        })
        toast.success('Convocatoria creada')
      }

      if (res.data?.carga) {
        const resumenCarga = cargaResumen(res.data.carga)
        if (resumenCarga) toast.info(resumenCarga)
      }
      if (Array.isArray(res.data?.invalid_lines) && res.data.invalid_lines.length > 0) {
        toast.warning(`Se omitieron ${res.data.invalid_lines.length} línea(s) inválidas`)
      }

      const saved = res.data?.data
      await cargarCampanas()
      if (saved?.id) {
        await cargarDetalle(saved.id, { syncForm: true })
      } else if (selectedId) {
        await cargarDetalle(selectedId, { syncForm: true })
      }

      if (!selectedId) {
        setForm(buildFormFromConvocatoria(saved))
      }
    } catch (err) {
      const detalles = err.response?.data?.detalles
      toast.error(Array.isArray(detalles) && detalles.length > 0
        ? detalles[0]
        : (err.response?.data?.error || 'No se pudo guardar la convocatoria'))
    } finally {
      setGuardando(false)
    }
  }

  const handleAgregarDnis = async () => {
    if (!selectedId || !nuevosDnis.trim()) {
      return toast.warning('Pegue uno o más DNIs para agregarlos')
    }

    setAgregandoDnis(true)
    try {
      const res = await agregarDnisAccesoFormulario(selectedId, nuevosDnis)
      toast.success('DNIs incorporados')
      if (res.data?.carga) {
        const resumenCarga = cargaResumen(res.data.carga)
        if (resumenCarga) toast.info(resumenCarga)
      }
      if (Array.isArray(res.data?.invalid_lines) && res.data.invalid_lines.length > 0) {
        toast.warning(`Se omitieron ${res.data.invalid_lines.length} línea(s) inválidas`)
      }
      setNuevosDnis('')
      setDetalle(res.data?.data || detalle)
      await cargarCampanas()
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudieron agregar los DNIs')
    } finally {
      setAgregandoDnis(false)
    }
  }

  const handleEliminarRegistro = async (registro) => {
    if (!selectedId || !registro?.id) return
    if (!window.confirm(`¿Retirar el DNI ${registro.dni} de esta convocatoria?`)) return

    setEliminandoId(registro.id)
    try {
      await eliminarDniAccesoFormulario(selectedId, registro.id)
      toast.success(`DNI ${registro.dni} retirado`)
      await Promise.all([
        cargarCampanas(),
        cargarDetalle(selectedId),
      ])
    } catch (err) {
      toast.error(err.response?.data?.error || 'No se pudo retirar el DNI')
    } finally {
      setEliminandoId(null)
    }
  }

  const handleCopiarLink = async () => {
    try {
      await navigator.clipboard.writeText(shareLink)
      toast.success('Link copiado')
    } catch {
      toast.info(shareLink)
    }
  }

  return (
    <>
      <div className="row g-3 mb-3">
        {[
          { label: 'Convocatorias', value: resumen.total, color: NAVY, icon: FiCalendar },
          { label: 'Activas', value: resumen.activas, color: '#2E7D32', icon: FiLock },
          { label: 'Programadas', value: resumen.programadas, color: '#1565C0', icon: FiCalendar },
          { label: 'DNIs cargados', value: resumen.dnis, color: '#E65100', icon: FiUsers },
        ].map((item) => (
          <div className="col-6 col-lg-3" key={item.label}>
            <div className="card border-0 shadow-sm h-100">
              <div className="card-body d-flex align-items-center gap-3 py-3">
                <div
                  className="rounded-circle d-flex align-items-center justify-content-center"
                  style={{ width: 44, height: 44, backgroundColor: item.color, flexShrink: 0 }}
                >
                  <item.icon color="#fff" size={20} />
                </div>
                <div>
                  <div className="fw-bold fs-4" style={{ color: item.color }}>{item.value}</div>
                  <small className="text-muted">{item.label}</small>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="card border-0 shadow-sm mb-3">
        <div className="card-body py-3">
          <div className="row g-2 align-items-end">
            <div className="col-6 col-md-3">
              <label className="form-label mb-1"><small>Desde</small></label>
              <input
                type="date"
                className="form-control form-control-sm"
                value={filtros.fecha_desde}
                onChange={(e) => setFiltros((prev) => ({ ...prev, fecha_desde: e.target.value }))}
              />
            </div>
            <div className="col-6 col-md-3">
              <label className="form-label mb-1"><small>Hasta</small></label>
              <input
                type="date"
                className="form-control form-control-sm"
                value={filtros.fecha_hasta}
                onChange={(e) => setFiltros((prev) => ({ ...prev, fecha_hasta: e.target.value }))}
              />
            </div>
            <div className="col-md-3">
              <label className="form-label mb-1"><small>Estado</small></label>
              <select
                className="form-select form-select-sm"
                value={filtros.estado}
                onChange={(e) => setFiltros((prev) => ({ ...prev, estado: e.target.value }))}
              >
                <option value="">Todos</option>
                <option value="ACTIVA">Activa</option>
                <option value="PROGRAMADA">Programada</option>
                <option value="VENCIDA">Vencida</option>
                <option value="INACTIVA">Inactiva</option>
              </select>
            </div>
            <div className="col-md-auto">
              <button className="btn btn-sm text-white me-1" style={{ backgroundColor: NAVY }} onClick={() => cargarCampanas()}>
                <FiFilter size={14} className="me-1" /> Filtrar
              </button>
              <button className="btn btn-sm btn-outline-secondary" onClick={() => {
                const next = { fecha_desde: '', fecha_hasta: '', estado: '' }
                setFiltros(next)
                cargarCampanas(next)
              }}>
                Limpiar
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="row g-3">
        <div className="col-xl-5">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
              <span className="fw-bold" style={{ fontSize: 14 }}>
                {selectedId ? 'Editar convocatoria' : 'Nueva convocatoria'}
              </span>
              <button className="btn btn-sm" style={{ backgroundColor: GOLD, color: NAVY }} onClick={resetForm}>
                <FiPlus size={14} className="me-1" /> Nueva
              </button>
            </div>
            <div className="card-body">
              <div className="mb-3">
                <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>Nombre</label>
                <input
                  className="form-control"
                  value={form.nombre}
                  onChange={(e) => setForm((prev) => ({ ...prev, nombre: e.target.value }))}
                  placeholder="Ej. Grupo 7 - Turno mañana"
                />
              </div>
              <div className="mb-3">
                <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>Descripción</label>
                <textarea
                  className="form-control"
                  rows={2}
                  value={form.descripcion}
                  onChange={(e) => setForm((prev) => ({ ...prev, descripcion: e.target.value }))}
                  placeholder="Referencia interna, sede o recruiter"
                />
              </div>
              <div className="row g-3 mb-3">
                <div className="col-md-6">
                  <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>Inicio</label>
                  <input
                    type="datetime-local"
                    className="form-control"
                    value={form.fecha_inicio}
                    onChange={(e) => setForm((prev) => ({ ...prev, fecha_inicio: e.target.value }))}
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>Fin</label>
                  <input
                    type="datetime-local"
                    className="form-control"
                    value={form.fecha_fin}
                    onChange={(e) => setForm((prev) => ({ ...prev, fecha_fin: e.target.value }))}
                  />
                </div>
              </div>
              <div className="form-check form-switch mb-3">
                <input
                  className="form-check-input"
                  type="checkbox"
                  checked={form.activo}
                  onChange={(e) => setForm((prev) => ({ ...prev, activo: e.target.checked }))}
                  id="convocatoria-activa"
                />
                <label className="form-check-label" htmlFor="convocatoria-activa">Convocatoria activa</label>
              </div>

              {!selectedId && (
                <div className="mb-3">
                  <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>
                    DNIs autorizados
                  </label>
                  <textarea
                    className="form-control"
                    rows={7}
                    value={form.dnis_text}
                    onChange={(e) => setForm((prev) => ({ ...prev, dnis_text: e.target.value }))}
                    placeholder={'Pegue un DNI por línea\n76399554\n09340640'}
                  />
                  <small className="text-muted">
                    Puede pegar líneas con nombre, comas o saltos. El sistema extraerá el DNI válido.
                  </small>
                </div>
              )}

              <div className="d-flex gap-2">
                <button className="btn text-white" style={{ backgroundColor: NAVY }} onClick={handleGuardar} disabled={guardando}>
                  {guardando ? <span className="spinner-border spinner-border-sm me-1" /> : <FiCheck className="me-1" />}
                  {selectedId ? 'Guardar cambios' : 'Crear convocatoria'}
                </button>
                <button className="btn btn-outline-secondary" onClick={resetForm} disabled={guardando}>
                  Cancelar
                </button>
              </div>

              <div className="alert alert-light border py-2 mt-3 mb-0" style={{ fontSize: 12 }}>
                Comparte el mismo link público con los postulantes. Solo podrán avanzar si su DNI está cargado y la vigencia sigue activa.
              </div>
            </div>
          </div>
        </div>

        <div className="col-xl-7">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
              <span className="fw-bold" style={{ fontSize: 14 }}>Convocatorias creadas</span>
              <button className="btn btn-sm" style={{ backgroundColor: GOLD, color: NAVY }} onClick={() => cargarCampanas()}>
                <FiRefreshCw size={14} />
              </button>
            </div>
            <div className="card-body">
              <div className="input-group mb-3">
                <input className="form-control" value={shareLink} readOnly />
                <button className="btn btn-outline-primary" onClick={handleCopiarLink}>
                  <FiCopy className="me-1" /> Copiar link
                </button>
              </div>

              <div className="table-responsive">
                <table className="table table-hover align-middle" style={{ fontSize: 13 }}>
                  <thead className="table-light">
                    <tr>
                      <th>Convocatoria</th>
                      <th>Vigencia</th>
                      <th>Estado</th>
                      <th>DNIs</th>
                      <th>Acc.</th>
                    </tr>
                  </thead>
                  <tbody>
                    {loadingLista ? (
                      <tr>
                        <td colSpan={5} className="text-center py-4">
                          <div className="spinner-border spinner-border-sm me-2" />
                          Cargando...
                        </td>
                      </tr>
                    ) : campanas.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="text-center py-4 text-muted">
                          No hay convocatorias cargadas todavía.
                        </td>
                      </tr>
                    ) : campanas.map((item) => (
                      <tr key={item.id} style={selectedId === item.id ? { backgroundColor: '#FFF8E1' } : {}}>
                        <td>
                          <div className="fw-semibold">{item.nombre}</div>
                          <small className="text-muted">{item.descripcion || 'Sin descripción'}</small>
                        </td>
                        <td>
                          <small>{formatDateTimeDisplay(item.fecha_inicio)}</small>
                          <small className="d-block text-muted">hasta {formatDateTimeDisplay(item.fecha_fin)}</small>
                        </td>
                        <td>{estadoBadge(item.estado)}</td>
                        <td>
                          <small className="text-muted">
                            {item?.resumen?.total || 0} total
                            <span className="d-block">
                              {item?.resumen?.pendientes || 0} pendientes · {item?.resumen?.completados || 0} completos
                            </span>
                          </small>
                        </td>
                        <td>
                          <div className="d-flex gap-1">
                            <button className="btn btn-sm btn-outline-primary p-1" onClick={() => cargarDetalle(item.id)}>
                              <FiEye size={14} />
                            </button>
                            <button className="btn btn-sm btn-outline-secondary p-1" onClick={() => {
                              setSelectedId(item.id)
                              setDetalle(null)
                              setForm(buildFormFromConvocatoria(item))
                              cargarDetalle(item.id)
                            }}>
                              <FiEdit2 size={14} />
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

      <div className="card border-0 shadow-sm mt-3">
        <div className="card-header py-2 d-flex justify-content-between align-items-center" style={{ backgroundColor: NAVY, color: '#fff' }}>
          <span className="fw-bold" style={{ fontSize: 14 }}>
            {detalle ? `Detalle de convocatoria #${detalle.id}` : 'Detalle de convocatoria'}
          </span>
          {detalle && (
            <div className="d-flex align-items-center gap-2">
              {estadoBadge(detalle.estado)}
              <small className="text-white-50">{detalle.nombre}</small>
            </div>
          )}
        </div>
        <div className="card-body">
          {loadingDetalle ? (
            <div className="text-center py-4">
              <div className="spinner-border spinner-border-sm me-2" />
              Cargando detalle...
            </div>
          ) : !detalle ? (
            <div className="text-center py-4 text-muted">
              Selecciona una convocatoria para ver los DNIs cargados, su avance y agregar nuevos accesos.
            </div>
          ) : (
            <>
              <div className="row g-3 mb-3">
                <div className="col-md-4">
                  <div className="border rounded p-3 h-100">
                    <div className="fw-semibold mb-1" style={{ color: NAVY }}>Vigencia</div>
                    <div>{formatDateTimeDisplay(detalle.fecha_inicio)}</div>
                    <small className="text-muted d-block">Hasta {formatDateTimeDisplay(detalle.fecha_fin)}</small>
                  </div>
                </div>
                <div className="col-md-4">
                  <div className="border rounded p-3 h-100">
                    <div className="fw-semibold mb-1" style={{ color: NAVY }}>Resumen</div>
                    <small className="text-muted d-block">{detalle?.resumen?.total || 0} DNIs cargados</small>
                    <small className="text-muted d-block">{detalle?.resumen?.pendientes || 0} pendientes</small>
                    <small className="text-muted d-block">{detalle?.resumen?.en_proceso || 0} en proceso</small>
                    <small className="text-muted d-block">{detalle?.resumen?.completados || 0} completados</small>
                  </div>
                </div>
                <div className="col-md-4">
                  <div className="border rounded p-3 h-100">
                    <div className="fw-semibold mb-1" style={{ color: NAVY }}>Link a compartir</div>
                    <div className="small text-break">{shareLink}</div>
                    <button className="btn btn-sm btn-outline-primary mt-2" onClick={handleCopiarLink}>
                      <FiCopy className="me-1" /> Copiar
                    </button>
                  </div>
                </div>
              </div>

              <div className="row g-3 mb-3">
                <div className="col-lg-6">
                  <label className="form-label fw-semibold mb-1" style={{ color: NAVY, fontSize: 13 }}>Agregar más DNIs</label>
                  <textarea
                    className="form-control"
                    rows={5}
                    value={nuevosDnis}
                    onChange={(e) => setNuevosDnis(e.target.value)}
                    placeholder={'Pegue más DNIs aquí\n76399554\n09340640'}
                  />
                  <div className="d-flex gap-2 mt-2">
                    <button className="btn btn-sm text-white" style={{ backgroundColor: NAVY }} onClick={handleAgregarDnis} disabled={agregandoDnis}>
                      {agregandoDnis ? <span className="spinner-border spinner-border-sm me-1" /> : <FiPlus className="me-1" />}
                      Agregar DNIs
                    </button>
                  </div>
                </div>
                <div className="col-lg-6">
                  <div className="alert alert-light border h-100 mb-0" style={{ fontSize: 13 }}>
                    <div className="fw-semibold mb-2" style={{ color: NAVY }}>Cómo funciona el acceso</div>
                    <div className="text-muted">
                      El postulante entra al mismo link público, escribe su DNI y solo podrá continuar si está dentro de esta convocatoria y en la fecha vigente.
                    </div>
                    <div className="text-muted mt-2">
                      Cuando entra al formulario, el estado pasa a “En proceso”. Cuando termina de enviar sus datos, pasa a “Completado”.
                    </div>
                  </div>
                </div>
              </div>

              <div className="table-responsive">
                <table className="table table-hover align-middle" style={{ fontSize: 13 }}>
                  <thead className="table-light">
                    <tr>
                      <th>DNI</th>
                      <th>Referencia</th>
                      <th>Estado</th>
                      <th>Primer acceso</th>
                      <th>Último acceso</th>
                      <th>Completado</th>
                      <th>Acc.</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(detalle.registros || []).length === 0 ? (
                      <tr>
                        <td colSpan={7} className="text-center py-4 text-muted">No hay DNIs cargados para esta convocatoria.</td>
                      </tr>
                    ) : (detalle.registros || []).map((registro) => (
                      <tr key={registro.id}>
                        <td className="fw-semibold">{registro.dni}</td>
                        <td>{registro.nombre_referencia || '—'}</td>
                        <td>{estadoBadge(registro.estado)}</td>
                        <td><small>{formatDateTimeDisplay(registro.primer_acceso)}</small></td>
                        <td><small>{formatDateTimeDisplay(registro.ultimo_acceso)}</small></td>
                        <td><small>{formatDateTimeDisplay(registro.fecha_completado)}</small></td>
                        <td>
                          <button
                            className="btn btn-sm btn-outline-danger p-1"
                            onClick={() => handleEliminarRegistro(registro)}
                            disabled={eliminandoId === registro.id}
                            title="Retirar DNI"
                          >
                            {eliminandoId === registro.id ? (
                              <span className="spinner-border spinner-border-sm" />
                            ) : (
                              <FiTrash2 size={14} />
                            )}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    </>
  )
}
