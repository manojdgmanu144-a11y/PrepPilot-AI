/**
 * Knowledge base and RAG service.
 * ragGenerate uses aiApi (120 s timeout) — it involves IBM Granite generation.
 */
import api, { aiApi } from './api.js'

export const knowledgeService = {
  /** Ingest all knowledge base documents into ChromaDB */
  ingest: (force_reingest = false) =>
    api.post('/knowledge/ingest', { force_reingest }),

  /** Semantic search over the knowledge base */
  search: (params) => api.post('/knowledge/search', params),

  /** Knowledge base stats (chunk count, sources) */
  getStats: () => api.get('/knowledge/stats'),

  /**
   * RAG-grounded question generation via IBM Granite.
   * Uses aiApi (120 s timeout).
   */
  ragGenerate: (params) => aiApi.post('/rag/generate', params),
}
