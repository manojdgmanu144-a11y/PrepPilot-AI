import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  BrainCircuit, Sparkles, ChevronDown, ChevronUp, Loader2,
  AlertCircle, CheckCircle2, AlertTriangle, MessageSquare,
  Star, TrendingUp, ArrowRight, RotateCcw, Database, FileText,
} from 'lucide-react'
import { aiService } from '../../services/aiService.js'
import { knowledgeService } from '../../services/knowledgeService.js'
import { profileService } from '../../services/profileService.js'
import { useProfileStore } from '../../store/profileStore.js'

// ── Constants ─────────────────────────────────────────────────────────────────

const QUESTION_TYPES = [
  { value: 'technical',   label: 'Technical',    color: 'bg-blue-100 text-blue-700' },
  { value: 'behavioural', label: 'Behavioural',  color: 'bg-purple-100 text-purple-700' },
  { value: 'hr',          label: 'HR',           color: 'bg-green-100 text-green-700' },
  { value: 'project',     label: 'Project-Based',color: 'bg-orange-100 text-orange-700' },
]

const EXPERIENCE_LEVELS = [
  { value: 'beginner',     label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced',     label: 'Advanced' },
]

const NUM_OPTIONS = [3, 5, 7, 10]

const VERDICT_CONFIG = {
  excellent:        { color: 'text-green-700',  bg: 'bg-green-50',  border: 'border-green-200',  label: 'Excellent' },
  good:             { color: 'text-blue-700',   bg: 'bg-blue-50',   border: 'border-blue-200',   label: 'Good' },
  needs_improvement:{ color: 'text-amber-700',  bg: 'bg-amber-50',  border: 'border-amber-200',  label: 'Needs Improvement' },
  incomplete:       { color: 'text-red-700',    bg: 'bg-red-50',    border: 'border-red-200',    label: 'Incomplete' },
}

// ── Sub-components ────────────────────────────────────────────────────────────

function MockModeBanner({ warning }) {
  if (!warning) return null
  return (
    <div className="flex items-start gap-3 p-3 rounded-lg bg-amber-50 border border-amber-300">
      <AlertTriangle className="w-4 h-4 text-amber-600 mt-0.5 shrink-0" />
      <p className="text-xs text-amber-800 font-medium">{warning}</p>
    </div>
  )
}

function ScoreBar({ label, score }) {
  const pct = Math.round((score / 10) * 100)
  const color = pct >= 70 ? 'bg-green-500' : pct >= 45 ? 'bg-amber-500' : 'bg-red-500'
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-600 mb-1">
        <span>{label}</span>
        <span className="font-medium">{score.toFixed(1)} / 10</span>
      </div>
      <div className="w-full bg-slate-200 rounded-full h-1.5">
        <div className={`${color} h-1.5 rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function QuestionCard({ q, index, onEvaluate }) {
  const [expanded, setExpanded] = useState(false)
  const [showAnswer, setShowAnswer] = useState(false)
  const [answerText, setAnswerText] = useState('')
  const [evaluating, setEvaluating] = useState(false)
  const [evaluation, setEvaluation] = useState(null)
  const [evalError, setEvalError] = useState('')

  const typeConfig = QUESTION_TYPES.find((t) => t.value === q.category) || QUESTION_TYPES[0]

  const handleEvaluate = async () => {
    if (!answerText.trim()) return
    setEvaluating(true)
    setEvalError('')
    try {
      const result = await onEvaluate(q.question, answerText, q.category)
      setEvaluation(result)
    } catch (err) {
      setEvalError(err.message || 'Evaluation failed. Please try again.')
    } finally {
      setEvaluating(false)
    }
  }

  const verdict = evaluation ? (VERDICT_CONFIG[evaluation.verdict] || VERDICT_CONFIG.good) : null

  return (
    <div className="card border border-slate-200 hover:border-brand-300 transition-colors">
      {/* Header */}
      <div
        className="flex items-start gap-3 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="w-7 h-7 rounded-full bg-brand-100 text-brand-700 text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
          {index + 1}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap gap-1.5 mb-1.5">
            <span className={`badge ${typeConfig.color}`}>{typeConfig.label}</span>
            <span className="badge bg-slate-100 text-slate-600 capitalize">{q.difficulty}</span>
          </div>
          <p className="text-sm font-medium text-slate-900 leading-snug">{q.question}</p>
        </div>
        {expanded
          ? <ChevronUp className="w-4 h-4 text-slate-400 shrink-0 mt-1" />
          : <ChevronDown className="w-4 h-4 text-slate-400 shrink-0 mt-1" />
        }
      </div>

      {/* Expanded body */}
      {expanded && (
        <div className="mt-4 space-y-4 border-t border-slate-100 pt-4">
          {/* Key points */}
          {q.key_points?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">Key Points to Cover</p>
              <ul className="space-y-1">
                {q.key_points.map((pt, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-700">
                    <CheckCircle2 className="w-3.5 h-3.5 text-brand-500 mt-0.5 shrink-0" />
                    {pt}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Sample answer toggle */}
          <div>
            <button
              onClick={() => setShowAnswer(!showAnswer)}
              className="text-xs text-brand-600 hover:text-brand-800 font-medium underline underline-offset-2"
            >
              {showAnswer ? 'Hide Sample Answer' : 'Show Sample Answer'}
            </button>
            {showAnswer && q.sample_answer && (
              <div className="mt-2 p-3 bg-slate-50 rounded-lg border border-slate-200">
                <p className="text-xs text-slate-500 mb-1 font-semibold">Sample Answer</p>
                <p className="text-sm text-slate-700 leading-relaxed">{q.sample_answer}</p>
              </div>
            )}
          </div>

          {/* Tips */}
          {q.tips && (
            <div className="p-3 bg-brand-50 rounded-lg border border-brand-100">
              <p className="text-xs text-brand-700 font-semibold mb-0.5">Preparation Tip</p>
              <p className="text-xs text-brand-700 leading-relaxed">{q.tips}</p>
            </div>
          )}

          {/* Practice your answer */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">Practice Your Answer</p>
            <textarea
              className="input text-sm resize-none w-full"
              rows={4}
              placeholder="Type your answer here and click Evaluate to get AI feedback…"
              value={answerText}
              onChange={(e) => setAnswerText(e.target.value)}
            />
            <div className="flex gap-2 mt-2">
              <button
                onClick={handleEvaluate}
                disabled={evaluating || !answerText.trim()}
                className="btn-primary text-xs px-3 py-1.5"
              >
                {evaluating
                  ? <><Loader2 className="w-3 h-3 animate-spin" /> Evaluating…</>
                  : <><Star className="w-3 h-3" /> Evaluate My Answer</>
                }
              </button>
              {evaluation && (
                <button
                  onClick={() => { setEvaluation(null); setAnswerText('') }}
                  className="btn-secondary text-xs px-3 py-1.5"
                >
                  <RotateCcw className="w-3 h-3" /> Try Again
                </button>
              )}
            </div>
            {evalError && (
              <p className="text-xs text-red-600 mt-1 flex items-center gap-1">
                <AlertCircle className="w-3 h-3" /> {evalError}
              </p>
            )}
          </div>

          {/* Evaluation result */}
          {evaluation && (
            <div className={`p-4 rounded-lg border ${verdict.bg} ${verdict.border} space-y-3`}>
              {/* Verdict + score */}
              <div className="flex items-center justify-between">
                <span className={`text-sm font-bold ${verdict.color}`}>{verdict.label}</span>
                <span className={`text-lg font-bold ${verdict.color}`}>
                  {evaluation.overall_score.toFixed(1)} / 10
                </span>
              </div>

              {/* Mock warning if present */}
              {evaluation.mock_warning && (
                <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">
                  {evaluation.mock_warning}
                </div>
              )}

              {/* Score breakdown */}
              <div className="space-y-1.5">
                <ScoreBar label="Technical Correctness" score={evaluation.scores.technical_correctness} />
                <ScoreBar label="Relevance" score={evaluation.scores.relevance} />
                <ScoreBar label="Conceptual Understanding" score={evaluation.scores.conceptual_understanding} />
                <ScoreBar label="Completeness" score={evaluation.scores.completeness} />
                <ScoreBar label="Communication Clarity" score={evaluation.scores.communication_clarity} />
              </div>

              {/* Strengths */}
              {evaluation.strengths?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-600 mb-1">✅ Strengths</p>
                  <ul className="text-xs text-slate-700 space-y-0.5 list-disc list-inside">
                    {evaluation.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              )}

              {/* Weaknesses */}
              {evaluation.weaknesses?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-600 mb-1">⚠️ Areas to Improve</p>
                  <ul className="text-xs text-slate-700 space-y-0.5 list-disc list-inside">
                    {evaluation.weaknesses.map((w, i) => <li key={i}>{w}</li>)}
                  </ul>
                </div>
              )}

              {/* Missing concepts */}
              {evaluation.missing_concepts?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-600 mb-1">📚 Missing Concepts</p>
                  <div className="flex flex-wrap gap-1">
                    {evaluation.missing_concepts.map((c, i) => (
                      <span key={i} className="badge bg-red-100 text-red-700">{c}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Improved answer */}
              {evaluation.improved_answer && (
                <div>
                  <p className="text-xs font-semibold text-slate-600 mb-1">💡 Suggested Improved Answer</p>
                  <p className="text-xs text-slate-700 leading-relaxed bg-white/60 rounded p-2 border border-slate-200">
                    {evaluation.improved_answer}
                  </p>
                </div>
              )}

              {/* Disclaimer */}
              <p className="text-xs text-slate-400 italic">{evaluation.score_disclaimer}</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── Source citations ──────────────────────────────────────────────────────────

function SourceCitations({ sources }) {
  if (!sources || sources.length === 0) return null
  return (
    <div className="card bg-blue-50 border-blue-200">
      <div className="flex items-center gap-2 mb-2.5">
        <Database className="w-3.5 h-3.5 text-blue-600" />
        <p className="text-xs font-semibold text-blue-800">RAG Knowledge Sources</p>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {sources.map((s, i) => (
          <span
            key={i}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-white border border-blue-200 text-xs text-blue-700"
            title={s.topic || s.source || ''}
          >
            <FileText className="w-2.5 h-2.5" />
            {s.title ? s.title.split('—')[0].trim() : s.source}
            <span className="text-blue-400 ml-0.5">({Math.round((s.relevance_score || 0) * 100)}%)</span>
          </span>
        ))}
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function InterviewPrepPage() {
  const navigate = useNavigate()
  const { profileId, profileRole } = useProfileStore()

  const [aiStatus, setAiStatus] = useState(null)
  const [profile, setProfile] = useState(null)

  // Form state
  const [questionType, setQuestionType] = useState('technical')
  const [experienceLevel, setExperienceLevel] = useState('beginner')
  const [numQuestions, setNumQuestions] = useState(5)
  const [topicHint, setTopicHint] = useState('')
  const [useRag, setUseRag] = useState(true)

  // Result state
  const [questions, setQuestions] = useState([])
  const [generating, setGenerating] = useState(false)
  const [genError, setGenError] = useState('')
  const [mockWarning, setMockWarning] = useState(null)
  const [ragSources, setRagSources] = useState([])
  const [ragGrounded, setRagGrounded] = useState(false)
  const [modelId, setModelId] = useState(null)

  // Load AI status and profile on mount
  useEffect(() => {
    aiService.getStatus().then((r) => setAiStatus(r.data)).catch(() => {})
    if (profileId) {
      profileService.getById(profileId).then((r) => {
        setProfile(r.data)
        if (r.data.experience_level) setExperienceLevel(r.data.experience_level)
      }).catch(() => {})
    }
  }, [profileId])

  const handleGenerate = async () => {
    setGenerating(true)
    setGenError('')
    setQuestions([])
    setMockWarning(null)
    setRagSources([])
    setRagGrounded(false)
    setModelId(null)

    const targetRole = profile?.target_role || profileRole || 'software_developer'
    const skills = profile?.skills || []

    try {
      let qs, mockMode, mockWarn, sources, grounded, mid

      if (useRag) {
        // Use RAG-grounded endpoint
        const r = await knowledgeService.ragGenerate({
          target_role: targetRole,
          experience_level: experienceLevel,
          question_type: questionType,
          skills,
          num_questions: numQuestions,
          topic_hint: topicHint.trim() || null,
          use_rag: true,
        })
        const data = r.data
        qs = data.questions
        mockMode = data.mock_mode
        mockWarn = data.mock_warning
        sources = data.sources || []
        grounded = data.retrieval_grounded || false
        mid = data.model_id
      } else {
        // Use standard AI endpoint
        const r = await aiService.generateQuestions({
          target_role: targetRole,
          experience_level: experienceLevel,
          question_type: questionType,
          skills,
          num_questions: numQuestions,
          topic_hint: topicHint.trim() || null,
        })
        const data = r.data
        qs = data.questions
        mockMode = data.mock_mode
        mockWarn = data.mock_warning
        sources = []
        grounded = false
        mid = data.model_id
      }

      setQuestions(qs)
      setRagSources(sources)
      setRagGrounded(grounded)
      setModelId(mid)
      if (mockMode && mockWarn) setMockWarning(mockWarn)
    } catch (err) {
      setGenError(err.message || 'Failed to generate questions. Please try again.')
    } finally {
      setGenerating(false)
    }
  }

  const handleEvaluate = async (question, answer, qType) => {
    const res = await aiService.evaluateAnswer({
      question,
      candidate_answer: answer,
      question_type: qType,
      experience_level: experienceLevel,
      target_role: profile?.target_role || profileRole || 'software_developer',
    })
    return res.data
  }

  // ── Guard: no profile ────────────────────────────────────────────────────

  if (!profileId) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card border-dashed text-center py-10">
          <AlertCircle className="w-10 h-10 text-amber-500 mx-auto mb-3" />
          <p className="text-sm font-medium text-slate-700">Profile required</p>
          <p className="text-xs text-slate-400 mt-1">Create your profile first to generate personalised questions.</p>
          <button onClick={() => navigate('/setup')} className="btn-primary mt-4">Create Profile</button>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900">Interview Preparation</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Generate personalised questions and practise your answers with AI feedback.
        </p>
      </div>

      {/* AI status badge */}
      {aiStatus && (
        <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-lg border ${
          aiStatus.ai_mock_mode
            ? 'bg-amber-50 border-amber-200 text-amber-700'
            : 'bg-green-50 border-green-200 text-green-700'
        }`}>
          <BrainCircuit className="w-3.5 h-3.5" />
          {aiStatus.ai_mock_mode
            ? `Mock Mode — IBM Granite not connected. Set AI_MOCK_MODE=false and configure credentials to use real AI.`
            : `IBM Granite active — Model: ${aiStatus.granite_model_id}`
          }
        </div>
      )}

      {/* Config panel */}
      <div className="card">
        <h2 className="text-base font-semibold text-slate-900 mb-4">Generate Questions</h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
          {/* Question type */}
          <div>
            <label className="label">Question Type</label>
            <select className="input" value={questionType} onChange={(e) => setQuestionType(e.target.value)}>
              {QUESTION_TYPES.map((t) => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>

          {/* Experience level */}
          <div>
            <label className="label">Difficulty</label>
            <select className="input" value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)}>
              {EXPERIENCE_LEVELS.map((l) => (
                <option key={l.value} value={l.value}>{l.label}</option>
              ))}
            </select>
          </div>

          {/* Number of questions */}
          <div>
            <label className="label">Questions</label>
            <select className="input" value={numQuestions} onChange={(e) => setNumQuestions(Number(e.target.value))}>
              {NUM_OPTIONS.map((n) => (
                <option key={n} value={n}>{n} questions</option>
              ))}
            </select>
          </div>

          {/* Topic hint */}
          <div>
            <label className="label">Focus Topic (optional)</label>
            <input
              className="input"
              placeholder="e.g. Data Structures"
              value={topicHint}
              onChange={(e) => setTopicHint(e.target.value)}
            />
          </div>
        </div>

        {/* Profile skills preview */}
        {profile?.skills?.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-4">
            <span className="text-xs text-slate-400 mr-1">Skills used:</span>
            {profile.skills.slice(0, 8).map((s) => (
              <span key={s} className="badge bg-brand-100 text-brand-700">{s}</span>
            ))}
            {profile.skills.length > 8 && (
              <span className="text-xs text-slate-400">+{profile.skills.length - 8} more</span>
            )}
          </div>
        )}

        {/* RAG toggle */}
        <div className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 border border-slate-200 mb-3">
          <button
            type="button"
            role="switch"
            aria-checked={useRag}
            onClick={() => setUseRag(!useRag)}
            className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors ${
              useRag ? 'bg-brand-600' : 'bg-slate-300'
            }`}
          >
            <span className={`pointer-events-none inline-block h-4 w-4 rounded-full bg-white shadow-sm transform transition-transform ${
              useRag ? 'translate-x-4' : 'translate-x-0'
            }`} />
          </button>
          <div className="flex-1">
            <p className="text-xs font-semibold text-slate-700">
              RAG-Grounded Generation
              {useRag && <span className="ml-1.5 text-brand-600">(recommended)</span>}
            </p>
            <p className="text-xs text-slate-400 mt-0.5">
              {useRag
                ? 'Questions are generated using retrieved knowledge base context. Source citations shown below.'
                : 'Questions are generated from IBM Granite without knowledge base context.'}
            </p>
          </div>
          <Database className={`w-4 h-4 shrink-0 ${useRag ? 'text-brand-500' : 'text-slate-300'}`} />
        </div>

        {genError && (
          <div className="flex items-start gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-800 mb-3">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
            {genError}
          </div>
        )}

        <div className="flex items-center gap-3 flex-wrap">
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="btn-primary"
          >
            {generating
              ? <><Loader2 className="w-4 h-4 animate-spin" /> Generating{useRag ? ' with RAG' : ''}…</>
              : <><Sparkles className="w-4 h-4" /> Generate Questions</>
            }
          </button>
          {generating && (
            <p className="text-xs text-slate-400">
              IBM Granite is generating — this may take 30–90 s.
            </p>
          )}
        </div>
      </div>

      {/* Mock mode warning */}
      {mockWarning && <MockModeBanner warning={mockWarning} />}

      {/* RAG source citations */}
      {ragGrounded && ragSources.length > 0 && (
        <SourceCitations sources={ragSources} />
      )}

      {/* Generation metadata */}
      {questions.length > 0 && modelId && !mockWarning && (
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <BrainCircuit className="w-3 h-3" />
          Generated by {modelId}
          {ragGrounded && <span className="text-brand-500 font-medium ml-1">· RAG-grounded</span>}
        </div>
      )}

      {/* Questions */}
      {questions.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              {questions.length} Question{questions.length !== 1 ? 's' : ''} Generated
            </h2>
            <button onClick={handleGenerate} className="btn-secondary text-xs px-3 py-1.5">
              <RotateCcw className="w-3 h-3" /> Regenerate
            </button>
          </div>

          {questions.map((q, idx) => (
            <QuestionCard key={idx} q={q} index={idx} onEvaluate={handleEvaluate} />
          ))}
        </div>
      )}

      {/* Empty state before generation */}
      {questions.length === 0 && !generating && !genError && (
        <div className="card border-dashed text-center py-10">
          <MessageSquare className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm text-slate-500">
            Click "Generate Questions" to get personalised interview questions.
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Questions are tailored to your profile, skills and selected difficulty.
          </p>
        </div>
      )}
    </div>
  )
}
