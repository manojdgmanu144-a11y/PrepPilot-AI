/**
 * AI endpoint service.
 * generateQuestions and evaluateAnswer use aiApi (120 s timeout) since they
 * involve IBM Granite generation which can take up to 90 s.
 */
import api, { aiApi } from './api.js'

export const aiService = {
  /** Get AI subsystem status */
  getStatus: () => api.get('/ai/status'),

  /**
   * Generate interview questions via IBM Granite.
   * Uses aiApi (120 s timeout).
   * @param {object} params
   * @param {string} params.target_role
   * @param {string} params.experience_level
   * @param {string} params.question_type
   * @param {string[]} params.skills
   * @param {number} params.num_questions
   * @param {string|null} params.topic_hint
   */
  generateQuestions: (params) => aiApi.post('/ai/generate-questions', params),

  /**
   * Evaluate a candidate's answer via IBM Granite.
   * Uses aiApi (120 s timeout).
   * @param {object} params
   * @param {string} params.question
   * @param {string} params.candidate_answer
   * @param {string} params.question_type
   * @param {string} params.experience_level
   * @param {string} params.target_role
   */
  evaluateAnswer: (params) => aiApi.post('/ai/evaluate-answer', params),
}
