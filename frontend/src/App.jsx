import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ToastContainer } from 'react-toastify'
import PublicForm from './routes/PublicForm.jsx'
import AdminLogin from './routes/AdminLogin.jsx'
import AdminDashboard from './routes/AdminDashboard.jsx'
import Catalogos from './routes/Catalogos.jsx'

/**
 * Protege rutas que requieren autenticación admin.
 */
function ProtectedRoute({ children }) {
  let token = null
  try {
    token = localStorage.getItem('token')
  } catch {
    token = null
  }
  if (!token) return <Navigate to="/admin/login" replace />
  return children
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <ToastContainer
        position="top-right"
        autoClose={4000}
        hideProgressBar={false}
        newestOnTop
        closeOnClick
        rtl={false}
        pauseOnFocusLoss
        draggable
        pauseOnHover
        theme="colored"
      />
      <Routes>
        {/* Ruta pública - Formulario de autorregistro */}
        <Route path="/" element={<PublicForm />} />

        {/* Rutas admin */}
        <Route path="/admin/login" element={<AdminLogin />} />
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/catalogos"
          element={
            <ProtectedRoute>
              <Catalogos />
            </ProtectedRoute>
          }
        />

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
