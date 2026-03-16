import React, { useState, useEffect } from 'react'
import { toast } from 'react-toastify'
import { FiPlus, FiEdit2, FiTrash2, FiSave, FiX, FiList } from 'react-icons/fi'
import Navbar from '../components/Navbar.jsx'
import Loading from '../components/Loading.jsx'
import { listarCatalogo, crearItemCatalogo, editarItemCatalogo, eliminarItemCatalogo } from '../api.js'

const CATALOGOS_DISPONIBLES = [
  { key: 'distritos', label: 'Distritos' },
  { key: 'estado_civil', label: 'Estado Civil' },
  { key: 'sexo', label: 'Sexo' },
  { key: 'tallas_camisa', label: 'Tallas Camisa' },
  { key: 'tallas_pantalon', label: 'Tallas Pantalón' },
  { key: 'tallas_calzado', label: 'Tallas Calzado' },
  { key: 'grados_instruccion', label: 'Grados de Instrucción' },
  { key: 'sistemas_pensionarios', label: 'Sistemas Pensionarios' },
  { key: 'bancos', label: 'Bancos' },
]

export default function Catalogos() {
  const [catalogoActivo, setCatalogoActivo] = useState('distritos')
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)
  const [editandoId, setEditandoId] = useState(null)
  const [editDesc, setEditDesc] = useState('')
  const [nuevaDesc, setNuevaDesc] = useState('')
  const [agregando, setAgregando] = useState(false)

  const cargarCatalogo = async (nombre) => {
    setLoading(true)
    try {
      const res = await listarCatalogo(nombre)
      setItems(res.data.data)
    } catch {
      toast.error('Error al cargar catálogo')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    cargarCatalogo(catalogoActivo)
    setEditandoId(null)
    setAgregando(false)
  }, [catalogoActivo])

  const handleAgregar = async () => {
    if (!nuevaDesc.trim()) {
      toast.warning('La descripción es obligatoria')
      return
    }
    try {
      await crearItemCatalogo(catalogoActivo, { descripcion: nuevaDesc.trim() })
      toast.success('Item agregado')
      setNuevaDesc('')
      setAgregando(false)
      cargarCatalogo(catalogoActivo)
    } catch {
      toast.error('Error al agregar')
    }
  }

  const handleGuardarEdicion = async (id) => {
    if (!editDesc.trim()) return
    try {
      await editarItemCatalogo(catalogoActivo, id, { descripcion: editDesc.trim() })
      toast.success('Item actualizado')
      setEditandoId(null)
      cargarCatalogo(catalogoActivo)
    } catch {
      toast.error('Error al actualizar')
    }
  }

  const handleToggleActivo = async (item) => {
    try {
      await editarItemCatalogo(catalogoActivo, item.id, { activo: !item.activo })
      toast.success(item.activo ? 'Item desactivado' : 'Item activado')
      cargarCatalogo(catalogoActivo)
    } catch {
      toast.error('Error al cambiar estado')
    }
  }

  const labelActivo = CATALOGOS_DISPONIBLES.find((c) => c.key === catalogoActivo)?.label || ''

  return (
    <>
      <Navbar isAdmin />
      <div className="container-fluid px-4 py-4">
        <div className="row">
          {/* Sidebar de catálogos */}
          <div className="col-md-3 mb-4">
            <div className="card border-0 shadow-sm">
              <div className="card-header py-3" style={{ backgroundColor: '#1B2A4A' }}>
                <h6 className="mb-0 text-white">
                  <FiList className="me-2" /> Catálogos
                </h6>
              </div>
              <div className="list-group list-group-flush">
                {CATALOGOS_DISPONIBLES.map((cat) => (
                  <button
                    key={cat.key}
                    className={`list-group-item list-group-item-action ${catalogoActivo === cat.key ? 'active' : ''}`}
                    style={catalogoActivo === cat.key ? { backgroundColor: '#1B2A4A', borderColor: '#1B2A4A' } : {}}
                    onClick={() => setCatalogoActivo(cat.key)}
                  >
                    {cat.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Contenido */}
          <div className="col-md-9">
            <div className="card border-0 shadow-sm">
              <div className="card-header d-flex justify-content-between align-items-center py-3" style={{ backgroundColor: '#1B2A4A' }}>
                <h5 className="mb-0 text-white">{labelActivo}</h5>
                <button
                  className="btn btn-sm text-dark fw-bold"
                  style={{ backgroundColor: '#F5C518' }}
                  onClick={() => { setAgregando(true); setNuevaDesc('') }}
                >
                  <FiPlus className="me-1" /> Agregar
                </button>
              </div>
              <div className="card-body p-0">
                {loading ? (
                  <Loading mensaje="Cargando..." />
                ) : (
                  <table className="table table-hover mb-0">
                    <thead className="table-light">
                      <tr className="small">
                        <th style={{ width: 60 }}>ID</th>
                        <th>Descripción</th>
                        <th style={{ width: 80 }} className="text-center">Orden</th>
                        <th style={{ width: 90 }} className="text-center">Estado</th>
                        <th style={{ width: 120 }} className="text-center">Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      {/* Fila para agregar */}
                      {agregando && (
                        <tr>
                          <td className="text-muted small">Nuevo</td>
                          <td>
                            <input
                              className="form-control form-control-sm"
                              value={nuevaDesc}
                              onChange={(e) => setNuevaDesc(e.target.value)}
                              placeholder="Descripción del nuevo item"
                              autoFocus
                              onKeyDown={(e) => e.key === 'Enter' && handleAgregar()}
                            />
                          </td>
                          <td />
                          <td />
                          <td className="text-center">
                            <button className="btn btn-sm btn-success me-1" onClick={handleAgregar}>
                              <FiSave size={14} />
                            </button>
                            <button className="btn btn-sm btn-outline-secondary" onClick={() => setAgregando(false)}>
                              <FiX size={14} />
                            </button>
                          </td>
                        </tr>
                      )}
                      {items.map((item) => (
                        <tr key={item.id} className={!item.activo ? 'text-muted' : ''}>
                          <td className="small">{item.id}</td>
                          <td>
                            {editandoId === item.id ? (
                              <input
                                className="form-control form-control-sm"
                                value={editDesc}
                                onChange={(e) => setEditDesc(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleGuardarEdicion(item.id)}
                                autoFocus
                              />
                            ) : (
                              <span className={!item.activo ? 'text-decoration-line-through' : ''}>
                                {item.descripcion}
                              </span>
                            )}
                          </td>
                          <td className="text-center small">{item.orden}</td>
                          <td className="text-center">
                            <span
                              className={`badge ${item.activo ? 'bg-success' : 'bg-secondary'}`}
                              style={{ cursor: 'pointer' }}
                              onClick={() => handleToggleActivo(item)}
                            >
                              {item.activo ? 'Activo' : 'Inactivo'}
                            </span>
                          </td>
                          <td className="text-center">
                            {editandoId === item.id ? (
                              <>
                                <button className="btn btn-sm btn-success me-1" onClick={() => handleGuardarEdicion(item.id)}>
                                  <FiSave size={14} />
                                </button>
                                <button className="btn btn-sm btn-outline-secondary" onClick={() => setEditandoId(null)}>
                                  <FiX size={14} />
                                </button>
                              </>
                            ) : (
                              <button
                                className="btn btn-sm btn-outline-primary"
                                onClick={() => { setEditandoId(item.id); setEditDesc(item.descripcion) }}
                              >
                                <FiEdit2 size={14} />
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                      {items.length === 0 && !agregando && (
                        <tr>
                          <td colSpan="5" className="text-center py-4 text-muted">
                            No hay items en este catálogo
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
