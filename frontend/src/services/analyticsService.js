/**
 * Analytics API service.
 * All calls go through /api/v1/analytics (proxied via Vite → localhost:8000).
 */
import api from './api.js'

/**
 * Fetch dashboard summary statistics for a candidate.
 * @param {number} userId
 * @returns {Promise<DashboardStats>}
 */
export async function getDashboardStats(userId) {
  const { data } = await api.get('/analytics/dashboard', { params: { user_id: userId } })
  return data
}

/**
 * Fetch detailed performance data (scores over time, by category, difficulty, topic).
 * @param {number} userId
 * @returns {Promise<PerformanceData>}
 */
export async function getPerformanceData(userId) {
  const { data } = await api.get('/analytics/performance', { params: { user_id: userId } })
  return data
}

/**
 * Fetch skill gap analysis for a candidate.
 * @param {number} userId
 * @returns {Promise<SkillGapData>}
 */
export async function getSkillGaps(userId) {
  const { data } = await api.get('/analytics/skill-gaps', { params: { user_id: userId } })
  return data
}

/**
 * Fetch the full interview session history.
 * @param {number} userId
 * @returns {Promise<InterviewHistory>}
 */
export async function getInterviewHistory(userId) {
  const { data } = await api.get('/analytics/history', { params: { user_id: userId } })
  return data
}
