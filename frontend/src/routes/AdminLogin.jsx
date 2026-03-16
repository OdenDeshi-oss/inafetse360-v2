import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'react-toastify'
import { login } from '../api.js'
import { FiLock, FiUser } from 'react-icons/fi'

export default function AdminLogin() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!username.trim() || !password.trim()) {
      toast.warning('Ingrese usuario y contraseña')
      return
    }
    setLoading(true)
    try {
      const res = await login(username.trim(), password.trim())
      localStorage.setItem('token', res.data.token)
      localStorage.setItem('usuario', JSON.stringify(res.data.usuario || {}))
      toast.success(`Bienvenido, ${res.data.usuario?.nombre || 'Admin'}`)
      navigate('/admin/dashboard')
    } catch (err) {
      const msg = err.response?.data?.error || 'Error de autenticación'
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center"
      style={{ backgroundColor: '#1B2A4A' }}>
      <div className="card border-0 shadow-lg" style={{ width: 400, maxWidth: '90vw' }}>
        <div className="card-body p-5">
          <div className="text-center mb-4">
            <div className="rounded-circle mx-auto mb-3 d-flex align-items-center justify-content-center"
              style={{ width: 64, height: 64, backgroundColor: '#F5C518' }}>
              <FiLock size={28} color="#1B2A4A" />
            </div>
            <h4 style={{ color: '#1B2A4A' }}>INAFETSE 360</h4>
            <p className="text-muted">Panel Administrativo</p>
          </div>
          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label fw-semibold">Usuario</label>
              <div className="input-group">
                <span className="input-group-text"><FiUser /></span>
                <input type="text" className="form-control" placeholder="admin"
                  value={username} onChange={e => setUsername(e.target.value)} autoFocus />
              </div>
            </div>
            <div className="mb-4">
              <label className="form-label fw-semibold">Contraseña</label>
              <div className="input-group">
                <span className="input-group-text"><FiLock /></span>
                <input type="password" className="form-control" placeholder="••••••••"
                  value={password} onChange={e => setPassword(e.target.value)} />
              </div>
            </div>
            <button type="submit" className="btn w-100 text-white fw-bold"
              style={{ backgroundColor: '#1B2A4A' }} disabled={loading}>
              {loading ? <span className="spinner-border spinner-border-sm me-2" /> : null}
              Ingresar
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
