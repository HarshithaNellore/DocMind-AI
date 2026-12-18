import api from './api'

/**
 * System & infrastructure health service mapped to FastAPI /api/health endpoints.
 */
export const systemService = {
  async getHealth() {
    const { data } = await api.get('/health')
    return data
  },

  async getReadiness() {
    const { data } = await api.get('/health/ready')
    return data
  },
}
