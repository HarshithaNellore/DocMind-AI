import { Link, useNavigate } from 'react-router-dom'
import { Database, LogIn, LogOut, Shield, User, UserPlus } from 'lucide-react'
import toast from 'react-hot-toast'
import PageShell from '../components/common/PageShell'
import Card from '../components/common/Card'
import Button from '../components/common/Button'
import { useAuth } from '../hooks/useAuth'

const AUTH_REQUIRED = import.meta.env.VITE_AUTH_REQUIRED !== 'false'

const BACKEND_SPEC = [
  { label: 'Supported Formats', value: 'PDF, DOCX, TXT' },
  { label: 'Max Upload Size', value: '50 MB per file' },
  { label: 'Embedding Model', value: 'all-MiniLM-L6-v2' },
  { label: 'LLM Engine', value: 'gemini-3.6-flash' },
]

export default function Settings() {
  const { user, isAuthenticated, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    toast.success('Signed out')
    navigate('/login')
  }

  return (
    <PageShell
      title="Settings"
      description="Account details and workspace configuration."
    >
      <div className="space-y-6">
        {/* Profile & Account */}
        <Card>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex items-start gap-3.5">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
                <User className="h-5 w-5" aria-hidden="true" />
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-semibold text-[#0F172A]">
                  Profile &amp; Account
                </h3>
                <p className="text-sm text-[#64748B]">
                  {isAuthenticated
                    ? `Signed in as ${user?.username}${user?.email ? ` (${user.email})` : ''}.`
                    : 'Not signed in. Connect or sign in once the FastAPI authentication endpoints are available.'}
                </p>
              </div>
            </div>

            <div className="flex shrink-0 flex-wrap items-center gap-2">
              {isAuthenticated ? (
                <Button variant="secondary" size="sm" onClick={handleLogout}>
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  Sign out
                </Button>
              ) : (
                <>
                  <Link to="/login">
                    <Button variant="secondary" size="sm">
                      <LogIn className="h-4 w-4" aria-hidden="true" />
                      Sign in
                    </Button>
                  </Link>
                  <Link to="/register">
                    <Button variant="primary" size="sm">
                      <UserPlus className="h-4 w-4" aria-hidden="true" />
                      Create account
                    </Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        </Card>

        {/* Backend Configuration Reference (Read-only, aligned with config/settings.py) */}
        <Card>
          <div className="flex items-start gap-3.5">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
              <Database className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0 flex-1">
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Workspace Processing Defaults
              </h3>
              <p className="mt-1 text-sm text-[#64748B]">
                Configured in the Python backend (<code className="rounded bg-[#F1F5F9] px-1.5 py-0.5 text-xs text-[#0F172A]">config/settings.py</code>).
              </p>

              <dl className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                {BACKEND_SPEC.map((item) => (
                  <div
                    key={item.label}
                    className="rounded-[10px] border border-[#E2E8F0] bg-[#F8FAFC] px-4 py-3"
                  >
                    <dt className="text-xs font-medium text-[#64748B]">{item.label}</dt>
                    <dd className="mt-0.5 text-sm font-medium text-[#0F172A]">{item.value}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </div>
        </Card>

        {/* Session Security */}
        <Card>
          <div className="flex items-start gap-3.5">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
              <Shield className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="space-y-1">
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Session &amp; Route Protection
              </h3>
              <p className="text-sm text-[#64748B]">
                {AUTH_REQUIRED
                  ? 'Route guard enforcement is active (VITE_AUTH_REQUIRED=true). Unauthenticated requests redirect to /login.'
                  : 'Running in layout preview mode (VITE_AUTH_REQUIRED=false) while the FastAPI authentication layer is pending integration.'}
              </p>
            </div>
          </div>
        </Card>
      </div>
    </PageShell>
  )
}
