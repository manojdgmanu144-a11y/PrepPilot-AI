import api from './api.js'

export const healthService = {
  /** Basic liveness check */
  ping: () => api.get('/health'),

  /** Configuration status (dev only) */
  getConfig: () => api.get('/health/config'),
}
