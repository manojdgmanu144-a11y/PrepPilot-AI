import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  Map, RefreshCw, AlertTriangle, ChevronDown, ChevronUp,
  CheckCircle, Circle, PlayCircle, Zap, BrainCircuit,
} from 'lucide-react'
import { useProfileStore } from '../../store/profileStore.js'
import { getRoadmap, generateRoadmap, updateRoadmapItemProgress } from '../../services/roadmapService.js'

const PRIORITY_STYLES = {
  high: 'bg-red-50 text-red-700 border-red-200',
  medium: 'bg-amber-50 text-amber-700 border-amber-200',
  low: 'bg-slate-100 text-slate-500 border-slate-200',
}

const STATUS_ICONS = {
  pending: Circle,
  in_progress: PlayCircle,
  completed: CheckCircle,
}

const STATUS_STYLES = {
  pending: 'text-slate-400',
  in_progress: 'text-blue-500',
  completed: 'text-emerald-500',
}

function ProgressBar({ completed, total }) {
  const pct = total === 0 ? 0 : Math.round((completed / total) * 100)
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 bg-slate-200 rounded-full h-2">
        <div
          className="bg-brand-500 rounded-full h-2 transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-slate-500 shrink-0">{pct}% complete</span>
    </div>
  )
}

function RoadmapCard({ item, onStatusChange }) {
  const [expanded, setExpanded] = useState(false)
  const [updating, setUpdating] = useState(false)
  const StatusIcon = STATUS_ICONS[item.status] || Circle

  const nextStatus = {
    pending: 'in_progress',
    in_progress: 'completed',
    completed: 'pending',
  }[item.status]

  const handleToggleStatus = async () => {
    setUpdating(true)
    try {
      await onStatusChange(item.id, nextStatus)
    } finally {
      setUpdating(false)
    }
  }

  return (
    <div className={`card transition-all ${item.status === 'completed' ? 'opacity-70' : ''}`}>
      <div className="flex items-start gap-3">
        {/* Status icon — click to cycle */}
        <button
          onClick={handleToggleStatus}
          disabled={updating}
          className={`mt-0.5 shrink-0 ${STATUS_STYLES[item.status]} hover:scale-110 transition-transform disabled:opacity-50`}
          title={`Mark as ${nextStatus.replace('_', ' ')}`}
        >
          <StatusIcon className="w-5 h-5" />
        </button>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className={`text-sm font-semibold ${item.status === 'completed' ? 'line-through text-slate-400' : 'text-slate-800'}`}>
                {item.topic}
              </h3>
              <span className={`text-xs px-1.5 py-0.5 rounded border font-medium ${PRIORITY_STYLES[item.priority]}`}>
                {item.priority}
              </span>
            </div>
            <button
              onClick={() => setExpanded((e) => !e)}
              className="text-slate-400 hover:text-slate-600 transition-colors shrink-0"
            >
              {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
          </div>

          {item.description && (
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">{item.description}</p>
          )}

          {/* Status badge */}
          <span className={`inline-block mt-2 text-xs px-2 py-0.5 rounded-full font-medium capitalize ${
            item.status === 'completed' ? 'bg-emerald-100 text-emerald-700'
            : item.status === 'in_progress' ? 'bg-blue-100 text-blue-700'
            : 'bg-slate-100 text-slate-500'
          }`}>
            {item.status.replace('_', ' ')}
          </span>
        </div>
      </div>

      {/* Expanded details */}
      {expanded && (
        <div className="mt-4 pl-8 space-y-3">
          {item.learning_objectives.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-600 mb-1.5">Learning Objectives</p>
              <ul className="space-y-1">
                {item.learning_objectives.map((obj, i) => (
                  <li key={i} className="text-xs text-slate-600 flex items-start gap-2">
                    <span className="text-brand-400 shrink-0 mt-0.5">•</span>
                    {obj}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {item.practice_questions.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-600 mb-1.5">Practice Questions</p>
              <ul className="space-y-2">
                {item.practice_questions.map((q, i) => (
                  <li key={i} className="text-xs text-slate-600 bg-slate-50 rounded-lg px-3 py-2 border border-slate-100">
                    {q}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function RoadmapPage() {
  const { profileId } = useProfileStore()
  const [roadmap, setRoadmap] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  const load = () => {
    if (!profileId) { setLoading(false); return }
    setLoading(true)
    setError(null)
    getRoadmap(profileId)
      .then(setRoadmap)
      .catch((err) => setError(err?.message || 'Failed to load roadmap.'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [profileId])

  const handleGenerate = async () => {
    setGenerating(true)
    setError(null)
    try {
      const data = await generateRoadmap(profileId)
      setRoadmap(data)
    } catch (err) {
      setError(err?.message || 'Failed to generate roadmap. Please try again.')
    } finally {
      setGenerating(false)
    }
  }

  const handleStatusChange = async (itemId, status) => {
    try {
      await updateRoadmapItemProgress(itemId, status)
      // Update local state without re-fetching
      setRoadmap((prev) => ({
        ...prev,
        items: prev.items.map((item) =>
          item.id === itemId ? { ...item, status } : item
        ),
        completed_count: prev.items.filter(
          (item) => (item.id === itemId ? status : item.status) === 'completed'
        ).length,
      }))
    } catch {
      setError('Failed to update item status.')
    }
  }

  if (!profileId) {
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <PageHeader />
        <div className="card border-dashed text-center py-10">
          <Map className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm text-slate-500">No profile loaded.</p>
          <Link to="/setup" className="btn-primary mt-4 inline-flex">Set Up Profile</Link>
        </div>
      </div>
    )
  }

  const hasItems = roadmap && roadmap.total_count > 0

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <PageHeader />
        <button
          onClick={handleGenerate}
          disabled={generating || loading}
          className="btn-primary flex items-center gap-2 text-sm shrink-0"
        >
          {generating ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Zap className="w-4 h-4" />
          )}
          {generating ? 'Generating…' : hasItems ? 'Regenerate' : 'Generate Roadmap'}
        </button>
      </div>

      {/* Mock mode disclaimer */}
      {roadmap?.mock_mode && roadmap?.mock_disclaimer && (
        <div className="flex items-start gap-2 px-4 py-3 rounded-lg border bg-amber-50 border-amber-200 text-amber-800 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          {roadmap.mock_disclaimer}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-lg border bg-red-50 border-red-200 text-red-700 text-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Loading skeleton */}
      {(loading || generating) && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card animate-pulse">
              <div className="flex items-start gap-3">
                <div className="w-5 h-5 rounded-full bg-slate-200 shrink-0 mt-0.5" />
                <div className="flex-1 space-y-2">
                  <div className="h-4 bg-slate-200 rounded w-48" />
                  <div className="h-3 bg-slate-200 rounded w-full" />
                  <div className="h-3 bg-slate-200 rounded w-3/4" />
                </div>
              </div>
            </div>
          ))}
          {generating && (
            <p className="text-xs text-slate-400 text-center">
              Analysing your skill gaps and building your roadmap…
            </p>
          )}
        </div>
      )}

      {/* Progress summary */}
      {!loading && !generating && hasItems && (
        <div className="card">
          <div className="flex items-center justify-between mb-3">
            <p className="text-sm font-semibold text-slate-700">Overall Progress</p>
            <span className="text-xs text-slate-500">
              {roadmap.completed_count} / {roadmap.total_count} items completed
            </span>
          </div>
          <ProgressBar completed={roadmap.completed_count} total={roadmap.total_count} />
          <p className="text-xs text-slate-400 mt-2">
            Click the status icon on each item to mark it as in progress or completed.
          </p>
        </div>
      )}

      {/* Roadmap items */}
      {!loading && !generating && hasItems && (
        <div className="space-y-3">
          {roadmap.items.map((item) => (
            <RoadmapCard key={item.id} item={item} onStatusChange={handleStatusChange} />
          ))}
        </div>
      )}

      {/* Empty state */}
      {!loading && !generating && !hasItems && (
        <div className="card border-dashed text-center py-10">
          <BrainCircuit className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm font-medium text-slate-500">No roadmap generated yet.</p>
          <p className="text-xs text-slate-400 mt-1">
            Click <strong>Generate Roadmap</strong> to create your personalised learning plan.
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Complete more interviews first to get a roadmap tailored to your specific gaps.
          </p>
        </div>
      )}

      {/* Nav footer */}
      {!loading && !generating && (
        <div className="flex gap-3 flex-wrap">
          <Link to="/skills" className="btn-secondary text-sm flex items-center gap-2">
            View Skill Gaps
          </Link>
          <Link to="/interview" className="btn-secondary text-sm flex items-center gap-2">
            Start a Mock Interview
          </Link>
        </div>
      )}
    </div>
  )
}

function PageHeader() {
  return (
    <div>
      <h1 className="text-xl font-bold text-slate-900">Learning Roadmap</h1>
      <p className="text-sm text-slate-500 mt-0.5">
        Your personalised learning plan — generated from your skill gap analysis.
      </p>
    </div>
  )
}
