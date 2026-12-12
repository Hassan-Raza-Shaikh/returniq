import React, { useEffect, useState } from 'react'
import { BarChart3, PlayCircle, Inbox as InboxIcon, LayoutDashboard, LogOut, Shield, ShieldCheck } from 'lucide-react'
import { api, clearAuth, getStoredUser, getToken, setAuth } from './services/api'
import Dashboard from './pages/Dashboard'
import DemoFlow from './pages/DemoFlow'
import Inbox from './pages/Inbox'
import NewComplaint from './pages/NewComplaint'
import CaseDetail from './pages/CaseDetail'
import Analytics from './pages/Analytics'
import PolicyModal from './components/PolicyModal'

export default function App() {
  const [user, setUser] = useState(() => (getToken() ? getStoredUser() : null))
  const [tab, setTab] = useState('demo')
  const [selectedCaseId, setSelectedCaseId] = useState(null)
  const [showPolicy, setShowPolicy] = useState(false)

  useEffect(() => {
    const onUnauth = () => setUser(null)
    window.addEventListener('returniq:unauthorized', onUnauth)
    return () => window.removeEventListener('returniq:unauthorized', onUnauth)
  }, [])

  if (!user) {
    return <LoginScreen onSuccess={(u) => setUser(u)} />
  }

  const openCase = (id) => {
    setSelectedCaseId(id)
    setTab('case')
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <div className="flex items-center gap-6">
            <button
              onClick={() => { setTab('demo'); setSelectedCaseId(null) }}
              className="flex items-center gap-2 font-bold text-slate-900 text-lg"
            >
              <span className="w-8 h-8 rounded-lg bg-brand-600 text-white flex items-center justify-center">
                <ShieldCheck className="w-5 h-5" />
              </span>
              <span>ReturnIQ</span>
            </button>

            <nav className="hidden md:flex items-center gap-1">
              <NavButton active={tab === 'demo'} onClick={() => setTab('demo')} icon={<PlayCircle className="w-4 h-4" />} label="Resolve a complaint" />
              <NavButton active={tab === 'dashboard'} onClick={() => setTab('dashboard')} icon={<LayoutDashboard className="w-4 h-4" />} label="Dashboard" />
              <NavButton active={tab === 'inbox' || tab === 'case'} onClick={() => setTab('inbox')} icon={<InboxIcon className="w-4 h-4" />} label="Inbox" />
              <NavButton active={tab === 'analytics'} onClick={() => setTab('analytics')} icon={<BarChart3 className="w-4 h-4" />} label="Analytics" />
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setShowPolicy(true)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-700"
            >
              <Shield className="w-3.5 h-3.5 text-brand-600" /> Policy
            </button>
            <div className="hidden sm:block text-right text-xs">
              <div className="font-semibold text-slate-800">{user.name}</div>
              <div className="text-slate-500">{user.shop_name} · <span className="uppercase font-medium">{user.role}</span></div>
            </div>
            <button
              onClick={() => { clearAuth(); setUser(null) }}
              title="Sign out"
              className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Mobile Nav */}
        <div className="md:hidden border-t border-slate-100 px-3 py-1.5 flex gap-1 overflow-x-auto">
          <NavButton active={tab === 'demo'} onClick={() => setTab('demo')} icon={<PlayCircle className="w-3.5 h-3.5" />} label="Resolve" />
          <NavButton active={tab === 'dashboard'} onClick={() => setTab('dashboard')} icon={<LayoutDashboard className="w-3.5 h-3.5" />} label="Dashboard" />
          <NavButton active={tab === 'inbox' || tab === 'case'} onClick={() => setTab('inbox')} icon={<InboxIcon className="w-3.5 h-3.5" />} label="Inbox" />
          <NavButton active={tab === 'analytics'} onClick={() => setTab('analytics')} icon={<BarChart3 className="w-3.5 h-3.5" />} label="Analytics" />
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {tab === 'demo' && <DemoFlow currentUser={user} onOpenCase={openCase} />}
        {tab === 'dashboard' && <Dashboard onOpenCase={openCase} onNavigate={setTab} />}
        {tab === 'inbox' && <Inbox onOpenCase={openCase} onNavigate={setTab} />}
        {tab === 'new' && <NewComplaint onCreated={openCase} />}
        {tab === 'case' && selectedCaseId && (
          <CaseDetail caseId={selectedCaseId} currentUser={user} onBack={() => setTab('inbox')} />
        )}
        {tab === 'analytics' && <Analytics />}
      </main>

      {showPolicy && <PolicyModal currentUser={user} onClose={() => setShowPolicy(false)} />}
    </div>
  )
}

function NavButton({ active, onClick, icon, label }) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
        active
          ? 'bg-brand-50 text-brand-700'
          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
      }`}
    >
      {icon}
      {label}
    </button>
  )
}

function LoginScreen({ onSuccess }) {
  const [email, setEmail] = useState('bilal@zayra.pk')
  const [password, setPassword] = useState('Staff@123')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const signIn = async (em, pw) => {
    setLoading(true)
    setError('')
    try {
      const res = await api.login(em, pw)
      setAuth(res.access_token, res.user)
      onSuccess(res.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const submit = (e) => {
    e.preventDefault()
    signIn(email, password)
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-2xl border border-slate-200 shadow-sm p-7 space-y-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-brand-600 text-white flex items-center justify-center">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">ReturnIQ</h1>
            <p className="text-xs text-slate-500">AI-Assisted Returns, Complaints &amp; Loss Management</p>
          </div>
        </div>

        <form onSubmit={submit} className="space-y-4">
          {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-2.5 text-xs text-rose-700">{error}</div>}
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Staff / Admin Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700 disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In to Workspace'}
          </button>
        </form>

        <div className="border-t border-slate-100 pt-4 space-y-2 text-xs">
          <div className="font-semibold text-slate-600">One-click demo sign-in</div>
          <div className="grid grid-cols-1 gap-2">
            <button
              type="button"
              onClick={() => signIn('ayesha@zayra.pk', 'Admin@123')}
              disabled={loading}
              className="text-left p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50"
            >
              <div className="font-semibold text-slate-800">Ayesha Khan — Store Owner / Admin</div>
              <div className="text-slate-500 font-mono">ayesha@zayra.pk / Admin@123 (Full access + policy &amp; refunds)</div>
            </button>
            <button
              type="button"
              onClick={() => signIn('bilal@zayra.pk', 'Staff@123')}
              disabled={loading}
              className="text-left p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50"
            >
              <div className="font-semibold text-slate-800">Bilal Ahmed — Support Staff</div>
              <div className="text-slate-500 font-mono">bilal@zayra.pk / Staff@123 (Intake, matching, exchanges, costs)</div>
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
