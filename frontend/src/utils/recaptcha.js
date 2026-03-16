const SITE_KEY = import.meta.env.VITE_RECAPTCHA_SITE_KEY || ''

let loaderPromise = null

export function recaptchaEnabled() {
  return Boolean(SITE_KEY)
}

function loadScript() {
  if (!recaptchaEnabled()) return Promise.resolve(null)
  if (typeof window === 'undefined') return Promise.resolve(null)
  if (window.grecaptcha) return Promise.resolve(window.grecaptcha)
  if (loaderPromise) return loaderPromise

  loaderPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector('script[data-recaptcha-v3="true"]')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.grecaptcha))
      existing.addEventListener('error', reject)
      return
    }

    const script = document.createElement('script')
    script.src = `https://www.google.com/recaptcha/api.js?render=${encodeURIComponent(SITE_KEY)}`
    script.async = true
    script.defer = true
    script.dataset.recaptchaV3 = 'true'
    script.onload = () => resolve(window.grecaptcha)
    script.onerror = reject
    document.head.appendChild(script)
  })

  return loaderPromise
}

export async function getRecaptchaToken(action) {
  if (!recaptchaEnabled()) return ''
  const grecaptcha = await loadScript()
  if (!grecaptcha) return ''

  return new Promise((resolve, reject) => {
    grecaptcha.ready(() => {
      grecaptcha.execute(SITE_KEY, { action }).then(resolve).catch(reject)
    })
  })
}
