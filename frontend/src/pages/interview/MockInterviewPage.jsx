import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  MessageSquare,
  Play,
  ChevronRight,
  CheckCircle,
  AlertCircle,
  Loader2,
  BookOpen,
  Lightbulb,
  Target,
  Clock,
  Info,
} from 'lucide-react'
import { useProfileStore } from '../../store/profileStore.js'
import {
  startInterview,
  submitAnswer,
  getNextQuestion,
  completeInterview,
} from '../../services/interviewService.js'

// ── Constants ─────────────────────────────────────────────────────────────────

const ROLES = [
  { value: 'software_developer', label: 'Software Developer' },
  { value: 'python_developer',   label: 'Python Developer' },
  { value: 'java_developer',     label: 'Java Developer' },
  { value: 'data_analyst',       label: 'Data Analyst' },
  { value: 'ai_ml_engineer',     label: 'AI / ML Engineer' },
  { value: 'frontend_developer', label: 'Frontend Developer' },
  { value: 'backend_developer',  label: 'Backend Developer' },
  { value: 'fullstack_developer',label: 'Full-Stack Developer' },
  { value: 'devops_engineer',    label: 'DevOps Engineer' },
]

const QUESTION_TYPES = [
  { value: 'technical',   label: 'Technical',    desc: 'Coding, system design, CS fundamentals' },
  { value: 'behavioural', label: 'Behavioural',  desc: 'STAR-method situational questions' },
  { value: 'hr',          label: 'HR / Cultural',desc: 'Fit, goals, communication questions' },
  { value: 'project',     label: 'Project-Based',desc: 'Resume projects, past experiences' },
]

const LEVELS = ['beginner', 'intermediate', 'advanced']

// ── Helpers ───────────────────────────────────────────────────────────────────

function ScoreBadge({ score }) {
  if (score == null) return null
  const pct = Math.round((score / 10) * 100)
  const color =
    pct >= 80 ? 'bg-emerald-100 text-emerald-700' :
    pct >= 60 ? 'bg-amber-100 text-amber-700' :
    'bg-red-100 text-red-700'
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold ${color}`}>
      {pct}%
    </span>
  )
}

function RubricRow({ label, score }) {
  if (score == null) return null
  const pct = Math.round((score / 10) * 100)
  const barColor =
    pct >= 80 ? 'bg-emerald-500' :
    pct >= 60 ? 'bg-amber-500' :
    'bg-red-500'
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-slate-500 w-44 shrink-0">{label}</span>
      <div className="flex-1 bg-slate-100 rounded-full h-1.5">
        <div className={`${barColor} h-1.5 rounded-full`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs font-medium text-slate-700 w-8 text-right">{pct}%</span>
    </div>
  )
}

// ── Config Screen ─────────────────────────────────────────────────────────────

function ConfigScreen({ profileId, profileRole, onStart }) {
  const defaultRole = ROLES.find(r => r.value === profileRole)?.value || ROLES[0].value

  const [config, setConfig] = useState({
    target_role: defaultRole,
    experience_level: 'beginner',
    question_type: 'technical',
    difficulty: 'beginner',
    num_questions: 5,
    topic_hint: '',
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const set = (key, val) => setConfig(prev => ({ ...prev, [key]: val }))

  const handleStart = async () => {
    if (!profileId) {
      setError('No profile found. Please complete your profile setup first.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const state = await startInterview({
        profile_id: profileId,
        ...config,
        num_questions: Number(config.num_questions),
        topic_hint: config.topic_hint || undefined,
      })
      onStart(state)
    } catch (err) {
      setError(err.message || 'Failed to start interview. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-xl bg-brand-100 flex items-center justify-center shrink-0">
          <MessageSquare className="w-6 h-6 text-brand-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Mock Interview</h1>
          <p className="text-slate-500 mt-0.5">
            Configure your session and practise with AI-generated questions.
          </p>
        </div>
      </div>

      {!profileId && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          <p className="text-sm text-amber-800">
            No profile detected. <a href="/setup" className="underline font-medium">Set up your profile</a> so the interview can be personalised to your skills.
          </p>
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      <div className="card space-y-5">
        {/* Target role */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Target Job Role</label>
          <select
            className="input w-full"
            value={config.target_role}
            onChange={e => set('target_role', e.target.value)}
          >
            {ROLES.map(r => (
              <option key={r.value} value={r.value}>{r.label}</option>
            ))}
          </select>
        </div>

        {/* Experience level */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Experience Level</label>
          <div className="flex gap-2">
            {LEVELS.map(l => (
              <button
                key={l}
                type="button"
                onClick={() => set('experience_level', l)}
                className={`flex-1 py-2 px-3 rounded-lg border text-sm font-medium transition-colors capitalize ${
                  config.experience_level === l
                    ? 'bg-brand-600 border-brand-600 text-white'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {l}
              </button>
            ))}
          </div>
        </div>

        {/* Question type */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Interview Category</label>
          <div className="grid grid-cols-2 gap-2">
            {QUESTION_TYPES.map(qt => (
              <button
                key={qt.value}
                type="button"
                onClick={() => set('question_type', qt.value)}
                className={`text-left p-3 rounded-lg border transition-colors ${
                  config.question_type === qt.value
                    ? 'bg-brand-50 border-brand-400 text-brand-800'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <p className="text-sm font-medium">{qt.label}</p>
                <p className="text-xs text-slate-400 mt-0.5">{qt.desc}</p>
              </button>
            ))}
          </div>
        </div>

        {/* Difficulty */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Difficulty</label>
          <div className="flex gap-2">
            {LEVELS.map(l => (
              <button
                key={l}
                type="button"
                onClick={() => set('difficulty', l)}
                className={`flex-1 py-2 px-3 rounded-lg border text-sm font-medium transition-colors capitalize ${
                  config.difficulty === l
                    ? 'bg-brand-600 border-brand-600 text-white'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {l}
              </button>
            ))}
          </div>
        </div>

        {/* Number of questions */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">
            Number of Questions — <span className="text-brand-600 font-semibold">{config.num_questions}</span>
          </label>
          <input
            type="range"
            min={1} max={10} step={1}
            value={config.num_questions}
            onChange={e => set('num_questions', e.target.value)}
            className="w-full accent-brand-600"
          />
          <div className="flex justify-between text-xs text-slate-400 mt-0.5">
            <span>1 (quick)</span><span>5 (standard)</span><span>10 (thorough)</span>
          </div>
        </div>

        {/* Topic hint (optional) */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">
            Topic Focus <span className="text-slate-400 font-normal">(optional)</span>
          </label>
          <input
            type="text"
            className="input w-full"
            placeholder="e.g. Data Structures, SQL queries, System Design…"
            value={config.topic_hint}
            onChange={e => set('topic_hint', e.target.value)}
            maxLength={120}
          />
        </div>

        <button
          onClick={handleStart}
          disabled={loading}
          className="btn-primary w-full flex items-center justify-center gap-2 py-3 text-base"
        >
          {loading ? (
            <><Loader2 className="w-5 h-5 animate-spin" /> Generating questions with IBM Granite…</>
          ) : (
            <><Play className="w-5 h-5" /> Start Interview</>
          )}
        </button>

        {loading && (
          <p className="text-xs text-slate-400 text-center">
            IBM Granite is generating your questions — this may take 30–90 seconds. Please wait.
          </p>
        )}
      </div>

      <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 flex gap-3">
        <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="text-xs text-slate-500 leading-relaxed">
          Questions are generated using your profile, the RAG knowledge base and IBM Granite.
          Scores measure written answer quality against a five-dimension rubric. They do not
          predict hiring decisions or interview outcomes.
        </p>
      </div>
    </div>
  )
}

// ── Question Card ─────────────────────────────────────────────────────────────

function QuestionCard({ question, questionNumber, totalQuestions, sessionConfig }) {
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-brand-600 uppercase tracking-wide">
            {question.question_type} · {question.difficulty}
          </span>
          {question.topic && (
            <span className="text-xs bg-slate-100 text-slate-500 px-2 py-0.5 rounded">
              {question.topic}
            </span>
          )}
        </div>
        <span className="text-sm text-slate-400 font-medium">
          {questionNumber} / {totalQuestions}
        </span>
      </div>

      <p className="text-lg font-medium text-slate-900 leading-relaxed">
        {question.question_text}
      </p>

      {question.key_points && question.key_points.length > 0 && (
        <div className="mt-4 p-3 bg-brand-50 rounded-lg">
          <p className="text-xs font-semibold text-brand-700 uppercase tracking-wide mb-1.5">
            Key concepts to address
          </p>
          <div className="flex flex-wrap gap-1.5">
            {question.key_points.map((kp, i) => (
              <span key={i} className="text-xs bg-white border border-brand-200 text-brand-700 px-2 py-0.5 rounded">
                {kp}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// ── Evaluation Panel ──────────────────────────────────────────────────────────

function EvaluationPanel({ evaluation, onNext, isLast }) {
  const [showSample, setShowSample] = useState(false)
  const verdictStyle = {
    excellent:         'bg-emerald-50 border-emerald-200 text-emerald-800',
    good:              'bg-blue-50 border-blue-200 text-blue-800',
    needs_improvement: 'bg-amber-50 border-amber-200 text-amber-800',
    incomplete:        'bg-red-50 border-red-200 text-red-800',
  }[evaluation.verdict] || 'bg-slate-50 border-slate-200 text-slate-700'

  const verdictLabel = {
    excellent:         '✓ Excellent',
    good:              '✓ Good Answer',
    needs_improvement: '△ Needs Improvement',
    incomplete:        '✗ Incomplete',
  }[evaluation.verdict] || evaluation.verdict

  return (
    <div className="space-y-4">
      {/* Overall score */}
      <div className={`border rounded-xl p-4 ${verdictStyle}`}>
        <div className="flex items-center justify-between mb-1">
          <span className="font-semibold text-sm">{verdictLabel}</span>
          <span className="text-2xl font-bold">
            {evaluation.overall_score != null
              ? `${Math.round((evaluation.overall_score / 10) * 100)}%`
              : '—'}
          </span>
        </div>
        {evaluation.mock_mode && (
          <p className="text-xs opacity-70 mt-1">
            ⚠ Mock mode — this is example feedback, not IBM Granite output.
          </p>
        )}
      </div>

      {/* Rubric breakdown */}
      <div className="card">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">Score Breakdown</p>
        <div className="space-y-2.5">
          <RubricRow label="Technical Correctness"    score={evaluation.score_technical} />
          <RubricRow label="Relevance"                score={evaluation.score_relevance} />
          <RubricRow label="Conceptual Understanding" score={evaluation.score_understanding} />
          <RubricRow label="Completeness"             score={evaluation.score_completeness} />
          <RubricRow label="Communication Clarity"    score={evaluation.score_communication} />
        </div>
        <p className="text-xs text-slate-400 mt-3 leading-relaxed">
          {evaluation.score_disclaimer}
        </p>
      </div>

      {/* Strengths & weaknesses */}
      <div className="grid grid-cols-2 gap-3">
        {evaluation.strengths?.length > 0 && (
          <div className="card">
            <p className="text-xs font-semibold text-emerald-700 uppercase tracking-wide mb-2">Strengths</p>
            <ul className="space-y-1">
              {evaluation.strengths.map((s, i) => (
                <li key={i} className="text-sm text-slate-700 flex gap-2">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
                  {s}
                </li>
              ))}
            </ul>
          </div>
        )}
        {evaluation.weaknesses?.length > 0 && (
          <div className="card">
            <p className="text-xs font-semibold text-amber-700 uppercase tracking-wide mb-2">Weaknesses</p>
            <ul className="space-y-1">
              {evaluation.weaknesses.map((w, i) => (
                <li key={i} className="text-sm text-slate-700 flex gap-2">
                  <AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
                  {w}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Missing concepts */}
      {evaluation.missing_concepts?.length > 0 && (
        <div className="card">
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Missing Concepts</p>
          <div className="flex flex-wrap gap-2">
            {evaluation.missing_concepts.map((c, i) => (
              <span key={i} className="text-xs bg-red-50 border border-red-200 text-red-700 px-2 py-0.5 rounded">
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Better answer */}
      {evaluation.better_answer && (
        <div className="card">
          <button
            onClick={() => setShowSample(!showSample)}
            className="flex items-center gap-2 text-sm font-medium text-brand-600 hover:text-brand-700"
          >
            <Lightbulb className="w-4 h-4" />
            {showSample ? 'Hide' : 'View'} Improved Sample Answer
          </button>
          {showSample && (
            <div className="mt-3 p-3 bg-brand-50 rounded-lg text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">
              {evaluation.better_answer}
            </div>
          )}
        </div>
      )}

      {/* Next button */}
      <button
        onClick={onNext}
        className="btn-primary w-full flex items-center justify-center gap-2 py-3"
      >
        {isLast ? (
          <><CheckCircle className="w-5 h-5" /> View Full Results</>
        ) : (
          <><ChevronRight className="w-5 h-5" /> Next Question</>
        )}
      </button>
    </div>
  )
}

// ── Main Interview Screen ─────────────────────────────────────────────────────

function InterviewScreen({ initialState, onComplete }) {
  const [sessionState, setSessionState] = useState(initialState)
  const [phase, setPhase] = useState('asking') // 'asking' | 'evaluated'
  const [answer, setAnswer] = useState('')
  const [evaluation, setEvaluation] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [isLastAnswer, setIsLastAnswer] = useState(false)

  const session = sessionState
  const currentQ = session.current_question
  const questionNumber = session.current_question_index + 1
  const total = session.total_questions

  const handleSubmitAnswer = async () => {
    if (!answer.trim()) return
    setLoading(true)
    setError(null)
    try {
      const result = await submitAnswer(session.session_id, answer.trim())
      setEvaluation(result.evaluation)
      setIsLastAnswer(result.is_complete)
      setPhase('evaluated')
    } catch (err) {
      setError(err.message || 'Failed to evaluate answer.')
    } finally {
      setLoading(false)
    }
  }

  const handleNext = async () => {
    if (isLastAnswer) {
      // Complete the interview
      setLoading(true)
      try {
        const results = await completeInterview(session.session_id)
        onComplete(results)
      } catch (err) {
        setError(err.message || 'Failed to complete interview.')
        setLoading(false)
      }
    } else {
      // Advance to next question
      setLoading(true)
      setError(null)
      try {
        const nextState = await getNextQuestion(session.session_id)
        setSessionState(nextState)
        setAnswer('')
        setEvaluation(null)
        setPhase('asking')
      } catch (err) {
        setError(err.message || 'Failed to load next question.')
      } finally {
        setLoading(false)
      }
    }
  }

  const handleEndEarly = async () => {
    if (!window.confirm('End the interview now? Your answers so far will be saved.')) return
    setLoading(true)
    try {
      const results = await completeInterview(session.session_id)
      onComplete(results)
    } catch (err) {
      setError(err.message || 'Failed to end interview.')
      setLoading(false)
    }
  }

  // Progress bar
  const progress = Math.round((session.answered_questions / total) * 100)

  return (
    <div className="max-w-2xl mx-auto space-y-5">
      {/* Header bar */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 capitalize">
            {session.target_role.replace(/_/g, ' ')} Interview
          </h2>
          <p className="text-sm text-slate-500 capitalize">
            {session.question_type} · {session.difficulty} · {session.experience_level}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {session.average_score != null && (
            <div className="text-right">
              <p className="text-xs text-slate-400">Avg score</p>
              <ScoreBadge score={session.average_score} />
            </div>
          )}
          <button
            onClick={handleEndEarly}
            disabled={loading}
            className="text-xs text-slate-400 hover:text-red-500 transition-colors px-2 py-1 rounded border border-slate-200 hover:border-red-200"
          >
            End Early
          </button>
        </div>
      </div>

      {/* Progress bar */}
      <div>
        <div className="flex justify-between text-xs text-slate-400 mb-1">
          <span>{session.answered_questions} of {total} answered</span>
          <span>{progress}% complete</span>
        </div>
        <div className="w-full bg-slate-100 rounded-full h-2">
          <div
            className="bg-brand-600 h-2 rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 flex gap-2">
          <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {currentQ && (
        <QuestionCard
          question={currentQ}
          questionNumber={questionNumber}
          totalQuestions={total}
        />
      )}

      {phase === 'asking' && (
        <div className="card space-y-4">
          <label className="block text-sm font-medium text-slate-700">
            Your Answer
          </label>
          <textarea
            className="input w-full resize-none"
            rows={7}
            placeholder="Type your answer here. Be as detailed as you can — the AI will evaluate your written response."
            value={answer}
            onChange={e => setAnswer(e.target.value)}
            maxLength={5000}
            disabled={loading}
          />
          <div className="flex items-center justify-between flex-wrap gap-2">
            <span className="text-xs text-slate-400">{answer.length} / 5000 characters</span>
            <div className="flex items-center gap-3">
              {loading && (
                <span className="text-xs text-slate-400">IBM Granite is evaluating — 30–90 s…</span>
              )}
              <button
                onClick={handleSubmitAnswer}
                disabled={!answer.trim() || loading}
                className="btn-primary flex items-center gap-2"
              >
                {loading ? (
                  <><Loader2 className="w-4 h-4 animate-spin" /> Evaluating with Granite…</>
                ) : (
                  <><Target className="w-4 h-4" /> Submit Answer</>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {phase === 'evaluated' && evaluation && (
        <EvaluationPanel
          evaluation={evaluation}
          onNext={handleNext}
          isLast={isLastAnswer}
        />
      )}
    </div>
  )
}

// ── Page Root ─────────────────────────────────────────────────────────────────

export default function MockInterviewPage() {
  const { profileId, profileRole } = useProfileStore()
  const navigate = useNavigate()

  // phase: 'config' | 'interview'
  const [phase, setPhase] = useState('config')
  const [sessionState, setSessionState] = useState(null)

  const handleStart = (state) => {
    setSessionState(state)
    setPhase('interview')
  }

  const handleComplete = (results) => {
    // Navigate to results page with the session ID
    navigate(`/results/${results.session_id}`)
  }

  return (
    <div>
      {phase === 'config' && (
        <ConfigScreen
          profileId={profileId}
          profileRole={profileRole}
          onStart={handleStart}
        />
      )}
      {phase === 'interview' && sessionState && (
        <InterviewScreen
          initialState={sessionState}
          onComplete={handleComplete}
        />
      )}
    </div>
  )
}
