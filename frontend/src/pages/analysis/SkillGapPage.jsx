import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'
import {
  CheckCircle, AlertTriangle, XCircle, TrendingUp, BookOpen, Map, RefreshCw,
} from 'lucide-react'
import { useProfileStore } from '../../store/profileStore.js'
import { getSkillGaps } from '../../services/analyticsService.js'

function Badge({ children, color = 'green' }) {
  const styles = {
    green: 'bg-emerald-50 text-emerald-700 border border-emerald-200',
    red: 'bg-red-50 text-red-700 border border-red-200',
    amber: 'bg-amber-50 text-amber-700 border border-amber-200',
    slate: 'bg-slate-100 text-slate-600 border border-slate-200',
  }
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${styles[color]}`}>
      {children}
    </span>
  )
}

function SectionCard({ title, icon: Icon, iconClass, children }) {
  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-4">
        <Icon className={`w-4 h-4 ${iconClass}`} />
        <h2 className="text-sm font-semibold text-slate-700">{title}</h2>
      </div>
      {children}
    </div>
  )
}

export default function SkillGapPage() {
  const { profileId } = useProfileStore()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = () => {
    if (!profileId) { setLoading(false); return }
    setLoading(true)
    setError(null)
    getSkillGaps(profileId)
      .then(setData)
      .catch((err) => setError(err?.response?.data?.detail || 'Failed to load skill gaps.'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [profileId])

  if (!profileId) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <PageHeader />
        <div className="card border-dashed text-center py-10">
          <AlertTriangle className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <p className="text-sm text-slate-500">No profile loaded.</p>
          <Link to="/setup" className="btn-primary mt-4 inline-flex">Set Up Profile</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <PageHeader />
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm" disabled={loading}>
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-lg border bg-red-50 border-red-200 text-red-700 text-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading && (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-4 bg-slate-200 rounded w-40 mb-4" />
              <div className="flex flex-wrap gap-2">
                {[1, 2, 3, 4].map((j) => (
                  <div key={j} className="h-6 bg-slate-200 rounded w-20" />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && data && (
        <>
          {/* Summary banner */}
          <div className="bg-slate-50 border border-slate-200 rounded-lg px-4 py-3 text-sm text-slate-600">
            Analysis for{' '}
            <span className="font-semibold text-slate-800 capitalize">
              {(data.target_role || 'your role').replace(/_/g, ' ')}
            </span>
            {' '}·{' '}
            {data.profile_skills.length > 0
              ? `${data.profile_skills.length} profile skills evaluated`
              : 'Add skills to your profile for personalised analysis'}
            {' '}·{' '}
            Gaps identified from your interview evaluations
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Strong skills */}
            <SectionCard
              title={`Strong Skills (${data.strong_skills.length})`}
              icon={CheckCircle}
              iconClass="text-emerald-500"
            >
              {data.strong_skills.length === 0 ? (
                <p className="text-sm text-slate-400">
                  No strong skills identified yet. Complete more interviews, or add skills to your profile.
                </p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {data.strong_skills.map((s) => (
                    <Badge key={s} color="green">{s}</Badge>
                  ))}
                </div>
              )}
            </SectionCard>

            {/* Weak skills */}
            <SectionCard
              title={`Weak Skills (${data.weak_skills.length})`}
              icon={AlertTriangle}
              iconClass="text-amber-500"
            >
              {data.weak_skills.length === 0 ? (
                <p className="text-sm text-slate-400">
                  No weak skills identified from your evaluations yet.
                </p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {data.weak_skills.map((s) => (
                    <Badge key={s} color="amber">{s}</Badge>
                  ))}
                </div>
              )}
            </SectionCard>
          </div>

          {/* Missing concepts */}
          <SectionCard
            title={`Missing Concepts from Evaluations (${data.missing_concepts.length})`}
            icon={XCircle}
            iconClass="text-red-400"
          >
            {data.missing_concepts.length === 0 ? (
              <p className="text-sm text-slate-400">
                No missing concepts identified yet. Complete more interviews to build this list.
              </p>
            ) : (
              <>
                <p className="text-xs text-slate-500 mb-3">
                  These concepts were flagged as missing or incomplete in your interview answers.
                  Prioritise studying these before your next session.
                </p>
                <div className="flex flex-wrap gap-2">
                  {data.missing_concepts.map((c) => (
                    <Badge key={c} color="red">{c}</Badge>
                  ))}
                </div>
              </>
            )}
          </SectionCard>

          {/* Weak topics chart */}
          {data.weak_topics.length > 0 && (
            <SectionCard
              title={`Low-Scoring Topics (avg score &lt; 6.5 / 10)`}
              icon={TrendingUp}
              iconClass="text-red-500"
            >
              <p className="text-xs text-slate-500 mb-4">
                Topics where your average answer score is below 6.5. These need focused study.
              </p>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart
                  data={data.weak_topics}
                  margin={{ top: 4, right: 8, bottom: 4, left: -20 }}
                  layout="vertical"
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis type="number" domain={[0, 10]} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="topic" tick={{ fontSize: 11 }} width={130} />
                  <Tooltip
                    formatter={(v, n, { payload }) => [
                      `${v.toFixed(1)} / 10 (${payload.frequency} answer${payload.frequency === 1 ? '' : 's'})`,
                      'Avg Score',
                    ]}
                  />
                  <Bar dataKey="avg_score" radius={[0, 4, 4, 0]}>
                    {data.weak_topics.map((entry) => (
                      <Cell
                        key={entry.topic}
                        fill={entry.avg_score < 4 ? '#ef4444' : entry.avg_score < 5.5 ? '#f97316' : '#f59e0b'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </SectionCard>
          )}

          {/* How gaps are identified */}
          <div className="card bg-blue-50 border-blue-200">
            <div className="flex items-start gap-3">
              <BookOpen className="w-4 h-4 text-blue-500 mt-0.5 shrink-0" />
              <div>
                <p className="text-sm font-semibold text-blue-800 mb-1">How gaps are identified</p>
                <ul className="text-xs text-blue-700 space-y-1">
                  <li>• <strong>Strong skills</strong> — profile skills that did not appear in any missing-concept list</li>
                  <li>• <strong>Weak skills</strong> — profile skills that the AI flagged as missing or incomplete in evaluations</li>
                  <li>• <strong>Missing concepts</strong> — concepts flagged by IBM Granite (or mock AI) in your answer evaluations</li>
                  <li>• <strong>Low-scoring topics</strong> — topics where your average answer score across sessions is below 6.5 / 10</li>
                </ul>
              </div>
            </div>
          </div>

          {/* CTA */}
          <div className="flex flex-wrap gap-3">
            <Link to="/roadmap" className="btn-primary flex items-center gap-2">
              <Map className="w-4 h-4" />
              Generate Learning Roadmap
            </Link>
            <Link to="/interview" className="btn-secondary flex items-center gap-2">
              <TrendingUp className="w-4 h-4" />
              Practice in Mock Interview
            </Link>
          </div>
        </>
      )}

      {!loading && data && data.profile_skills.length === 0 && data.weak_topics.length === 0 && data.missing_concepts.length === 0 && (
        <div className="card border-dashed text-center py-8">
          <AlertTriangle className="w-8 h-8 text-slate-300 mx-auto mb-3" />
          <p className="text-sm text-slate-500 font-medium">No gap data yet.</p>
          <p className="text-xs text-slate-400 mt-1">
            Complete at least one mock interview to build your skill gap analysis.
          </p>
          <Link to="/interview" className="btn-primary mt-4 inline-flex">Start a Mock Interview</Link>
        </div>
      )}
    </div>
  )
}

function PageHeader() {
  return (
    <div>
      <h1 className="text-xl font-bold text-slate-900">Skill Gap Analysis</h1>
      <p className="text-sm text-slate-500 mt-0.5">
        Discover your strengths and identify what to study next — derived from your interview evaluations.
      </p>
    </div>
  )
}
