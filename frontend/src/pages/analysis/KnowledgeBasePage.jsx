import { useState, useEffect } from 'react'
import {
  Database, Search, Upload, CheckCircle2, AlertCircle,
  Loader2, RefreshCw, BookOpen, ChevronDown, ChevronUp,
  AlertTriangle, FileText, Sparkles,
} from 'lucide-react'
import { knowledgeService } from '../../services/knowledgeService.js'
import { useProfileStore } from '../../store/profileStore.js'

// ── Constants ─────────────────────────────────────────────────────────────────

const QUESTION_TYPES = [
  { value: 'technical',   label: 'Technical' },
  { value: 'behavioural', label: 'Behavioural' },
  { value: 'hr',          label: 'HR' },
  { value: 'project',     label: 'Project-Based' },
]

const ROLES = [
  { value: 'software_developer', label: 'Software Developer' },
  { value: 'python_developer',   label: 'Python Developer' },
  { value: 'java_developer',     label: 'Java Developer' },
  { value: 'data_analyst',       label: 'Data Analyst' },
  { value: 'ai_ml_engineer',     label: 'AI/ML Engineer' },
]

// ── Sub-components ────────────────────────────────────────────────────────────

function SourceBadge({ source }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-brand-50 text-brand-700 text-xs font-medium border border-brand-200">
      <FileText className="w-2.5 h-2.5" />
      {source}
    </span>
  )
}

function SearchResultCard({ result, index }) {
  const [expanded, setExpanded] = useState(false)
  const relevancePct = Math.round(result.relevance_score * 100)
  const relevanceColor = relevancePct >= 60 ? 'text-green-600' : relevancePct >= 35 ? 'text-amber-600' : 'text-red-500'

  return (
    <div className="card border border-slate-200">
      <button
        className="w-full flex items-start gap-3 text-left"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="w-6 h-6 rounded-full bg-slate-100 text-slate-600 text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
          {index + 1}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            {result.metadata?.source && <SourceBadge source={result.metadata.source} />}
            <span className={`text-xs font-medium ${relevanceColor}`}>{relevancePct}% relevance</span>
          </div>
          <p className="text-sm text-slate-700 leading-snug line-clamp-2">{result.text}</p>
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  : <ChevronDown className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />}
      </button>
      {expanded && (
        <div className="mt-3 pt-3 border-t border-slate-100">
          <p className="text-xs text-slate-700 leading-relaxed whitespace-pre-wrap">{result.text}</p>
          {result.metadata && (
            <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-slate-400">
              {Object.entries(result.metadata).map(([k, v]) =>
                v ? <div key={k}><span className="font-medium">{k}:</span> {String(v)}</div> : null
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function KnowledgeBasePage() {
  const { profileRole } = useProfileStore()

  const [stats, setStats] = useState(null)
  const [statsError, setStatsError] = useState('')

  // Ingestion
  const [ingesting, setIngesting] = useState(false)
  const [ingestResult, setIngestResult] = useState(null)
  const [ingestError, setIngestError] = useState('')

  // Search
  const [searchQuery, setSearchQuery] = useState('')
  const [searchRole, setSearchRole] = useState(profileRole || 'software_developer')
  const [searchType, setSearchType] = useState('technical')
  const [searching, setSearching] = useState(false)
  const [searchResults, setSearchResults] = useState(null)
  const [searchError, setSearchError] = useState('')

  // RAG generate
  const [ragGenerating, setRagGenerating] = useState(false)
  const [ragResults, setRagResults] = useState(null)
  const [ragError, setRagError] = useState('')

  const loadStats = () => {
    setStatsError('')
    knowledgeService.getStats()
      .then((r) => setStats(r.data))
      .catch((e) => setStatsError(e.message))
  }

  useEffect(() => { loadStats() }, [])

  const handleIngest = async (forceReingest = false) => {
    setIngesting(true)
    setIngestResult(null)
    setIngestError('')
    try {
      const r = await knowledgeService.ingest(forceReingest)
      setIngestResult(r.data)
      loadStats()
    } catch (e) {
      setIngestError(e.message || 'Ingestion failed.')
    } finally {
      setIngesting(false)
    }
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) return
    setSearching(true)
    setSearchResults(null)
    setSearchError('')
    try {
      const r = await knowledgeService.search({
        query: searchQuery,
        job_role: searchRole,
        question_type: searchType,
        n_results: 5,
      })
      setSearchResults(r.data)
    } catch (e) {
      setSearchError(e.message || 'Search failed.')
    } finally {
      setSearching(false)
    }
  }

  const handleRagGenerate = async () => {
    setRagGenerating(true)
    setRagResults(null)
    setRagError('')
    try {
      const r = await knowledgeService.ragGenerate({
        target_role: searchRole,
        experience_level: 'intermediate',
        question_type: searchType,
        skills: [],
        num_questions: 3,
        topic_hint: searchQuery.trim() || null,
        use_rag: true,
      })
      setRagResults(r.data)
    } catch (e) {
      setRagError(e.message || 'RAG generation failed.')
    } finally {
      setRagGenerating(false)
    }
  }

  const kbReady = stats?.knowledge_base_ready === true

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900">Knowledge Base</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Index technical and interview preparation content, then use RAG to generate grounded questions.
        </p>
      </div>

      {/* Stats card */}
      <div className="card">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Database className="w-4 h-4 text-brand-600" />
            <h2 className="text-sm font-semibold text-slate-800">ChromaDB Vector Store</h2>
          </div>
          <button onClick={loadStats} className="text-xs text-slate-400 hover:text-slate-600 flex items-center gap-1">
            <RefreshCw className="w-3 h-3" /> Refresh
          </button>
        </div>

        {statsError ? (
          <p className="text-xs text-red-600">{statsError}</p>
        ) : stats ? (
          <div className="space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              <div className="p-3 bg-slate-50 rounded-lg">
                <p className="text-xs text-slate-400">Total Chunks</p>
                <p className="text-xl font-bold text-slate-900">{stats.total_chunks.toLocaleString()}</p>
              </div>
              <div className="p-3 bg-slate-50 rounded-lg">
                <p className="text-xs text-slate-400">Collection</p>
                <p className="text-sm font-medium text-slate-700 truncate">{stats.collection_name}</p>
              </div>
              <div className="p-3 bg-slate-50 rounded-lg">
                <p className="text-xs text-slate-400">Status</p>
                <p className={`text-sm font-semibold ${kbReady ? 'text-green-700' : 'text-amber-700'}`}>
                  {kbReady ? '✅ Ready' : '⚠️ Empty'}
                </p>
              </div>
            </div>

            {Object.keys(stats.chunks_by_source).length > 0 && (
              <div>
                <p className="text-xs font-medium text-slate-500 mb-1.5">Documents Indexed</p>
                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(stats.chunks_by_source).map(([src, count]) => (
                    <span key={src} className="badge bg-brand-50 text-brand-700 border border-brand-100">
                      {src} ({count})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="flex items-center gap-2 text-slate-400 text-sm">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading stats…
          </div>
        )}
      </div>

      {/* Ingestion */}
      <div className="card">
        <div className="flex items-center gap-2 mb-3">
          <Upload className="w-4 h-4 text-brand-600" />
          <h2 className="text-sm font-semibold text-slate-800">Index Knowledge Base</h2>
        </div>

        {!kbReady && (
          <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 mb-3 text-xs text-amber-800">
            <AlertTriangle className="w-3.5 h-3.5 inline mr-1" />
            Knowledge base is empty. Click "Index Documents" to embed all {10} included documents into ChromaDB.
            This takes ~1–2 minutes on first run (downloads embedding model).
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => handleIngest(false)}
            disabled={ingesting}
            className="btn-primary text-sm"
          >
            {ingesting
              ? <><Loader2 className="w-4 h-4 animate-spin" /> Indexing…</>
              : <><BookOpen className="w-4 h-4" /> Index Documents</>
            }
          </button>
          <button
            onClick={() => handleIngest(true)}
            disabled={ingesting}
            className="btn-secondary text-sm"
          >
            <RefreshCw className="w-4 h-4" /> Force Re-index
          </button>
        </div>

        {ingestError && (
          <div className="mt-3 flex items-start gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-800">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" /> {ingestError}
          </div>
        )}

        {ingestResult && (
          <div className="mt-3 p-3 rounded-lg bg-green-50 border border-green-200">
            <p className="text-xs font-semibold text-green-800 mb-1">
              <CheckCircle2 className="w-3.5 h-3.5 inline mr-1" />
              {ingestResult.message}
            </p>
            <div className="grid grid-cols-2 gap-1 text-xs text-green-700">
              <span>Files: {ingestResult.files_processed}</span>
              <span>Added: {ingestResult.total_chunks_added}</span>
              <span>Skipped: {ingestResult.total_chunks_skipped}</span>
              {ingestResult.errors?.length > 0 && (
                <span className="text-red-700">Errors: {ingestResult.errors.length}</span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Search + RAG */}
      <div className="card">
        <div className="flex items-center gap-2 mb-3">
          <Search className="w-4 h-4 text-brand-600" />
          <h2 className="text-sm font-semibold text-slate-800">Search & RAG Generation</h2>
        </div>

        <form onSubmit={handleSearch} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-1">
              <label className="label text-xs">Job Role</label>
              <select className="input text-sm" value={searchRole} onChange={(e) => setSearchRole(e.target.value)}>
                {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
              </select>
            </div>
            <div className="sm:col-span-1">
              <label className="label text-xs">Category</label>
              <select className="input text-sm" value={searchType} onChange={(e) => setSearchType(e.target.value)}>
                {QUESTION_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
            <div className="sm:col-span-1">
              <label className="label text-xs">Search Query / Topic</label>
              <input
                className="input text-sm"
                placeholder="e.g. binary trees, SQL joins, STAR method…"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button type="submit" disabled={searching || !searchQuery.trim()} className="btn-secondary text-sm">
              {searching ? <><Loader2 className="w-4 h-4 animate-spin" /> Searching…</> : <><Search className="w-4 h-4" /> Search KB</>}
            </button>
            <button
              type="button"
              onClick={handleRagGenerate}
              disabled={ragGenerating || !kbReady}
              className="btn-primary text-sm"
              title={!kbReady ? 'Index documents first' : ''}
            >
              {ragGenerating
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Generating…</>
                : <><Sparkles className="w-4 h-4" /> RAG Generate Questions</>
              }
            </button>
          </div>
        </form>

        {searchError && (
          <p className="mt-2 text-xs text-red-600 flex items-center gap-1">
            <AlertCircle className="w-3 h-3" /> {searchError}
          </p>
        )}
        {ragError && (
          <p className="mt-2 text-xs text-red-600 flex items-center gap-1">
            <AlertCircle className="w-3 h-3" /> {ragError}
          </p>
        )}
      </div>

      {/* Search results */}
      {searchResults && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-800">
              Search Results ({searchResults.total_results})
              {!searchResults.retrieval_grounded && (
                <span className="ml-2 text-xs text-amber-600">(No results — index the knowledge base first)</span>
              )}
            </h3>
            <span className="text-xs text-slate-400">
              Embeddings: {searchResults.embedding_provider}
            </span>
          </div>
          {searchResults.results.map((r, i) => (
            <SearchResultCard key={i} result={r} index={i} />
          ))}
        </div>
      )}

      {/* RAG generation results */}
      {ragResults && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-slate-800">RAG-Generated Questions</h3>
            {ragResults.mock_mode && (
              <span className="badge bg-amber-100 text-amber-700">Mock Mode</span>
            )}
            {ragResults.retrieval_grounded && (
              <span className="badge bg-green-100 text-green-700">RAG-Grounded</span>
            )}
          </div>

          {ragResults.mock_warning && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800">
              {ragResults.mock_warning}
            </div>
          )}

          {ragResults.rag_note && (
            <div className="p-3 rounded-lg bg-blue-50 border border-blue-200 text-xs text-blue-800">
              {ragResults.rag_note}
            </div>
          )}

          {ragResults.sources?.length > 0 && (
            <div>
              <p className="text-xs font-medium text-slate-500 mb-1.5">Sources Used</p>
              <div className="flex flex-wrap gap-1.5">
                {ragResults.sources.map((s, i) => (
                  <span key={i} className="badge bg-brand-50 text-brand-700 border border-brand-100" title={s.topic}>
                    {s.title.split('—')[0].trim()} ({Math.round(s.relevance_score * 100)}%)
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-2">
            {ragResults.questions.map((q, i) => (
              <div key={i} className="card border border-slate-200">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="w-5 h-5 rounded-full bg-brand-100 text-brand-700 text-xs font-bold flex items-center justify-center shrink-0">
                    {i + 1}
                  </span>
                  <span className="badge bg-blue-100 text-blue-700 capitalize">{q.category}</span>
                  <span className="badge bg-slate-100 text-slate-600 capitalize">{q.difficulty}</span>
                </div>
                <p className="text-sm font-medium text-slate-900">{q.question}</p>
                {q.sample_answer && (
                  <p className="text-xs text-slate-500 mt-1 leading-relaxed line-clamp-3">{q.sample_answer}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
