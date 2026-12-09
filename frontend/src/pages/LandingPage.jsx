import { useNavigate } from 'react-router-dom'
import {
  BrainCircuit,
  FileText,
  MessageSquare,
  BarChart3,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Layers,
} from 'lucide-react'

const features = [
  {
    icon: FileText,
    title: 'Smart Resume Analysis',
    description:
      'Upload your PDF resume and let AI extract your skills, projects and experience automatically.',
  },
  {
    icon: BrainCircuit,
    title: 'Personalised Question Generation',
    description:
      'IBM Granite generates tailored technical, HR and behavioural questions based on your target role and experience.',
  },
  {
    icon: MessageSquare,
    title: 'AI Mock Interviews',
    description:
      'Practice with one-at-a-time questions, submit answers and receive instant AI-powered evaluation and feedback.',
  },
  {
    icon: BarChart3,
    title: 'Skill Gap Analysis',
    description:
      'See exactly where you stand against your target role and get a personalised preparation roadmap.',
  },
  {
    icon: Layers,
    title: 'RAG Knowledge Base',
    description:
      'Answers are grounded in a structured knowledge base covering DSA, DBMS, OS, Networks, and role-specific content.',
  },
  {
    icon: Cpu,
    title: 'Powered by IBM Granite',
    description:
      'Built on IBM watsonx.ai with Granite LLMs — enterprise-grade AI for a reliable preparation experience.',
  },
]

const roles = [
  'Software Developer',
  'Python Developer',
  'Java Developer',
  'Data Analyst',
  'AI/ML Engineer',
]

const highlights = [
  'Personalised question sets per job role',
  'Transparent rubric-based answer scoring',
  'Adaptive difficulty during mock sessions',
  'Progress tracking dashboard with charts',
]

export default function LandingPage() {
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-white">
      {/* ── Navigation ───────────────────────────────────────── */}
      <header className="border-b border-slate-100 bg-white/80 backdrop-blur-sm sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
              <BrainCircuit className="w-5 h-5 text-white" />
            </div>
            <span className="font-semibold text-slate-900 tracking-tight">PrepPilot AI</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/dashboard')}
              className="text-sm text-slate-600 hover:text-slate-900 font-medium transition-colors"
            >
              Dashboard
            </button>
            <button onClick={() => navigate('/setup')} className="btn-primary">
              Get Started
            </button>
          </div>
        </div>
      </header>

      {/* ── Hero ─────────────────────────────────────────────── */}
      <section className="max-w-6xl mx-auto px-6 pt-20 pb-16 text-center">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-brand-50 border border-brand-200 text-brand-700 text-xs font-medium mb-6">
          <Cpu className="w-3.5 h-3.5" />
          IBM SkillsBuild · Problem Statement #22 · Powered by IBM Granite
        </div>

        <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 leading-tight tracking-tight mb-5">
          Ace Your Next Interview<br />
          <span className="text-brand-600">with AI-Powered Preparation</span>
        </h1>

        <p className="text-lg text-slate-600 max-w-2xl mx-auto mb-8 leading-relaxed">
          PrepPilot AI understands your resume, your skills and your target role — then generates
          personalised questions, evaluates your answers and builds a roadmap to get you interview-ready.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-3 mb-12">
          <button onClick={() => navigate('/setup')} className="btn-primary text-base px-6 py-3">
            Start Preparing
            <ArrowRight className="w-4 h-4" />
          </button>
          <button onClick={() => navigate('/dashboard')} className="btn-secondary text-base px-6 py-3">
            View Dashboard
          </button>
        </div>

        {/* Role pills */}
        <div className="flex flex-wrap justify-center gap-2">
          {roles.map((role) => (
            <span key={role} className="badge bg-slate-100 text-slate-700 px-3 py-1 text-sm">
              {role}
            </span>
          ))}
        </div>
      </section>

      {/* ── Highlights strip ─────────────────────────────────── */}
      <section className="bg-brand-600 py-10">
        <div className="max-w-6xl mx-auto px-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {highlights.map((item) => (
            <div key={item} className="flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-brand-200 mt-0.5 shrink-0" />
              <span className="text-sm text-brand-50 leading-snug">{item}</span>
            </div>
          ))}
        </div>
      </section>

      {/* ── Features grid ────────────────────────────────────── */}
      <section className="max-w-6xl mx-auto px-6 py-20">
        <h2 className="text-2xl font-bold text-slate-900 text-center mb-2">
          Everything You Need to Prepare
        </h2>
        <p className="text-slate-500 text-center mb-10 text-sm">
          Six integrated modules working together as one preparation system.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map(({ icon: Icon, title, description }) => (
            <div key={title} className="card hover:shadow-md transition-shadow">
              <div className="w-10 h-10 rounded-lg bg-brand-50 flex items-center justify-center mb-3">
                <Icon className="w-5 h-5 text-brand-600" />
              </div>
              <h3 className="font-semibold text-slate-900 mb-1.5">{title}</h3>
              <p className="text-sm text-slate-500 leading-relaxed">{description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── CTA ──────────────────────────────────────────────── */}
      <section className="bg-slate-900 py-16 text-center">
        <div className="max-w-2xl mx-auto px-6">
          <h2 className="text-2xl font-bold text-white mb-3">Ready to Start?</h2>
          <p className="text-slate-400 text-sm mb-7">
            Create your candidate profile in under two minutes and get your first
            personalised question set immediately.
          </p>
          <button onClick={() => navigate('/setup')} className="btn-primary text-base px-7 py-3">
            Create Your Profile
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </section>

      {/* ── Footer ───────────────────────────────────────────── */}
      <footer className="border-t border-slate-100 py-6 text-center">
        <p className="text-xs text-slate-400">
          PrepPilot AI · IBM SkillsBuild AICTE Internship 2026 · Problem Statement #22
        </p>
      </footer>
    </div>
  )
}
