/**
 * Interview session API service.
 * All calls go through /api/v1/interviews (proxied via Vite → localhost:8000).
 *
 * startInterview and submitAnswer involve IBM Granite generation (up to 90 s)
 * and therefore use aiApi (120 s timeout). Other calls use the default api (30 s).
 */
import api, { aiApi } from './api.js'

/**
 * Start a new interview session.
 * Uses aiApi (120 s timeout) — Granite generates all questions upfront.
 * @param {Object} config
 * @param {number} config.profile_id
 * @param {string} config.target_role
 * @param {string} config.experience_level - beginner | intermediate | advanced
 * @param {string} config.question_type    - technical | behavioural | hr | project
 * @param {string} config.difficulty       - beginner | intermediate | advanced
 * @param {number} config.num_questions    - 1–10
 * @param {string} [config.topic_hint]
 * @returns {Promise<SessionState>}
 */
export async function startInterview(config) {
  const { data } = await aiApi.post('/interviews/start', config)
  return data
}

/**
 * Fetch the current state of a session.
 * @param {number} sessionId
 * @returns {Promise<SessionState>}
 */
export async function getInterviewState(sessionId) {
  const { data } = await api.get(`/interviews/${sessionId}`)
  return data
}

/**
 * Submit an answer to the current question.
 * Uses aiApi (120 s timeout) — Granite evaluates the answer.
 * @param {number} sessionId
 * @param {string} answer
 * @returns {Promise<SubmitAnswerResponse>}
 */
export async function submitAnswer(sessionId, answer) {
  const { data } = await aiApi.post(`/interviews/${sessionId}/answer`, { answer })
  return data
}

/**
 * Advance to the next question (read current state after answering).
 * @param {number} sessionId
 * @returns {Promise<SessionState>}
 */
export async function getNextQuestion(sessionId) {
  const { data } = await api.post(`/interviews/${sessionId}/next`)
  return data
}

/**
 * Complete the interview session and retrieve full results.
 * @param {number} sessionId
 * @returns {Promise<InterviewResults>}
 */
export async function completeInterview(sessionId) {
  const { data } = await api.post(`/interviews/${sessionId}/complete`)
  return data
}
