/**
 * Axios instance with base URL pointing to the FastAPI backend.
 * In development, Vite proxies /api → http://localhost:8000
 * so we don't need to hardcode the backend host.
 *
 * Timeout strategy:
 *   Default: 30 s — covers all lightweight endpoints (profile, analytics, etc.)
 *   AI endpoints (question generation, evaluation, roadmap) take up to 90 s with
 *   IBM Granite. Those callers should use `api.create({ timeout: 120000 })` or
 *   the exported `aiApi` instance below.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

/**
 * Axios instance for AI-heavy endpoints that may take up to 120 s.
 * Use for: /interviews/start, /interviews/{id}/answer, /rag/generate,
 *          /ai/generate-questions, /ai/evaluate-answer, /roadmap/generate.
 */
export const aiApi = axios.create({
  baseURL: '/api/v1',
  timeout: 120000,  // 120 s — covers IBM Granite generation + RAG retrieval
  headers: { 'Content-Type': 'application/json' },
})

// Apply the same error-normalisation interceptor to both instances
const errorInterceptor = (error) => {
  const message =
    error.response?.data?.message ||
    error.response?.data?.detail ||
    error.message ||
    'An unexpected error occurred'
  return Promise.reject(new Error(message))
}

api.interceptors.response.use((r) => r, errorInterceptor)
aiApi.interceptors.response.use((r) => r, errorInterceptor)

export default api
