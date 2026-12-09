import { useNavigate } from 'react-router-dom'
import { BrainCircuit, ArrowLeft } from 'lucide-react'

export default function NotFoundPage() {
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-6 text-center">
      <div className="w-16 h-16 rounded-2xl bg-brand-100 flex items-center justify-center mb-5">
        <BrainCircuit className="w-8 h-8 text-brand-600" />
      </div>
      <h1 className="text-3xl font-bold text-slate-900 mb-2">404</h1>
      <p className="text-slate-500 text-sm mb-6">
        This page doesn't exist yet — it may be coming in a future phase.
      </p>
      <button onClick={() => navigate('/')} className="btn-primary">
        <ArrowLeft className="w-4 h-4" />
        Back to Home
      </button>
    </div>
  )
}
