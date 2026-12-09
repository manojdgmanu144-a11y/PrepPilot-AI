import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Trophy,
  CheckCircle,
  AlertCircle,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  Loader2,
  BarChart3,
  MessageSquare,
  Target,
  Lightbulb,
} from 'lucide-react'
import { completeInterview, getInterviewState } from '../../services/interviewService.js'

// ── Score helpers ─────────────────────────────────────────────────────────────

function pct(score) {
  if (score == null) return null
  return Math.round((score / 10) * 100)
}

function verdictMeta(verdict) {
  return {
    excellent:         { label: 'Excellent',         color: 'text-emerald-700', bg: 'bg-emerald-50 border-emerald-200' },
    good:              { label: 'Good',               color: 'text-blue-700',    bg: 'bg-blue-50 border-blue-200' },
    needs_improvement: { label: 'Needs Improvement',  color: 'text-amber-700',   bg: 'bg-amber-50 border-amber-200' },
    incomplete:        { label: 'Incomplete',          color: 'text-red-700',     bg: 'bg-red-50 border-red-200' },
  }[verdict] || { label: verdict, color: 'text-slate-700', bg: 'bg-slate-50 border-slate-200' }
}

function ScoreCircle({ score }) {
  const p = pct(score)
  if (p == null) return <span className="text-slate-400 text-3xl font-bold">—</span>
  const color =
    p >= 80 ? 'text-emerald-600' :
    p >= 60 ? 'text-amber-600' :
    'text-red-600'
  return (
    <span className={`text-4xl font-bold ${color}`}>{p}<span className="text-2xl">%</span></span>
  )
}

function RubricBar({ label, score }) {
  const p = pct(score)
  if (p == null) return null
  const bar = p >= 80 ? 'bg-emerald-500' : p >= 60 ? 'bg-amber-500' : 'bg-red-500'
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-slate-500 w-44 shrink-0">{label}</span>
      <div className="flex-1 bg-slate-100 rounded-full h-1.5">
        <div className={`${bar} h-1.5 rounded-full transition-all`} style={{ width: `${p}%` }} />
      </div>
      <span className="text-xs font-semibold text-slate-700 w-8 text-right">{p}%</span>
    </div>
  )
}

// ── Question accordion ────────────────────────────────────────────────────────

function QuestionResult({ evaluation, index }) {
  const [open, setOpen] = useState(false)
  const [showSample, setShowSample] = useState(false)
  const p = pct(evaluation.overall_score)
  const vm = verdictMeta(evaluation.verdict)

  return (
    <div className="border border-slate-200 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-3 px-4 py-3 bg-white hover:bg-slate-50 transition-colors text-left"
      >
        <span className="w-7 h-7 rounded-full bg-brand-100 text-brand-700 text-xs font-bold flex items-center justify-center shrink-0">
          {index + 1}
        </span>
        <p className="flex-1 text-sm text-slate-700 font-medium line-clamp-1">
          {evaluation.question_text}
        </p>
        <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${vm.bg} ${vm.color}`}>
          {p != null ? `${p}%` : '—'}
        </span>
        {open ? <ChevronUp className="w-4 h-4 text-slate-400 shrink-0" /> : <ChevronDown className="w-4 h-4 text-slate-400 shrink-0" />}
      </button>

      {open && (
        <div className="px-4 py-4 border-t border-slate-100 bg-slate-50 space-y-4">
          {/* Candidate answer */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">Your Answer</p>
            <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap bg-white border border-slate-200 rounded-lg p-3">
              {evaluation.candidate_answer}
            </p>
          </div>

          {/* Rubric */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2.5">Score Breakdown</p>
            <div className="space-y-2 bg-white border border-slate-200 rounded-lg p-3">
              <RubricBar label="Technical Correctness"    score={evaluation.score_technical} />
              <RubricBar label="Relevance"                score={evaluation.score_relevance} />
              <RubricBar label="Conceptual Understanding" score={evaluation.score_understanding} />
              <RubricBar label="Completeness"             score={evaluation.score_completeness} />
              <RubricBar label="Communication Clarity"    score={evaluation.score_communication} />
            </div>
          </div>

          {/* Strengths / weaknesses */}
          <div className="grid grid-cols-2 gap-3">
            {evaluation.strengths?.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-lg p-3">
                <p className="text-xs font-semibold text-emerald-700 uppercase tracking-wide mb-1.5">Strengths</p>
                <ul className="space-y-1">
                  {evaluation.strengths.map((s, i) => (
                    <li key={i} className="text-xs text-slate-700 flex gap-1.5">
                      <CheckCircle className="w-3 h-3 text-emerald-500 shrink-0 mt-0.5" />
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {evaluation.weaknesses?.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-lg p-3">
                <p className="text-xs font-semibold text-amber-700 uppercase tracking-wide mb-1.5">Weaknesses</p>
                <ul className="space-y-1">
                  {evaluation.weaknesses.map((w, i) => (
                    <li key={i} className="text-xs text-slate-700 flex gap-1.5">
                      <AlertCircle className="w-3 h-3 text-amber-500 shrink-0 mt-0.5" />
                      {w}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Missing concepts */}
          {evaluation.missing_concepts?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">Missing Concepts</p>
              <div className="flex flex-wrap gap-1.5">
                {evaluation.missing_concepts.map((c, i) => (
                  <span key={i} className="text-xs bg-red-50 border border-red-200 text-red-700 px-2 py-0.5 rounded">
                    {c}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Sample answer */}
          {evaluation.better_answer && (
            <div>
              <button
                onClick={() => setShowSample(!showSample)}
                className="flex items-center gap-1.5 text-xs font-medium text-brand-600 hover:text-brand-700"
              >
                <Lightbulb className="w-3.5 h-3.5" />
                {showSample ? 'Hide' : 'View'} Improved Answer
              </button>
              {showSample && (
                <div className="mt-2 p-3 bg-brand-50 rounded-lg text-xs text-slate-700 leading-relaxed whitespace-pre-wrap">
                  {evaluation.better_answer}
                </div>
              )}
            </div>
          )}

          {evaluation.mock_mode && (
            <p className="text-xs text-slate-400 italic">
              ⚠ Mock mode — this feedback was generated by the development mock service, not IBM Granite.
            </p>
          )}
        </div>
      )}
    </div>
  )
}

// ── Aggregate stats ───────────────────────────────────────────────────────────

function AggregateStats({ evaluations }) {
  if (!evaluations?.length) return null

  const avg = (key) => {
    const vals = evaluations.map(e => e[key]).filter(v => v != null)
    if (!vals.length) return null
    return Math.round(vals.reduce((a, b) => a + b, 0) / vals.length * 10)
  }

  return (
    <div className="card">
      <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">Average Dimension Scores</p>
      <div className="space-y-2.5">
        <RubricBar label="Technical Correctness"    score={avg('score_technical')} />
        <RubricBar label="Relevance"                score={avg('score_relevance')} />
        <RubricBar label="Conceptual Understanding" score={avg('score_understanding')} />
        <RubricBar label="Completeness"             score={avg('score_completeness')} />
        <RubricBar label="Communication Clarity"    score={avg('score_communication')} />
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function ResultsPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    const load = async () => {
      setLoading(true)
      setError(null)
      try {
        // completeInterview is idempotent — it sets status=completed and returns full results
        const data = await completeInterview(Number(sessionId))
        setResults(data)
      } catch (err) {
        setError(err.message || 'Failed to load results.')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [sessionId])

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-3">
        <Loader2 className="w-8 h-8 text-brand-600 animate-spin" />
        <p className="text-sm text-slate-500">Loading results…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-lg mx-auto mt-16 card text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-red-500 mx-auto" />
        <p className="text-slate-700">{error}</p>
        <button onClick={() => navigate('/interview')} className="btn-primary mx-auto">
          Back to Interview
        </button>
      </div>
    )
  }

  if (!results) return null

  const vm = verdictMeta(results.overall_verdict)
  const overall = pct(results.average_score)

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-xl bg-amber-100 flex items-center justify-center shrink-0">
          <Trophy className="w-6 h-6 text-amber-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Interview Complete</h1>
          <p className="text-slate-500 mt-0.5 capitalize">
            {results.target_role?.replace(/_/g, ' ')} · {results.experience_level}
          </p>
        </div>
      </div>

      {/* Summary card */}
      <div className={`border rounded-xl p-5 ${vm.bg}`}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide opacity-70 mb-0.5">Overall Verdict</p>
            <p className={`text-2xl font-bold ${vm.color}`}>{vm.label}</p>
          </div>
          <div className="text-center">
            <ScoreCircle score={results.average_score} />
            <p className="text-xs opacity-60 mt-0.5">average</p>
          </div>
        </div>

        <div className="mt-4 flex gap-6 text-sm">
          <div>
            <p className="text-xs opacity-60">Questions Answered</p>
            <p className="font-semibold">{results.answered_questions} / {results.total_questions}</p>
          </div>
          <div>
            <p className="text-xs opacity-60">Experience Level</p>
            <p className="font-semibold capitalize">{results.experience_level}</p>
          </div>
          <div>
            <p className="text-xs opacity-60">Role</p>
            <p className="font-semibold capitalize">{results.target_role?.replace(/_/g, ' ')}</p>
          </div>
        </div>

        {results.mock_mode && (
          <p className="text-xs opacity-70 mt-3 italic">
            ⚠ Mock mode active — scores are generated by the development mock service and do not
            reflect IBM Granite output.
          </p>
        )}
        <p className="text-xs opacity-60 mt-2 leading-relaxed">
          {results.score_disclaimer}
        </p>
      </div>

      {/* Stats */}
      <AggregateStats evaluations={results.evaluations} />

      {/* Per-question breakdown */}
      {results.evaluations?.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-brand-600" />
            <h2 className="text-base font-semibold text-slate-900">Question-by-Question Review</h2>
          </div>
          {results.evaluations.map((ev, i) => (
            <QuestionResult key={ev.id} evaluation={ev} index={i} />
          ))}
        </div>
      )}

      {/* Actions */}
      <div className="flex flex-col sm:flex-row gap-3">
        <button
          onClick={() => navigate('/interview')}
          className="btn-primary flex items-center justify-center gap-2 flex-1"
        >
          <RefreshCw className="w-4 h-4" />
          Start New Interview
        </button>
        <button
          onClick={() => navigate('/dashboard')}
          className="flex-1 py-2 px-4 rounded-lg border border-slate-200 text-sm font-medium text-slate-600 hover:bg-slate-50 transition-colors flex items-center justify-center gap-2"
        >
          <BarChart3 className="w-4 h-4" />
          View Dashboard
        </button>
      </div>
    </div>
  )
}
