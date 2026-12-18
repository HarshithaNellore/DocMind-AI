import api, { AUTH_TOKEN_KEY } from './api'

/**
 * Auth API client mapped to FastAPI /api/auth/* endpoints.
 */
export const authService = {
  async login(credentials) {
    const { data } = await api.post('/auth/login', credentials)
    if (data?.access_token) {
      localStorage.setItem(AUTH_TOKEN_KEY, data.access_token)
    }
    return data
  },

  async register(payload) {
    const { data } = await api.post('/auth/register', payload)
    if (data?.access_token) {
      localStorage.setItem(AUTH_TOKEN_KEY, data.access_token)
    }
    return data
  },

  async getCurrentUser() {
    const { data } = await api.get('/auth/me')
    return data
  },

  async logout() {
    try {
      await api.post('/auth/logout')
    } finally {
      localStorage.removeItem(AUTH_TOKEN_KEY)
    }
  },
}
