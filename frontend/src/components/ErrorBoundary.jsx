import React from 'react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || 'Ocurrio un error inesperado al cargar la aplicacion.',
    }
  }

  componentDidCatch(error, errorInfo) {
    console.error('Frontend runtime error:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-vh-100 d-flex align-items-center justify-content-center bg-light px-3">
          <div className="card border-0 shadow-sm" style={{ maxWidth: 720, width: '100%' }}>
            <div className="card-body p-4 p-md-5">
              <h1 className="h4 mb-3" style={{ color: '#1B2A4A' }}>
                No se pudo cargar la pantalla
              </h1>
              <p className="text-muted mb-2">
                La aplicacion encontro un error de ejecucion. Ya evitamos la pantalla en blanco
                para que pueda ver este mensaje.
              </p>
              <p className="text-muted mb-4">
                Intente recargar la pagina. Si el problema continua, revise la consola del
                navegador para ver el error exacto.
              </p>
              <div className="alert alert-warning mb-0">
                <strong>Detalle:</strong> {this.state.message}
              </div>
            </div>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
