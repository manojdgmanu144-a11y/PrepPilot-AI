import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import {
  LayoutDashboard,
  FileText,
  BookOpen,
  MessageSquare,
  BarChart3,
  Map,
  ChevronRight,
  BrainCircuit,
  User,
  Database,
  Menu,
  X,
} from 'lucide-react'
import { useProfileStore } from '../../store/profileStore.js'
import api from '../../services/api.js'

const navItems = [
  { to: '/dashboard',    label: 'Dashboard',      icon: LayoutDashboard },
  { to: '/resume',       label: 'Resume',          icon: FileText },
  { to: '/preparation',  label: 'Preparation',     icon: BookOpen },
  { to: '/knowledge',    label: 'Knowledge Base',  icon: Database },
  { to: '/interview',    label: 'Mock Interview',  icon: MessageSquare },
  { to: '/skills',       label: 'Skill Gap',       icon: BarChart3 },
  { to: '/roadmap',      label: 'Roadmap',         icon: Map },
]

export default function AppLayout() {
  const navigate = useNavigate()
  const { profileName, profileRole, hasResume, profileId } = useProfileStore()
  const [mockMode, setMockMode] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    api.get('/ai/status')
      .then(res => setMockMode(res.data?.ai_mock_mode ?? true))
      .catch(() => setMockMode(true))
  }, [])

  // Close sidebar on route change (mobile)
  const handleNavClick = () => setSidebarOpen(false)

  const displayName = profileName || 'Your Profile'
  const displayRole = profileRole
    ? profileRole.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
    : 'No role set'

  const SidebarContent = () => (
    <>
      {/* Logo */}
      <div className="flex items-center justify-between gap-2.5 px-5 py-4 border-b border-slate-200">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center shrink-0">
            <BrainCircuit className="w-5 h-5 text-white" />
          </div>
          <span className="font-semibold text-slate-900 tracking-tight">PrepPilot AI</span>
        </div>
        {/* Close button – mobile only */}
        <button
          className="lg:hidden text-slate-400 hover:text-slate-700 transition-colors"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-0.5">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={handleNavClick}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand-50 text-brand-700'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Profile footer */}
      <div className="p-4 border-t border-slate-200">
        <div
          className="flex items-center gap-3 px-2 py-2 rounded-lg cursor-pointer hover:bg-slate-100 transition-colors"
          onClick={() => { navigate('/setup'); setSidebarOpen(false) }}
        >
          <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-semibold text-sm shrink-0">
            {profileName ? profileName.charAt(0).toUpperCase() : <User className="w-4 h-4" />}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-slate-900 truncate">{displayName}</p>
            <p className="text-xs text-slate-500 truncate">{displayRole}</p>
          </div>
          <ChevronRight className="w-4 h-4 text-slate-400 shrink-0" />
        </div>
      </div>
    </>
  )

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden">
      {/* ── Desktop sidebar ───────────────────────────── */}
      <aside className="hidden lg:flex w-64 bg-white border-r border-slate-200 flex-col shrink-0">
        <SidebarContent />
      </aside>

      {/* ── Mobile sidebar overlay ────────────────────── */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        >
          {/* Backdrop */}
          <div className="absolute inset-0 bg-slate-900/40 backdrop-blur-sm" />
          {/* Drawer */}
          <aside
            className="absolute left-0 top-0 h-full w-72 bg-white flex flex-col shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* ── Main content ──────────────────────────────── */}
      <div className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Top bar */}
        <header className="bg-white border-b border-slate-200 px-4 lg:px-6 py-3 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3">
            {/* Mobile hamburger */}
            <button
              className="lg:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 transition-colors"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-sm font-medium text-slate-500 hidden sm:block">
              IBM SkillsBuild · PrepPilot AI
            </h1>
          </div>
          <div className="flex items-center gap-2">
            {hasResume && (
              <span className="badge bg-green-100 text-green-700 hidden sm:inline-flex">Resume ✓</span>
            )}
            {mockMode === true && (
              <span
                className="badge bg-amber-100 text-amber-700"
                title="AI_MOCK_MODE=true — responses are not from IBM Granite"
              >
                Mock Mode
              </span>
            )}
            {mockMode === false && (
              <span
                className="badge bg-emerald-100 text-emerald-700"
                title="Connected to IBM Granite via watsonx.ai"
              >
                <span className="hidden sm:inline">IBM Granite</span>
                <span className="sm:hidden">Live AI</span>
                {' ✓'}
              </span>
            )}
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
