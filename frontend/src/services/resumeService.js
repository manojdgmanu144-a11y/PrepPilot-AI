import api from './api.js'

export const resumeService = {
  /**
   * Upload a PDF resume for a given profile.
   * Returns ExtractedResume data for the user to review.
   * @param {number} profileId
   * @param {File} file
   * @param {function} onProgress  - called with 0–100 as upload progresses
   */
  upload: (profileId, file, onProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/resume/upload/${profileId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total))
        }
      },
    })
  },

  /**
   * Apply (possibly edited) extracted resume data to the profile.
   * @param {number} profileId
   * @param {object} extracted  - ExtractedResume shape
   * @param {boolean} overwriteSkills
   * @param {boolean} overwriteProjects
   */
  apply: (profileId, extracted, overwriteSkills = true, overwriteProjects = true) =>
    api.post('/resume/apply', {
      profile_id: profileId,
      extracted,
      overwrite_skills: overwriteSkills,
      overwrite_projects: overwriteProjects,
    }),

  /** Remove resume data from a profile */
  delete: (profileId) => api.delete(`/resume/${profileId}`),
}
