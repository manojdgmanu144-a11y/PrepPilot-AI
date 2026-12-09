import api from './api.js'

export const profileService = {
  /** Create a new candidate profile */
  create: (data) => api.post('/profiles', data),

  /** Retrieve a profile by ID */
  getById: (id) => api.get(`/profiles/${id}`),

  /** Partially update a profile */
  update: (id, data) => api.patch(`/profiles/${id}`, data),
}
