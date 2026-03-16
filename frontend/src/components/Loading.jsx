import React from 'react'

/**
 * Spinner de carga reutilizable.
 */
export default function Loading({ mensaje = 'Cargando...' }) {
  return (
    <div className="d-flex flex-column align-items-center justify-content-center py-5">
      <div
        className="spinner-border"
        style={{ color: '#1B2A4A', width: '3rem', height: '3rem' }}
        role="status"
      >
        <span className="visually-hidden">Cargando...</span>
      </div>
      <p className="mt-3 text-muted">{mensaje}</p>
    </div>
  )
}
