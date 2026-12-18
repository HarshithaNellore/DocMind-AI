import { NavLink, useNavigate } from 'react-router-dom'
import {
  FileText,
  LogIn,
  LogOut,
  MoreHorizontal,
  PanelLeftClose,
  PanelLeftOpen,
  User,
  X,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { NAV_SECTIONS } from '../../utils/navigation'
import { useAuth } from '../../hooks/useAuth'
import { getInitials } from '../../utils/user'
import ProfileMenu from '../common/ProfileMenu'

export default function SidebarNav({
  collapsed = false,
  onToggleCollapse,
  onCloseMobile,
  isMobile = false,
}) {
  const { user, isAuthenticated, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    onCloseMobile?.()
    await logout()
    toast.success('Signed out')
    navigate('/login')
  }

  return (
    <div className="flex h-full flex-col bg-white">
      {/* Brand header */}
      <div
        className={`flex h-16 shrink-0 items-center border-b border-[#E2E8F0] ${
          collapsed ? 'justify-center px-2' : 'justify-between px-4'
        }`}
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] bg-[#6366F1] text-white shadow-[0_1px_2px_rgba(79,70,229,0.25)]">
            <FileText className="h-4.5 w-4.5" aria-hidden="true" />
          </div>

          {!collapsed && (
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold tracking-tight text-[#0F172A]">
                DocMind AI
              </p>
              <p className="truncate text-[11px] font-medium text-[#64748B]">
                Document Intelligence
              </p>
            </div>
          )}
        </div>

        {isMobile ? (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="rounded-[10px] p-1.5 text-[#64748B] transition-colors hover:bg-[#F1F5F9] hover:text-[#0F172A]"
          >
            <X className="h-4.5 w-4.5" />
          </button>
        ) : !collapsed ? (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Collapse sidebar"
            title="Collapse sidebar"
            className="rounded-[10px] p-1.5 text-[#64748B] transition-colors hover:bg-[#F1F5F9] hover:text-[#0F172A]"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>
        ) : null}
      </div>

      {/* Expand button when collapsed */}
      {!isMobile && collapsed && (
        <div className="flex justify-center border-b border-[#E2E8F0] py-2">
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Expand sidebar"
            title="Expand sidebar"
            className="rounded-[10px] p-2 text-[#64748B] transition-colors hover:bg-[#F1F5F9] hover:text-[#0F172A]"
          >
            <PanelLeftOpen className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Navigation sections */}
      <nav
        aria-label="Main navigation"
        className={`flex-1 space-y-6 py-4 ${
          collapsed ? 'overflow-visible px-2.5' : 'overflow-y-auto px-3'
        }`}
      >
        {NAV_SECTIONS.map((section) => (
          <div key={section.id}>
            {!collapsed ? (
              <p className="mb-2 px-2.5 text-[11px] font-semibold tracking-wider text-[#64748B]">
                {section.label}
              </p>
            ) : (
              <div className="mx-auto mb-2 h-px w-6 bg-[#E2E8F0]" aria-hidden="true" />
            )}

            <ul className="space-y-1">
              {section.items.map((item) => {
                const Icon = item.icon
                return (
                  <li key={item.id}>
                    <NavLink
                      to={item.path}
                      onClick={() => onCloseMobile?.()}
                      aria-label={collapsed ? item.label : undefined}
                      className={({ isActive }) =>
                        `group relative flex items-center rounded-[10px] text-sm transition-colors duration-150 ${
                          collapsed
                            ? 'h-10 justify-center px-0'
                            : 'gap-3 px-3 py-2.5'
                        } ${
                          isActive
                            ? 'bg-[#EEF2FF] font-medium text-[#4F46E5]'
                            : 'font-medium text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]'
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={`h-4.5 w-4.5 shrink-0 transition-colors ${
                              isActive
                                ? 'text-[#4F46E5]'
                                : 'text-[#64748B] group-hover:text-[#0F172A]'
                            }`}
                            aria-hidden="true"
                          />
                          {!collapsed && <span className="truncate">{item.label}</span>}

                          {collapsed && (
                            <span
                              role="tooltip"
                              className="pointer-events-none absolute left-full top-1/2 z-50 ml-3 -translate-y-1/2 whitespace-nowrap rounded-[8px] bg-[#0F172A] px-2.5 py-1.5 text-xs font-medium text-white opacity-0 shadow-md transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100"
                            >
                              {item.label}
                            </span>
                          )}
                        </>
                      )}
                    </NavLink>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* Bottom user profile & logout section */}
      <div className="shrink-0 border-t border-[#E2E8F0] p-3">
        <ProfileMenu
          placement="top-start"
          onNavigate={onCloseMobile}
          trigger={({ open, toggle }) => (
            <div
              className={`flex items-center ${
                collapsed ? 'flex-col gap-2' : 'justify-between gap-2'
              }`}
            >
              <button
                type="button"
                onClick={toggle}
                aria-expanded={open}
                aria-haspopup="menu"
                aria-label="Open user profile menu"
                title={
                  collapsed
                    ? isAuthenticated
                      ? `${user?.username} — Personal Workspace`
                      : 'Account — Not signed in'
                    : undefined
                }
                className={`group flex min-w-0 items-center rounded-[10px] text-left transition-colors hover:bg-[#F8FAFC] ${
                  collapsed ? 'h-10 w-10 justify-center p-0' : 'flex-1 gap-2.5 p-1.5'
                }`}
              >
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-xs font-semibold text-[#4F46E5]">
                  {isAuthenticated ? (
                    getInitials(user?.username)
                  ) : (
                    <User className="h-4 w-4" aria-hidden="true" />
                  )}
                </span>

                {!collapsed && (
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-[#0F172A]">
                      {isAuthenticated ? user?.username : 'Not signed in'}
                    </p>
                    <p className="truncate text-xs text-[#64748B]">
                      Personal Workspace
                    </p>
                  </div>
                )}

                {!collapsed && (
                  <MoreHorizontal
                    className="h-4 w-4 shrink-0 text-[#64748B] group-hover:text-[#0F172A]"
                    aria-hidden="true"
                  />
                )}
              </button>

              {isAuthenticated ? (
                <button
                  type="button"
                  onClick={handleLogout}
                  aria-label="Sign out"
                  title="Sign out"
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] text-[#64748B] transition-colors hover:bg-red-50 hover:text-red-600"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    onCloseMobile?.()
                    navigate('/login')
                  }}
                  aria-label="Sign in"
                  title="Sign in"
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] text-[#64748B] transition-colors hover:bg-[#EEF2FF] hover:text-[#4F46E5]"
                >
                  <LogIn className="h-4 w-4" aria-hidden="true" />
                </button>
              )}
            </div>
          )}
        />
      </div>
    </div>
  )
}
