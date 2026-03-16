import React from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { FiLogOut, FiGrid, FiList, FiHome } from 'react-icons/fi'

/**
 * Barra de navegación.
 * Se adapta según contexto público/admin.
 */
export default function Navbar({ isAdmin = false }) {
  const navigate = useNavigate()
  const location = useLocation()

  const adminName = (() => {
    try {
      const raw = localStorage.getItem('usuario')
      const parsed = raw ? JSON.parse(raw) : {}
      return parsed?.nombre_completo || parsed?.nombre || 'Admin'
    } catch {
      return 'Admin'
    }
  })()

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('usuario')
    navigate('/admin/login')
  }

  const isActive = (path) => location.pathname === path ? 'active' : ''

  if (!isAdmin) {
    return (
      <nav className="navbar navbar-dark" style={{ backgroundColor: '#1B2A4A' }}>
        <div className="container">
          <span className="navbar-brand fw-bold">
            <FiHome className="me-2" />
            Autorregistro de Postulante
          </span>
        </div>
      </nav>
    )
  }

  return (
    <nav className="navbar navbar-expand-lg navbar-dark" style={{ backgroundColor: '#1B2A4A' }}>
      <div className="container-fluid">
        <Link className="navbar-brand fw-bold" to="/admin/dashboard">
          <FiGrid className="me-2" />
          Panel Administrativo
        </Link>
        <button
          className="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#adminNav"
        >
          <span className="navbar-toggler-icon"></span>
        </button>
        <div className="collapse navbar-collapse" id="adminNav">
          <ul className="navbar-nav me-auto">
            <li className="nav-item">
              <Link className={`nav-link ${isActive('/admin/dashboard')}`} to="/admin/dashboard">
                <FiGrid className="me-1" /> Dashboard
              </Link>
            </li>
            <li className="nav-item">
              <Link className={`nav-link ${isActive('/admin/catalogos')}`} to="/admin/catalogos">
                <FiList className="me-1" /> Catálogos
              </Link>
            </li>
          </ul>
          <div className="d-flex align-items-center">
            <span className="text-light me-3 small">{adminName}</span>
            <button className="btn btn-outline-warning btn-sm" onClick={handleLogout}>
              <FiLogOut className="me-1" /> Salir
            </button>
          </div>
        </div>
      </div>
    </nav>
  )
}
