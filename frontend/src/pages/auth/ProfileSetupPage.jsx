import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { BrainCircuit, ArrowRight, Plus, X, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react'
import { profileService } from '../../services/profileService.js'
import { useProfileStore } from '../../store/profileStore.js'

// ── Constants ─────────────────────────────────────────────────────────────────

const EXPERIENCE_LEVELS = [
  { value: 'beginner',     label: 'Beginner (0–1 year)' },
  { value: 'intermediate', label: 'Intermediate (1–3 years)' },
  { value: 'advanced',     label: 'Advanced (3+ years)' },
]

const TARGET_ROLES = [
  { value: 'software_developer', label: 'Software Developer' },
  { value: 'python_developer',   label: 'Python Developer' },
  { value: 'java_developer',     label: 'Java Developer' },
  { value: 'data_analyst',       label: 'Data Analyst' },
  { value: 'ai_ml_engineer',     label: 'AI / ML Engineer' },
]

const SUGGESTED_SKILLS = [
  'React', 'Node.js', 'FastAPI', 'Django', 'Spring Boot', 'Docker', 'Kubernetes',
  'AWS', 'Azure', 'Machine Learning', 'Deep Learning', 'NLP', 'Data Analysis',
  'REST API', 'GraphQL', 'Microservices', 'CI/CD', 'Git',
]

const SUGGESTED_LANGS = [
  'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'Go', 'Rust',
  'Kotlin', 'SQL', 'R', 'Bash', 'PHP',
]

// ── Sub-components ────────────────────────────────────────────────────────────

function TagInput({ tags, onAdd, onRemove, placeholder, suggestions = [] }) {
  const [input, setInput] = useState('')
  const [showSuggestions, setShowSuggestions] = useState(false)

  const filtered = suggestions.filter(
    (s) => s.toLowerCase().includes(input.toLowerCase()) && !tags.includes(s)
  )

  const addTag = (tag) => {
    const clean = tag.trim()
    if (clean && !tags.includes(clean)) {
      onAdd(clean)
    }
    setInput('')
    setShowSuggestions(false)
  }

  return (
    <div className="relative">
      <div className="flex flex-wrap gap-1.5 p-2 border border-slate-300 rounded-lg bg-white min-h-[42px] focus-within:ring-2 focus-within:ring-brand-500 focus-within:border-brand-500">
        {tags.map((tag) => (
          <span key={tag} className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-brand-100 text-brand-700 text-xs font-medium">
            {tag}
            <button type="button" onClick={() => onRemove(tag)} className="hover:text-brand-900">
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}
        <input
          className="flex-1 min-w-[120px] text-sm outline-none bg-transparent placeholder-slate-400"
          placeholder={tags.length === 0 ? placeholder : ''}
          value={input}
          onChange={(e) => { setInput(e.target.value); setShowSuggestions(true) }}
          onFocus={() => setShowSuggestions(true)}
          onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
          onKeyDown={(e) => {
            if ((e.key === 'Enter' || e.key === ',') && input.trim()) {
              e.preventDefault()
              addTag(input)
            }
            if (e.key === 'Backspace' && !input && tags.length > 0) {
              onRemove(tags[tags.length - 1])
            }
          }}
        />
      </div>

      {showSuggestions && filtered.length > 0 && (
        <div className="absolute z-10 mt-1 w-full bg-white border border-slate-200 rounded-lg shadow-lg max-h-40 overflow-y-auto">
          {filtered.slice(0, 10).map((s) => (
            <button
              key={s}
              type="button"
              onMouseDown={() => addTag(s)}
              className="w-full text-left px-3 py-1.5 text-sm text-slate-700 hover:bg-brand-50 hover:text-brand-700"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <p className="text-xs text-slate-400 mt-1">Type and press Enter, or click a suggestion above</p>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function ProfileSetupPage() {
  const navigate = useNavigate()
  const { profileId, setProfile } = useProfileStore()

  const [mode, setMode] = useState('create')   // 'create' | 'edit' | 'loading'
  const [status, setStatus] = useState(null)   // { type: 'success'|'error', message }
  const [submitting, setSubmitting] = useState(false)

  const [form, setForm] = useState({
    name: '',
    email: '',
    education: '',
    university: '',
    experience_level: 'beginner',
    target_role: 'software_developer',
    career_interests: '',
    skills: [],
    programming_languages: [],
    projects: [],
  })

  // If a profileId exists in store, load the existing profile for editing
  useEffect(() => {
    if (profileId) {
      setMode('loading')
      profileService
        .getById(profileId)
        .then((res) => {
          const p = res.data
          setForm({
            name: p.name,
            email: p.email,
            education: p.education || '',
            university: p.university || '',
            experience_level: p.experience_level,
            target_role: p.target_role,
            career_interests: p.career_interests || '',
            skills: p.skills || [],
            programming_languages: p.programming_languages || [],
            projects: p.projects || [],
          })
          setMode('edit')
        })
        .catch(() => {
          // Profile not found — start fresh
          setMode('create')
        })
    }
  }, [profileId])

  const set = (field, value) => setForm((prev) => ({ ...prev, [field]: value }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setStatus(null)

    try {
      let res
      if (mode === 'edit' && profileId) {
        // PATCH — exclude email (not patchable)
        const { email, ...patchData } = form
        res = await profileService.update(profileId, patchData)
      } else {
        res = await profileService.create(form)
      }
      setProfile(res.data)
      setStatus({ type: 'success', message: mode === 'edit' ? 'Profile updated successfully!' : 'Profile created successfully!' })
      setMode('edit')
      // Navigate to dashboard after a short delay
      setTimeout(() => navigate('/dashboard'), 1200)
    } catch (err) {
      setStatus({ type: 'error', message: err.message || 'Something went wrong. Please try again.' })
    } finally {
      setSubmitting(false)
    }
  }

  if (mode === 'loading') {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <Loader2 className="w-6 h-6 text-brand-600 animate-spin" />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50 py-10 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Logo header */}
        <div className="flex items-center gap-2.5 justify-center mb-8">
          <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center">
            <BrainCircuit className="w-5 h-5 text-white" />
          </div>
          <span className="font-semibold text-xl text-slate-900">PrepPilot AI</span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* ── Section: Basic Info ───────────────────────── */}
          <div className="card">
            <h2 className="text-base font-semibold text-slate-900 mb-4">
              {mode === 'edit' ? 'Edit Your Profile' : 'Create Your Profile'}
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="label">Full Name *</label>
                <input
                  className="input"
                  placeholder="e.g. Priya Sharma"
                  value={form.name}
                  onChange={(e) => set('name', e.target.value)}
                  required
                />
              </div>
              <div>
                <label className="label">Email Address *</label>
                <input
                  className="input"
                  type="email"
                  placeholder="you@example.com"
                  value={form.email}
                  onChange={(e) => set('email', e.target.value)}
                  required
                  disabled={mode === 'edit'}
                  title={mode === 'edit' ? 'Email cannot be changed after profile creation' : ''}
                />
              </div>
            </div>
          </div>

          {/* ── Section: Education ────────────────────────── */}
          <div className="card">
            <h2 className="text-base font-semibold text-slate-900 mb-4">Education</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="label">Highest Degree / Qualification</label>
                <input
                  className="input"
                  placeholder="e.g. B.Tech, MCA, B.Sc"
                  value={form.education}
                  onChange={(e) => set('education', e.target.value)}
                />
              </div>
              <div>
                <label className="label">University / Institution</label>
                <input
                  className="input"
                  placeholder="e.g. IIT Delhi, VIT University"
                  value={form.university}
                  onChange={(e) => set('university', e.target.value)}
                />
              </div>
            </div>
          </div>

          {/* ── Section: Career ───────────────────────────── */}
          <div className="card">
            <h2 className="text-base font-semibold text-slate-900 mb-4">Career Goals</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
              <div>
                <label className="label">Experience Level *</label>
                <select
                  className="input"
                  value={form.experience_level}
                  onChange={(e) => set('experience_level', e.target.value)}
                  required
                >
                  {EXPERIENCE_LEVELS.map((l) => (
                    <option key={l.value} value={l.value}>{l.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Target Job Role *</label>
                <select
                  className="input"
                  value={form.target_role}
                  onChange={(e) => set('target_role', e.target.value)}
                  required
                >
                  {TARGET_ROLES.map((r) => (
                    <option key={r.value} value={r.value}>{r.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="label">Career Interests</label>
              <textarea
                className="input resize-none"
                rows={3}
                placeholder="Briefly describe what you're looking for in your next role..."
                value={form.career_interests}
                onChange={(e) => set('career_interests', e.target.value)}
              />
            </div>
          </div>

          {/* ── Section: Skills ───────────────────────────── */}
          <div className="card">
            <h2 className="text-base font-semibold text-slate-900 mb-4">Technical Skills</h2>
            <div className="space-y-4">
              <div>
                <label className="label">Technical Skills & Frameworks</label>
                <TagInput
                  tags={form.skills}
                  onAdd={(t) => set('skills', [...form.skills, t])}
                  onRemove={(t) => set('skills', form.skills.filter((s) => s !== t))}
                  placeholder="Add skills (React, Docker, AWS…)"
                  suggestions={SUGGESTED_SKILLS}
                />
              </div>
              <div>
                <label className="label">Programming Languages</label>
                <TagInput
                  tags={form.programming_languages}
                  onAdd={(t) => set('programming_languages', [...form.programming_languages, t])}
                  onRemove={(t) => set('programming_languages', form.programming_languages.filter((s) => s !== t))}
                  placeholder="Add languages (Python, Java, SQL…)"
                  suggestions={SUGGESTED_LANGS}
                />
              </div>
            </div>
          </div>

          {/* ── Section: Projects ────────────────────────── */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-semibold text-slate-900">Projects</h2>
              <button
                type="button"
                onClick={() => set('projects', [...form.projects, { name: '', description: '', tech: [] }])}
                className="btn-secondary text-xs px-3 py-1.5"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Project
              </button>
            </div>

            {form.projects.length === 0 ? (
              <p className="text-sm text-slate-400 text-center py-4">
                No projects added yet. Click "Add Project" or upload your resume to auto-detect them.
              </p>
            ) : (
              <div className="space-y-4">
                {form.projects.map((project, idx) => (
                  <div key={idx} className="p-4 bg-slate-50 rounded-lg border border-slate-200 relative">
                    <button
                      type="button"
                      onClick={() => set('projects', form.projects.filter((_, i) => i !== idx))}
                      className="absolute top-3 right-3 text-slate-400 hover:text-red-500"
                    >
                      <X className="w-4 h-4" />
                    </button>
                    <div className="grid grid-cols-1 gap-3">
                      <div>
                        <label className="label text-xs">Project Name</label>
                        <input
                          className="input text-sm"
                          placeholder="e.g. E-Commerce Platform"
                          value={project.name}
                          onChange={(e) => {
                            const updated = [...form.projects]
                            updated[idx] = { ...updated[idx], name: e.target.value }
                            set('projects', updated)
                          }}
                        />
                      </div>
                      <div>
                        <label className="label text-xs">Description</label>
                        <textarea
                          className="input text-sm resize-none"
                          rows={2}
                          placeholder="Brief description of the project..."
                          value={project.description}
                          onChange={(e) => {
                            const updated = [...form.projects]
                            updated[idx] = { ...updated[idx], description: e.target.value }
                            set('projects', updated)
                          }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* ── Status feedback ───────────────────────────── */}
          {status && (
            <div className={`flex items-start gap-3 p-3 rounded-lg border text-sm ${
              status.type === 'success'
                ? 'bg-green-50 border-green-200 text-green-800'
                : 'bg-red-50 border-red-200 text-red-800'
            }`}>
              {status.type === 'success'
                ? <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
                : <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
              }
              {status.message}
            </div>
          )}

          {/* ── Actions ───────────────────────────────────── */}
          <div className="flex flex-col sm:flex-row gap-3">
            <button type="submit" disabled={submitting} className="btn-primary flex-1 justify-center">
              {submitting
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Saving…</>
                : <>{mode === 'edit' ? 'Update Profile' : 'Create Profile'} <ArrowRight className="w-4 h-4" /></>
              }
            </button>
            {mode === 'edit' && (
              <button
                type="button"
                onClick={() => navigate('/resume')}
                className="btn-secondary flex-1 justify-center"
              >
                Upload Resume
              </button>
            )}
            <button
              type="button"
              onClick={() => navigate('/dashboard')}
              className="btn-secondary justify-center sm:w-auto"
            >
              Dashboard
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
