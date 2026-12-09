import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  LineChart, Line, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'
import { BarChart3, BrainCircuit, TrendingUp, CheckCircle, Clock, AlertTriangle, ChevronRight } from 'lucide-react'
import { useProfileStore } from '../../store/profileStore.js'
import { getDashboardStats, getPerformanceData, getInterviewHistory } from '../../services/analyticsService.js'

const CATEGORY_COLORS = {
  technical: '#3b82f6',
  behavioural: '#8b5cf6',
  hr: '#10b981',
  project: '#f59e0b',
}

const SCORE_COLOR = (score) => {
  if (score >= 8) return '#10b981'
  if (score >= 6) return '#3b82f6'
  if (score >= 4) return '#f59e0b'
  return '#ef4444'
}

function StatCard({ label, value, sub, icon: Icon, color = 'brand' }) {
  const colorMap = {
    brand: 'text-brand-600 bg-brand-50',
    green: 'text-emerald-600 bg-emerald-50',
    amber: 'text-amber-600 bg-amber-50',
    violet: 'text-violet-600 bg-violet-50',
  }
  return (
    <div className="card flex items-start gap-4">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${colorMap[color]}`}>
        <Icon className="w-5 h-5" />
      </div>
      <div className="min-w-0">
        <p className="text-xs text-slate-500 font-medium uppercase tracking-wide">{label}</p>
        <p className="text-2xl font-bold text-slate-900 mt-0.5">{value}</p>
        {sub && <p className="text-xs text-slate-400 mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

export default function DashboardPage() {
  const { profileId, profileName } = useProfileStore()
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [perf, setPerf] = useState(null)
  const [history, setHistory] = useState(null)
  const [showFullHistory, setShowFullHistory] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!profileId) {
      setLoading(false)
      return
    }
    setLoading(true)
    setError(null)
    Promise.all([
      getDashboardStats(profileId),
      getPerformanceData(profileId),
    ])
      .then(([s, p]) => {
        setStats(s)
        setPerf(p)
      })
      .catch((err) => setError(err?.message || 'Failed to load analytics.'))
      .finally(() => setLoading(false))
  }, [profileId])

  // Load full history lazily when user expands
  useEffect(() => {
    if (!showFullHistory || !profileId || history) return
    getInterviewHistory(profileId)
      .then(setHistory)
      .catch(() => {/* silently ignore */ })
  }, [showFullHistory, profileId, history])

  if (!profileId) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">Your interview preparation overview.</p>
        </div>
        <div className="card border-dashed text-center py-10">
          <BrainCircuit className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm font-medium text-slate-500">No profile loaded.</p>
          <p className="text-xs text-slate-400 mt-1">Create your profile to see your analytics.</p>
          <Link to="/setup" className="btn-primary mt-4 inline-flex">Set Up Profile</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            {profileName ? `Welcome back, ${profileName}.` : 'Your interview preparation overview.'}
          </p>
        </div>
        <Link to="/interview" className="btn-primary text-sm">
          Start Interview
        </Link>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-lg border bg-red-50 border-red-200 text-red-700 text-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-3 bg-slate-200 rounded w-24 mb-3" />
              <div className="h-7 bg-slate-200 rounded w-16 mb-2" />
              <div className="h-3 bg-slate-200 rounded w-20" />
            </div>
          ))}
        </div>
      )}

      {/* Stats grid */}
      {!loading && stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Interviews"
            value={stats.total_sessions}
            sub={`${stats.completed_sessions} completed`}
            icon={CheckCircle}
            color="green"
          />
          <StatCard
            label="Questions Answered"
            value={stats.total_questions_answered}
            sub="Total across all sessions"
            icon={BrainCircuit}
            color="brand"
          />
          <StatCard
            label="Average Score"
            value={stats.average_score != null ? `${stats.average_score.toFixed(1)} / 10` : '—'}
            sub={stats.best_score != null ? `Best: ${stats.best_score.toFixed(1)}` : 'Complete an interview'}
            icon={TrendingUp}
            color="violet"
          />
          <StatCard
            label="In Progress"
            value={stats.total_sessions - stats.completed_sessions}
            sub="Sessions not yet finished"
            icon={Clock}
            color="amber"
          />
        </div>
      )}

      {/* Charts row */}
      {!loading && perf && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Score over time */}
          <div className="card">
            <h2 className="text-sm font-semibold text-slate-700 mb-4">Score Over Time</h2>
            {perf.scores_over_time.length === 0 ? (
              <EmptyChart message="Complete interviews to see score trends." />
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={perf.scores_over_time} margin={{ top: 4, right: 8, bottom: 4, left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(v) => [`${v.toFixed(1)} / 10`, 'Score']}
                    labelFormatter={(l) => `Date: ${l}`}
                  />
                  <Line
                    type="monotone"
                    dataKey="average_score"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    dot={{ r: 4, fill: '#3b82f6' }}
                    activeDot={{ r: 6 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Category performance */}
          <div className="card">
            <h2 className="text-sm font-semibold text-slate-700 mb-4">Performance by Category</h2>
            {perf.category_performance.length === 0 ? (
              <EmptyChart message="Answer questions across categories to see breakdown." />
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={perf.category_performance} margin={{ top: 4, right: 8, bottom: 4, left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(v, n, { payload }) => [
                      `${v.toFixed(1)} / 10 (${payload.count} questions)`,
                      'Avg Score',
                    ]}
                  />
                  <Bar dataKey="avg_score" radius={[4, 4, 0, 0]}>
                    {perf.category_performance.map((entry) => (
                      <Cell
                        key={entry.category}
                        fill={CATEGORY_COLORS[entry.category] || '#6b7280'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      )}

      {/* Recent sessions + Skill Gap CTA */}
      {!loading && stats && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Recent sessions table */}
          <div className="card lg:col-span-2">
            <h2 className="text-sm font-semibold text-slate-700 mb-3">Recent Sessions</h2>
            {stats.recent_sessions.length === 0 ? (
              <div className="text-center py-8">
                <BrainCircuit className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <p className="text-sm text-slate-400">No sessions yet.</p>
                <Link to="/interview" className="btn-primary mt-3 inline-flex text-xs">
                  Start a Mock Interview
                </Link>
              </div>
            ) : (
              <>
                <SessionTable
                  sessions={showFullHistory && history ? history.sessions : stats.recent_sessions}
                  onNavigate={(id) => navigate(`/results/${id}`)}
                />
                {stats.total_sessions > stats.recent_sessions.length && (
                  <button
                    onClick={() => setShowFullHistory(!showFullHistory)}
                    className="mt-3 text-xs text-brand-600 hover:text-brand-800 font-medium flex items-center gap-1"
                  >
                    {showFullHistory && history
                      ? `Show fewer (${stats.recent_sessions.length})`
                      : `View all ${stats.total_sessions} sessions`}
                    <ChevronRight className={`w-3 h-3 transition-transform ${showFullHistory ? 'rotate-90' : ''}`} />
                  </button>
                )}
              </>
            )}
          </div>

          {/* Quick links */}
          <div className="space-y-3">
            <Link
              to="/skills"
              className="card flex items-start gap-3 hover:border-brand-300 hover:bg-brand-50 transition-colors no-underline group"
            >
              <BarChart3 className="w-5 h-5 text-brand-500 mt-0.5 shrink-0" />
              <div>
                <p className="text-sm font-semibold text-slate-800 group-hover:text-brand-700">Skill Gap Analysis</p>
                <p className="text-xs text-slate-500 mt-0.5">
                  See where you need to improve and what concepts are missing.
                </p>
              </div>
            </Link>
            <Link
              to="/roadmap"
              className="card flex items-start gap-3 hover:border-violet-300 hover:bg-violet-50 transition-colors no-underline group"
            >
              <TrendingUp className="w-5 h-5 text-violet-500 mt-0.5 shrink-0" />
              <div>
                <p className="text-sm font-semibold text-slate-800 group-hover:text-violet-700">Learning Roadmap</p>
                <p className="text-xs text-slate-500 mt-0.5">
                  Your personalised learning plan generated from your interview data.
                </p>
              </div>
            </Link>
            <Link
              to="/interview"
              className="card flex items-start gap-3 hover:border-emerald-300 hover:bg-emerald-50 transition-colors no-underline group"
            >
              <BrainCircuit className="w-5 h-5 text-emerald-500 mt-0.5 shrink-0" />
              <div>
                <p className="text-sm font-semibold text-slate-800 group-hover:text-emerald-700">New Interview</p>
                <p className="text-xs text-slate-500 mt-0.5">
                  Start another mock interview session to practise and improve.
                </p>
              </div>
            </Link>
          </div>
        </div>
      )}

      {/* Empty state when no sessions at all */}
      {!loading && stats && stats.total_sessions === 0 && (
        <div className="card border-dashed text-center py-10">
          <BrainCircuit className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm font-medium text-slate-500">No interview sessions yet.</p>
          <p className="text-xs text-slate-400 mt-1">
            Complete a mock interview to populate your dashboard with real analytics.
          </p>
          <Link to="/interview" className="btn-primary mt-4 inline-flex">
            Start Your First Interview
          </Link>
        </div>
      )}
    </div>
  )
}

function EmptyChart({ message }) {
  return (
    <div className="h-[200px] flex items-center justify-center text-xs text-slate-400 text-center px-4">
      {message}
    </div>
  )
}

function SessionTable({ sessions, onNavigate }) {
  if (!sessions || sessions.length === 0) return null
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-slate-100">
            <th className="text-left pb-2 text-slate-400 font-medium">Role</th>
            <th className="text-left pb-2 text-slate-400 font-medium">Type</th>
            <th className="text-left pb-2 text-slate-400 font-medium">Score</th>
            <th className="text-left pb-2 text-slate-400 font-medium">Status</th>
            <th className="text-left pb-2 text-slate-400 font-medium">Date</th>
            <th className="text-left pb-2 text-slate-400 font-medium"></th>
          </tr>
        </thead>
        <tbody>
          {sessions.map((s) => (
            <tr key={s.session_id} className="border-b border-slate-50 last:border-0 hover:bg-slate-50 transition-colors">
              <td className="py-2 font-medium text-slate-700 capitalize">
                {s.target_role.replace(/_/g, ' ')}
              </td>
              <td className="py-2 text-slate-500 capitalize">{s.question_type}</td>
              <td className="py-2">
                {s.average_score != null ? (
                  <span className="font-semibold" style={{ color: SCORE_COLOR(s.average_score) }}>
                    {s.average_score.toFixed(1)}
                  </span>
                ) : (
                  <span className="text-slate-300">—</span>
                )}
              </td>
              <td className="py-2">
                <span className={`badge capitalize ${
                  s.status === 'completed'
                    ? 'bg-green-100 text-green-700'
                    : s.status === 'in_progress'
                    ? 'bg-blue-100 text-blue-700'
                    : 'bg-slate-100 text-slate-500'
                }`}>
                  {s.status.replace(/_/g, ' ')}
                </span>
              </td>
              <td className="py-2 text-slate-400">
                {new Date(s.created_at).toLocaleDateString()}
              </td>
              <td className="py-2">
                {s.status === 'completed' && (
                  <button
                    onClick={() => onNavigate(s.session_id)}
                    className="text-brand-600 hover:text-brand-800 font-medium"
                    title="View results"
                  >
                    <ChevronRight className="w-3 h-3" />
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
