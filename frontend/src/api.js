/* کلاینت API — توکن JWT در localStorage؛ در توسعه با پروکسی vite و در تولید هم‌مبدأ با FastAPI */
const TOKEN_KEY = 'keshtyar_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined })
  let data = null
  try { data = await res.json() } catch { /* پاسخ خالی */ }
  if (!res.ok) {
    const d = data?.detail
    const err = new Error(typeof d === 'object' && d ? d.message : (d || `خطای ${res.status}`))
    err.status = res.status
    if (typeof d === 'object' && d) err.detail = d
    throw err
  }
  return data
}

export const api = {
  get: (p) => request(p),
  post: (p, body) => request(p, { method: 'POST', body }),
  put: (p, body) => request(p, { method: 'PUT', body }),
  del: (p) => request(p, { method: 'DELETE' }),
}
