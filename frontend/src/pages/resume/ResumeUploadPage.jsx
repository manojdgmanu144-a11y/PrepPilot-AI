import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload, FileText, CheckCircle2, AlertCircle, Loader2,
  X, ChevronDown, ChevronUp, ArrowRight, Trash2,
} from 'lucide-react'
import { resumeService } from '../../services/resumeService.js'
import { profileService } from '../../services/profileService.js'
import { useProfileStore } from '../../store/profileStore.js'

// ── Constants ─────────────────────────────────────────────────────────────────
const MAX_MB = 5
const ACCEPTED = 'application/pdf'

// ── Sub-components ────────────────────────────────────────────────────────────

function SkillTag({ label, onRemove }) {
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-brand-100 text-brand-700 text-xs font-medium">
      {label}
      {onRemove && (
        <button type="button" onClick={onRemove} className="hover:text-brand-900">
          <X className="w-3 h-3" />
        </button>
      )}
    </span>
  )
}

function SectionCard({ title, children, defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="card">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between text-left"
      >
        <h3 className="text-sm font-semibold text-slate-800">{title}</h3>
        {open ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
      </button>
      {open && <div className="mt-3">{children}</div>}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function ResumeUploadPage() {
  const navigate = useNavigate()
  const { profileId, updateHasResume } = useProfileStore()

  const [file, setFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadState, setUploadState] = useState('idle') // idle | uploading | extracted | applying | done | error
  const [errorMsg, setErrorMsg] = useState('')

  // Editable extracted data
  const [extracted, setExtracted] = useState(null)
  const [warnings, setWarnings] = useState([])

  // ── File selection ───────────────────────────────────────────────────────

  const validateFile = (f) => {
    if (!f) return 'No file selected.'
    if (f.type !== ACCEPTED && !f.name.toLowerCase().endsWith('.pdf')) {
      return 'Only PDF files are accepted.'
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      return `File is too large. Maximum size is ${MAX_MB} MB (file is ${(f.size / 1_048_576).toFixed(1)} MB).`
    }
    return null
  }

  const selectFile = (f) => {
    const err = validateFile(f)
    if (err) {
      setErrorMsg(err)
      setFile(null)
      return
    }
    setErrorMsg('')
    setFile(f)
    setUploadState('idle')
    setExtracted(null)
  }

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files?.[0]
    if (f) selectFile(f)
  }, [])

  const handleDragOver = (e) => { e.preventDefault(); setDragOver(true) }
  const handleDragLeave = () => setDragOver(false)

  // ── Upload ───────────────────────────────────────────────────────────────

  const handleUpload = async () => {
    if (!file) return
    if (!profileId) {
      setErrorMsg('No profile found. Please create your profile first.')
      return
    }

    setUploadState('uploading')
    setUploadProgress(0)
    setErrorMsg('')

    try {
      const res = await resumeService.upload(profileId, file, (pct) => setUploadProgress(pct))
      const { extracted: ext } = res.data

      setExtracted({
        name: ext.name || '',
        email: ext.email || '',
        education: ext.education || '',
        university: ext.university || '',
        skills: ext.skills || [],
        programming_languages: ext.programming_languages || [],
        projects: ext.projects || [],
        raw_text_length: ext.raw_text_length,
        extraction_warnings: ext.extraction_warnings || [],
      })
      setWarnings(ext.extraction_warnings || [])
      setUploadState('extracted')
    } catch (err) {
      setErrorMsg(err.message || 'Upload failed. Please try again.')
      setUploadState('error')
    }
  }

  // ── Apply to profile ─────────────────────────────────────────────────────

  const handleApply = async () => {
    if (!extracted || !profileId) return
    setUploadState('applying')

    try {
      await resumeService.apply(profileId, extracted)
      updateHasResume(true)
      setUploadState('done')
    } catch (err) {
      setErrorMsg(err.message || 'Failed to save resume data.')
      setUploadState('error')
    }
  }

  // ── Tag helpers ──────────────────────────────────────────────────────────

  const removeSkill = (skill) =>
    setExtracted((prev) => ({ ...prev, skills: prev.skills.filter((s) => s !== skill) }))

  const removeLang = (lang) =>
    setExtracted((prev) => ({ ...prev, programming_languages: prev.programming_languages.filter((l) => l !== lang) }))

  const removeProject = (idx) =>
    setExtracted((prev) => ({ ...prev, projects: prev.projects.filter((_, i) => i !== idx) }))

  // ── Guard: no profile ────────────────────────────────────────────────────

  if (!profileId) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card border-dashed text-center py-10">
          <AlertCircle className="w-10 h-10 text-amber-500 mx-auto mb-3" />
          <p className="text-sm font-medium text-slate-700">No profile found</p>
          <p className="text-xs text-slate-400 mt-1">Create your candidate profile before uploading a resume.</p>
          <button onClick={() => navigate('/setup')} className="btn-primary mt-4">Create Profile</button>
        </div>
      </div>
    )
  }

  // ── Done state ───────────────────────────────────────────────────────────

  if (uploadState === 'done') {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card text-center py-10">
          <CheckCircle2 className="w-12 h-12 text-green-500 mx-auto mb-3" />
          <h2 className="text-lg font-semibold text-slate-900 mb-1">Resume data saved!</h2>
          <p className="text-sm text-slate-500 mb-6">
            Your extracted skills and projects have been applied to your profile.
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <button onClick={() => navigate('/dashboard')} className="btn-primary">
              Go to Dashboard <ArrowRight className="w-4 h-4" />
            </button>
            <button onClick={() => { setUploadState('idle'); setFile(null); setExtracted(null) }} className="btn-secondary">
              Upload Another
            </button>
          </div>
        </div>
      </div>
    )
  }

  // ── Main render ──────────────────────────────────────────────────────────

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900">Resume Upload</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Upload your PDF resume to auto-extract skills, education and projects.
        </p>
      </div>

      {/* Upload zone */}
      <div className="card">
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors cursor-pointer ${
            dragOver
              ? 'border-brand-500 bg-brand-50'
              : file
              ? 'border-green-400 bg-green-50'
              : 'border-slate-300 hover:border-brand-400 hover:bg-slate-50'
          }`}
          onClick={() => document.getElementById('resume-file-input').click()}
        >
          <input
            id="resume-file-input"
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(e) => { if (e.target.files?.[0]) selectFile(e.target.files[0]) }}
          />

          {file ? (
            <div className="flex flex-col items-center gap-2">
              <FileText className="w-10 h-10 text-green-500" />
              <p className="font-medium text-slate-800">{file.name}</p>
              <p className="text-xs text-slate-500">{(file.size / 1024).toFixed(1)} KB</p>
              <button
                type="button"
                onClick={(e) => { e.stopPropagation(); setFile(null); setUploadState('idle'); setExtracted(null) }}
                className="text-xs text-red-500 hover:underline flex items-center gap-1"
              >
                <Trash2 className="w-3 h-3" /> Remove
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <Upload className="w-10 h-10 text-slate-400" />
              <p className="font-medium text-slate-700">Drop your PDF here or click to browse</p>
              <p className="text-xs text-slate-400">PDF only · Maximum {MAX_MB} MB</p>
            </div>
          )}
        </div>

        {/* Error */}
        {errorMsg && (
          <div className="mt-3 flex items-start gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-800">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
            {errorMsg}
          </div>
        )}

        {/* Upload progress */}
        {uploadState === 'uploading' && (
          <div className="mt-4">
            <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
              <span>Uploading and extracting…</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="w-full bg-slate-200 rounded-full h-2">
              <div
                className="bg-brand-600 h-2 rounded-full transition-all"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}

        {/* Upload button */}
        {file && uploadState === 'idle' && (
          <button onClick={handleUpload} className="btn-primary w-full mt-4 justify-center">
            Extract from Resume
          </button>
        )}
      </div>

      {/* Extraction warnings */}
      {warnings.length > 0 && (
        <div className="p-3 rounded-lg bg-amber-50 border border-amber-200">
          <p className="text-xs font-semibold text-amber-800 mb-1">Extraction Notes</p>
          <ul className="text-xs text-amber-700 space-y-0.5 list-disc list-inside">
            {warnings.map((w, i) => <li key={i}>{w}</li>)}
          </ul>
        </div>
      )}

      {/* Extracted data preview (editable) */}
      {extracted && uploadState !== 'done' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              Extracted Information
              <span className="ml-2 text-xs font-normal text-slate-400">({extracted.raw_text_length.toLocaleString()} characters extracted)</span>
            </h2>
          </div>

          {/* Basic info */}
          <SectionCard title="Detected Contact Info">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="label text-xs">Name</label>
                <input
                  className="input text-sm"
                  value={extracted.name}
                  onChange={(e) => setExtracted((p) => ({ ...p, name: e.target.value }))}
                  placeholder="Not detected"
                />
              </div>
              <div>
                <label className="label text-xs">Email</label>
                <input
                  className="input text-sm"
                  value={extracted.email}
                  onChange={(e) => setExtracted((p) => ({ ...p, email: e.target.value }))}
                  placeholder="Not detected"
                />
              </div>
            </div>
          </SectionCard>

          {/* Education */}
          <SectionCard title="Education">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="label text-xs">Degree</label>
                <input
                  className="input text-sm"
                  value={extracted.education}
                  onChange={(e) => setExtracted((p) => ({ ...p, education: e.target.value }))}
                  placeholder="Not detected"
                />
              </div>
              <div>
                <label className="label text-xs">Institution</label>
                <input
                  className="input text-sm"
                  value={extracted.university}
                  onChange={(e) => setExtracted((p) => ({ ...p, university: e.target.value }))}
                  placeholder="Not detected"
                />
              </div>
            </div>
          </SectionCard>

          {/* Skills */}
          <SectionCard title={`Technical Skills (${extracted.skills.length} detected)`}>
            {extracted.skills.length === 0 ? (
              <p className="text-xs text-slate-400">No technical skills detected.</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {extracted.skills.map((s) => (
                  <SkillTag key={s} label={s} onRemove={() => removeSkill(s)} />
                ))}
              </div>
            )}
          </SectionCard>

          {/* Languages */}
          <SectionCard title={`Programming Languages (${extracted.programming_languages.length} detected)`}>
            {extracted.programming_languages.length === 0 ? (
              <p className="text-xs text-slate-400">No programming languages detected.</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {extracted.programming_languages.map((l) => (
                  <SkillTag key={l} label={l} onRemove={() => removeLang(l)} />
                ))}
              </div>
            )}
          </SectionCard>

          {/* Projects */}
          <SectionCard title={`Projects (${extracted.projects.length} detected)`}>
            {extracted.projects.length === 0 ? (
              <p className="text-xs text-slate-400">No projects detected.</p>
            ) : (
              <div className="space-y-3">
                {extracted.projects.map((proj, idx) => (
                  <div key={idx} className="p-3 bg-slate-50 rounded-lg border border-slate-200 relative">
                    <button
                      type="button"
                      onClick={() => removeProject(idx)}
                      className="absolute top-2 right-2 text-slate-400 hover:text-red-500"
                    >
                      <X className="w-4 h-4" />
                    </button>
                    <p className="text-sm font-medium text-slate-800 pr-6">{proj.name}</p>
                    {proj.description && (
                      <p className="text-xs text-slate-500 mt-0.5">{proj.description}</p>
                    )}
                    {proj.tech?.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-1.5">
                        {proj.tech.map((t) => (
                          <span key={t} className="badge bg-slate-200 text-slate-600">{t}</span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </SectionCard>

          {/* Apply button */}
          <div className="flex gap-3">
            <button
              onClick={handleApply}
              disabled={uploadState === 'applying'}
              className="btn-primary flex-1 justify-center"
            >
              {uploadState === 'applying'
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Saving to Profile…</>
                : <>Save to Profile <ArrowRight className="w-4 h-4" /></>
              }
            </button>
            <button onClick={() => navigate('/setup')} className="btn-secondary">
              Edit Profile Instead
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
