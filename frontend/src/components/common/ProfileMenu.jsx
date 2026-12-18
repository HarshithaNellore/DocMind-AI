import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, LogIn, LogOut, Settings, User, UserPlus } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuth } from '../../hooks/useAuth'
import { getInitials } from '../../utils/user'

export default function ProfileMenu({
  placement = 'bottom-end',
  trigger,
  onNavigate,
}) {
  const [open, setOpen] = useState(false)
  const containerRef = useRef(null)
  const navigate = useNavigate()
  const { user, isAuthenticated, logout } = useAuth()

  useEffect(() => {
    if (!open) return undefined

    const handleClickOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setOpen(false)
      }
    }

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setOpen(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [open])

  const handleGoTo = (path) => {
    setOpen(false)
    onNavigate?.()
    navigate(path)
  }

  const handleLogout = async () => {
    setOpen(false)
    onNavigate?.()
    await logout()
    toast.success('Signed out')
    navigate('/login')
  }

  const positionClass =
    placement === 'top-start'
      ? 'bottom-full left-0 mb-2'
      : 'top-full right-0 mt-2'

  const displayName = isAuthenticated ? user?.username : 'Not signed in'
  const displaySub = isAuthenticated
    ? user?.email || 'Personal Workspace'
    : 'Sign in to access your workspace'

  return (
    <div ref={containerRef} className="relative">
      {trigger ? (
        trigger({ open, toggle: () => setOpen((prev) => !prev), user, isAuthenticated })
      ) : (
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-haspopup="menu"
          aria-label={isAuthenticated ? `${user?.username} account menu` : 'Account menu'}
          className="flex items-center gap-2.5 rounded-[10px] border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-left transition-colors hover:bg-[#F8FAFC] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6366F1]"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#EEF2FF] text-xs font-semibold text-[#4F46E5]">
            {isAuthenticated ? getInitials(user?.username) : <User className="h-3.5 w-3.5" />}
          </span>
          <span className="hidden text-sm font-medium text-[#0F172A] sm:inline">
            {isAuthenticated ? user?.username : 'Account'}
          </span>
          <ChevronDown className="h-3.5 w-3.5 text-[#64748B]" aria-hidden="true" />
        </button>
      )}

      {open && (
        <div
          role="menu"
          className={`absolute z-40 w-60 rounded-[12px] border border-[#E2E8F0] bg-white p-1.5 shadow-lg ${positionClass}`}
        >
          <div className="border-b border-[#E2E8F0] px-3 py-2.5">
            <p className="truncate text-sm font-semibold text-[#0F172A]">
              {displayName}
            </p>
            <p className="truncate text-xs text-[#64748B]">{displaySub}</p>
          </div>

          <div className="py-1">
            <button
              type="button"
              role="menuitem"
              onClick={() => handleGoTo('/settings')}
              className="flex w-full items-center gap-2.5 rounded-[8px] px-3 py-2 text-left text-sm text-[#0F172A] transition-colors hover:bg-[#F8FAFC]"
            >
              <Settings className="h-4 w-4 text-[#64748B]" aria-hidden="true" />
              <span>Workspace Settings</span>
            </button>

            {isAuthenticated ? (
              <button
                type="button"
                role="menuitem"
                onClick={handleLogout}
                className="flex w-full items-center gap-2.5 rounded-[8px] px-3 py-2 text-left text-sm text-red-600 transition-colors hover:bg-red-50"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                <span>Sign out</span>
              </button>
            ) : (
              <>
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => handleGoTo('/login')}
                  className="flex w-full items-center gap-2.5 rounded-[8px] px-3 py-2 text-left text-sm text-[#0F172A] transition-colors hover:bg-[#F8FAFC]"
                >
                  <LogIn className="h-4 w-4 text-[#64748B]" aria-hidden="true" />
                  <span>Sign in</span>
                </button>
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => handleGoTo('/register')}
                  className="flex w-full items-center gap-2.5 rounded-[8px] px-3 py-2 text-left text-sm text-[#0F172A] transition-colors hover:bg-[#F8FAFC]"
                >
                  <UserPlus className="h-4 w-4 text-[#64748B]" aria-hidden="true" />
                  <span>Create account</span>
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
