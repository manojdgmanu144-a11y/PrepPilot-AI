/**
 * Roadmap API service.
 * All calls go through /api/v1/roadmap (proxied via Vite → localhost:8000).
 *
 * generateRoadmap uses aiApi (120 s timeout) — Granite generates the roadmap.
 */
import api, { aiApi } from './api.js'

/**
 * Fetch the saved roadmap for a candidate.
 * @param {number} userId
 * @returns {Promise<RoadmapResponse>}
 */
export async function getRoadmap(userId) {
  const { data } = await api.get('/roadmap', { params: { user_id: userId } })
  return data
}

/**
 * Generate (or regenerate) a personalised roadmap using Granite + skill gap analysis.
 * In AI_MOCK_MODE=true, returns mock-labelled items.
 * Uses aiApi (120 s timeout) — Granite generation can take up to 90 s.
 * @param {number} userId
 * @returns {Promise<RoadmapResponse>}
 */
export async function generateRoadmap(userId) {
  const { data } = await aiApi.post('/roadmap/generate', null, { params: { user_id: userId } })
  return data
}

/**
 * Update the status of a single roadmap item.
 * @param {number} itemId
 * @param {'pending'|'in_progress'|'completed'} status
 * @returns {Promise<UpdateProgressResponse>}
 */
export async function updateRoadmapItemProgress(itemId, status) {
  const { data } = await api.patch(`/roadmap/${itemId}/progress`, { status })
  return data
}
