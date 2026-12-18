import { Fragment } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ChevronRight, Menu } from 'lucide-react'
import { useApp } from '../../hooks/useApp'
import { getRouteMeta } from '../../utils/navigation'
import ProfileMenu from '../common/ProfileMenu'

export default function Header() {
  const { openMobileSidebar } = useApp()
  const { pathname } = useLocation()
  const routeMeta = getRouteMeta(pathname)

  return (
    <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-[#E2E8F0] bg-white/95 px-4 backdrop-blur-xs sm:px-6 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={openMobileSidebar}
          aria-label="Open navigation menu"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] border border-[#E2E8F0] bg-white text-[#64748B] transition-colors hover:bg-[#F8FAFC] hover:text-[#0F172A] lg:hidden"
        >
          <Menu className="h-4.5 w-4.5" />
        </button>

        <div className="min-w-0">
          <nav
            aria-label="Breadcrumb"
            className="hidden items-center gap-1.5 text-[13px] text-[#64748B] sm:flex"
          >
            {routeMeta.breadcrumbs.map((crumb, index) => (
              <Fragment key={`${crumb.label}-${index}`}>
                {index > 0 && (
                  <ChevronRight className="h-3.5 w-3.5 text-[#94A3B8]" aria-hidden="true" />
                )}
                {crumb.path ? (
                  <Link
                    to={crumb.path}
                    className="transition-colors hover:text-[#0F172A]"
                  >
                    {crumb.label}
                  </Link>
                ) : (
                  <span
                    className={
                      index === routeMeta.breadcrumbs.length - 1
                        ? 'font-medium text-[#0F172A]'
                        : ''
                    }
                  >
                    {crumb.label}
                  </span>
                )}
              </Fragment>
            ))}
          </nav>

          <h1 className="truncate text-base font-semibold tracking-tight text-[#0F172A] sm:hidden">
            {routeMeta.title}
          </h1>
        </div>
      </div>

      <div className="flex shrink-0 items-center">
        <ProfileMenu placement="bottom-end" />
      </div>
    </header>
  )
}
