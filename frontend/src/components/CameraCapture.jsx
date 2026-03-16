import React, { useRef, useState, useCallback, useEffect } from 'react'
import { FiCamera, FiRefreshCw, FiCheck, FiX, FiAlertCircle, FiUpload } from 'react-icons/fi'

export default function CameraCapture({ onCapture, procesando, error, fotoUrl, onBeforeCapture, onClear }) {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const fileInputRef = useRef(null)
  const streamRef = useRef(null)
  const [cameraOn, setCameraOn] = useState(false)
  const [captured, setCaptured] = useState(null)
  const [cameraError, setCameraError] = useState('')
  const [videoReady, setVideoReady] = useState(false)
  const [soportaWebcam, setSoportaWebcam] = useState(false)

  useEffect(() => {
    const tiene = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)
    const esSeguro = window.isSecureContext || window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    setSoportaWebcam(tiene && esSeguro)
  }, [])

  const detenerCamara = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    if (videoRef.current) videoRef.current.srcObject = null
    setCameraOn(false)
    setVideoReady(false)
  }, [])

  useEffect(() => {
    return () => detenerCamara()
  }, [detenerCamara])

  const iniciarWebcam = useCallback(async () => {
    setCameraError('')
    setCaptured(null)
    setVideoReady(false)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        videoRef.current.onloadedmetadata = () => {
          videoRef.current.play()
            .then(() => { setVideoReady(true); setCameraOn(true) })
            .catch(() => { setCameraError('Error al reproducir video.'); detenerCamara() })
        }
      }
    } catch (err) {
      if (err.name === 'NotAllowedError') setCameraError('Permiso de cámara denegado.')
      else if (err.name === 'NotFoundError') setCameraError('No se encontró cámara.')
      else if (err.name === 'NotReadableError') setCameraError('Cámara en uso por otra app.')
      else setCameraError(`Error: ${err.message}`)
    }
  }, [detenerCamara])

  const capturarWebcam = () => {
    if (!videoRef.current || !canvasRef.current) return
    const video = videoRef.current
    const canvas = canvasRef.current
    if (video.videoWidth === 0) { setCameraError('Video no listo.'); return }
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d')
    ctx.translate(canvas.width, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(video, 0, 0)
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    const base64 = canvas.toDataURL('image/jpeg', 0.9)
    setCaptured(base64)
    detenerCamara()
    if (onCapture) onCapture(base64)
  }

  // Abrir selector de archivos / cámara nativa
  const abrirSelectorFoto = () => {
    setCameraError('')
    // Guardar estado del formulario antes de abrir cámara nativa
    if (onBeforeCapture) onBeforeCapture()
    setTimeout(() => {
      fileInputRef.current?.click()
    }, 100)
  }

  const procesarArchivo = (file) => {
    if (!file) return
    if (file.size > 10 * 1024 * 1024) {
      setCameraError('La imagen no debe superar 10MB')
      return
    }

    const reader = new FileReader()
    reader.onload = (ev) => {
      const img = new Image()
      img.onload = () => {
        const MAX = 800
        let w = img.width, h = img.height
        if (w > MAX || h > MAX) {
          const r = Math.min(MAX / w, MAX / h)
          w = Math.round(w * r)
          h = Math.round(h * r)
        }
        const c = document.createElement('canvas')
        c.width = w; c.height = h
        c.getContext('2d').drawImage(img, 0, 0, w, h)
        const base64 = c.toDataURL('image/jpeg', 0.85)
        setCaptured(base64)
        if (onCapture) onCapture(base64)
      }
      img.onerror = () => setCameraError('No se pudo leer la imagen.')
      img.src = ev.target.result
    }
    reader.onerror = () => setCameraError('Error al leer el archivo.')
    reader.readAsDataURL(file)
  }

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    procesarArchivo(file)
    e.target.value = ''
  }

  const reintentar = () => {
    setCaptured(null)
    setCameraError('')
    if (onClear) onClear()
  }

  // ── Ya tiene foto guardada ──
  if (fotoUrl) {
    return (
      <div className="text-center">
        <img src={fotoUrl} alt="Foto" className="rounded border"
          style={{ width: 180, height: 225, objectFit: 'cover' }} />
        <div className="mt-2">
          <span className="badge bg-success"><FiCheck className="me-1" /> Foto guardada</span>
        </div>
        <div className="mt-2">
          <button className="btn btn-sm btn-outline-secondary" onClick={reintentar}>
            <FiRefreshCw className="me-1" /> Tomar otra foto
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="camera-capture">
      {cameraError && (
        <div className="alert alert-danger py-2"><FiAlertCircle className="me-2" /><small>{cameraError}</small></div>
      )}
      {error && (
        <div className="alert alert-warning py-2"><FiAlertCircle className="me-2" /><small>{error}</small></div>
      )}
      {procesando && (
        <div className="text-center py-4">
          <div className="spinner-border text-primary mb-2" />
          <p className="text-muted mb-0">Procesando foto...</p>
          <small className="text-muted">Validando rostro y removiendo fondo</small>
        </div>
      )}

      {/* Preview de captura */}
      {captured && !procesando && (
        <div className="text-center">
          <img src={captured} alt="Captura" className="rounded border mb-2"
            style={{ maxWidth: 280, maxHeight: 350 }} />
          <div>
            <button className="btn btn-outline-secondary btn-sm" onClick={reintentar}>
              <FiRefreshCw className="me-1" /> Reintentar
            </button>
          </div>
        </div>
      )}

      {/* Webcam en vivo (solo PC) */}
      <div style={{ display: (cameraOn && !captured && !procesando) ? 'block' : 'none' }}>
        <div className="text-center">
          <div className="position-relative d-inline-block" style={{ maxWidth: 400 }}>
            <video ref={videoRef} autoPlay playsInline muted
              className="rounded border w-100"
              style={{ transform: 'scaleX(-1)', backgroundColor: '#000' }} />
            {videoReady && (
              <svg className="position-absolute top-0 start-0 w-100 h-100"
                viewBox="0 0 400 300" style={{ pointerEvents: 'none' }}>
                <ellipse cx="200" cy="135" rx="80" ry="105"
                  fill="none" stroke="#F5C518" strokeWidth="2.5" strokeDasharray="8,6" />
                <text x="200" y="268" textAnchor="middle" fill="#F5C518" fontSize="13" fontWeight="bold">
                  Centre su rostro en el óvalo
                </text>
              </svg>
            )}
          </div>
          <div className="mt-3">
            <button className="btn text-white me-2" style={{ backgroundColor: '#1B2A4A' }}
              onClick={capturarWebcam} disabled={!videoReady}>
              <FiCamera className="me-1" /> Capturar
            </button>
            <button className="btn btn-outline-secondary" onClick={detenerCamara}>
              <FiX className="me-1" /> Cancelar
            </button>
          </div>
        </div>
      </div>

      {/* Input oculto - acepta cámara o galería */}
      <input ref={fileInputRef} type="file" accept="image/*" capture="user"
        className="d-none" onChange={handleFileChange} />

      {/* Botones de acción */}
      {!cameraOn && !captured && !procesando && (
        <div className="text-center py-3">
          {soportaWebcam ? (
            <div className="d-flex justify-content-center gap-2 flex-wrap">
              <button className="btn text-white" style={{ backgroundColor: '#1B2A4A' }}
                onClick={iniciarWebcam}>
                <FiCamera className="me-2" /> Abrir Cámara Web
              </button>
              <button className="btn btn-outline-secondary"
                onClick={abrirSelectorFoto}>
                <FiUpload className="me-2" /> Subir Foto
              </button>
            </div>
          ) : (
            <div>
              <button className="btn btn-lg text-white mb-2" style={{ backgroundColor: '#1B2A4A' }}
                onClick={abrirSelectorFoto}>
                <FiCamera className="me-2" /> Tomar Foto
              </button>
              <small className="text-muted d-block mt-1">Se abrirá la cámara de su dispositivo</small>
            </div>
          )}
        </div>
      )}

      <canvas ref={canvasRef} style={{ display: 'none' }} />
    </div>
  )
}