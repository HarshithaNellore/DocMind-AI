import { Link, useNavigate } from 'react-router-dom'
import { LogIn, LogOut, UserPlus } from 'lucide-react'
import toast from 'react-hot-toast'
import PageShell from '../components/common/PageShell'
import Button from '../components/common/Button'
import { useAuth } from '../hooks/useAuth'
import { useApp } from '../hooks/useApp'
import { formatDateTime, formatUploadDate } from '../utils/format'

const AUTH_REQUIRED = import.meta.env.VITE_AUTH_REQUIRED !== 'false'

export default function Settings() {
  const { user, isAuthenticated, logout } = useAuth()
  const { isSidebarCollapsed, toggleSidebar } = useApp()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    toast.success('Signed out')
    navigate('/login')
  }

  return (
    <PageShell
      title="Settings"
      description="Manage your account details and supported workspace preferences."
    >
      <div className="w-full divide-y divide-[#E2E8F0]">
        {/* Account */}
        <section aria-labelledby="settings-account-heading" className="py-6 first:pt-2">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <h3
                id="settings-account-heading"
                className="text-sm font-semibold text-[#0F172A]"
              >
                Account
              </h3>
              <p className="mt-1 text-sm text-[#64748B]">
                {isAuthenticated
                  ? 'Profile details associated with your DocMind AI account.'
                  : 'Sign in to access your workspace account.'}
              </p>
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

          {isAuthenticated && user && (
            <dl className="mt-5 grid grid-cols-1 gap-x-8 gap-y-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium text-[#64748B]">Username</dt>
                <dd className="mt-1 text-sm font-medium text-[#0F172A]">{user.username}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium text-[#64748B]">Email address</dt>
                <dd className="mt-1 text-sm font-medium text-[#0F172A]">{user.email}</dd>
              </div>
              {user.created_at && (
                <div>
                  <dt className="text-xs font-medium text-[#64748B]">Member since</dt>
                  <dd className="mt-1 text-sm tabular-nums text-[#0F172A]">
                    {formatUploadDate(user.created_at)}
                  </dd>
                </div>
              )}
              {user.last_login && (
                <div>
                  <dt className="text-xs font-medium text-[#64748B]">Last signed in</dt>
                  <dd className="mt-1 text-sm tabular-nums text-[#0F172A]">
                    {formatDateTime(user.last_login)}
                  </dd>
                </div>
              )}
            </dl>
          )}
        </section>

        {/* Appearance */}
        <section aria-labelledby="settings-appearance-heading" className="py-6">
          <h3
            id="settings-appearance-heading"
            className="text-sm font-semibold text-[#0F172A]"
          >
            Appearance
          </h3>
          <p className="mt-1 text-sm text-[#64748B]">
            Display preferences saved locally in your browser.
          </p>

          <div className="mt-5 flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-[#0F172A]">Compact sidebar</p>
              <p className="mt-0.5 text-xs text-[#64748B]">
                Collapse desktop navigation labels to icons for extra workspace width.
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={isSidebarCollapsed}
              aria-label="Toggle compact sidebar"
              onClick={toggleSidebar}
              className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors ${
                isSidebarCollapsed ? 'bg-[#6366F1]' : 'bg-[#CBD5E1]'
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white shadow-xs transition-transform ${
                  isSidebarCollapsed ? 'translate-x-6' : 'translate-x-1'
                }`}
              />
            </button>
          </div>

          <div className="mt-5 flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-[#0F172A]">Theme</p>
              <p className="mt-0.5 text-xs text-[#64748B]">
                Light mode is currently the only supported theme.
              </p>
            </div>
            <span className="shrink-0 text-xs font-medium text-[#64748B]">Light</span>
          </div>
        </section>

        {/* Security */}
        <section aria-labelledby="settings-security-heading" className="py-6">
          <h3
            id="settings-security-heading"
            className="text-sm font-semibold text-[#0F172A]"
          >
            Security
          </h3>
          <p className="mt-1 text-sm text-[#64748B]">
            {AUTH_REQUIRED
              ? 'Protected routes require a valid session token. Signing out removes your token from this browser.'
              : 'Authentication enforcement is disabled in this environment.'}
          </p>
        </section>
      </div>
    </PageShell>
  )
}
