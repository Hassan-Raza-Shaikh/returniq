const API_BASE = ''

export function getToken() {
  return localStorage.getItem('returniq_token')
}

export function setAuth(token, user) {
  localStorage.setItem('returniq_token', token)
  localStorage.setItem('returniq_user', JSON.stringify(user))
}

export function clearAuth() {
  localStorage.removeItem('returniq_token')
  localStorage.removeItem('returniq_user')
}

export function getStoredUser() {
  const raw = localStorage.getItem('returniq_user')
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

async function request(path, options = {}) {
  const token = getToken()
  const headers = { ...(options.headers || {}) }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    clearAuth()
    window.dispatchEvent(new Event('returniq:unauthorized'))
  }
  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = { detail: text }
  }
  if (!res.ok) {
    throw new Error(data?.detail || `Request failed (${res.status})`)
  }
  return data
}

export const api = {
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => request('/auth/me'),
  listStaff: () => request('/auth/staff'),

  interpretComplaint: (message_text, channel = 'whatsapp') =>
    request('/complaints/interpret', {
      method: 'POST',
      body: JSON.stringify({ message_text, channel }),
    }),

  searchOrders: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return request(`/orders?${qs.toString()}`)
  },
  getOrder: (id) => request(`/orders/${id}`),

  listCases: (filters = {}) => {
    const qs = new URLSearchParams()
    Object.entries(filters).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return request(`/cases?${qs.toString()}`)
  },
  createCase: (payload) =>
    request('/cases', { method: 'POST', body: JSON.stringify(payload) }),
  getCase: (id) => request(`/cases/${id}`),
  matchOrder: (caseId, payload) =>
    request(`/cases/${caseId}/match-order`, { method: 'POST', body: JSON.stringify(payload) }),
  evaluatePolicy: (caseId) =>
    request(`/cases/${caseId}/evaluate-policy`, { method: 'POST' }),
  proposeResolution: (caseId, payload = {}) =>
    request(`/cases/${caseId}/propose-resolution`, { method: 'POST', body: JSON.stringify(payload) }),
  approveResolution: (caseId, payload) =>
    request(`/cases/${caseId}/approve-resolution`, { method: 'POST', body: JSON.stringify(payload) }),
  requestInformation: (caseId, payload) =>
    request(`/cases/${caseId}/request-information`, { method: 'POST', body: JSON.stringify(payload) }),
  transitionStatus: (caseId, payload) =>
    request(`/cases/${caseId}/status`, { method: 'POST', body: JSON.stringify(payload) }),
  addCost: (caseId, payload) =>
    request(`/cases/${caseId}/costs`, { method: 'POST', body: JSON.stringify(payload) }),
  uploadEvidence: (caseId, file, notes) => {
    const fd = new FormData()
    fd.append('file', file)
    if (notes) fd.append('non_authoritative_notes', notes)
    return request(`/cases/${caseId}/evidence`, { method: 'POST', body: fd })
  },

  resetDemo: () => request('/demo/reset', { method: 'POST' }),

  getActivePolicy: () => request('/policies/active'),
  listPolicies: () => request('/policies'),
  createPolicy: (payload) =>
    request('/policies', { method: 'POST', body: JSON.stringify(payload) }),

  analyticsSummary: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return request(`/analytics/summary?${qs.toString()}`)
  },
  analyticsReturns: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return request(`/analytics/returns?${qs.toString()}`)
  },
}
