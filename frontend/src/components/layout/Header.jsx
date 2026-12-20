import { useLocation } from 'react-router-dom'
import { Menu } from 'lucide-react'
import { useApp } from '../../hooks/useApp'
import { getRouteMeta } from '../../utils/navigation'
import ProfileMenu from '../common/ProfileMenu'

export default function Header() {
  const { openMobileSidebar } = useApp()
  const { pathname } = useLocation()
  const routeMeta = getRouteMeta(pathname)

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center justify-between gap-4 bg-[#F8FAFC]/90 px-5 backdrop-blur-xs sm:px-7 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={openMobileSidebar}
          aria-label="Open navigation menu"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] border border-[#E2E8F0] bg-white text-[#64748B] transition-colors hover:bg-slate-50 hover:text-[#0F172A] lg:hidden"
        >
          <Menu className="h-4.5 w-4.5" />
        </button>

        <h1 className="truncate text-sm font-semibold tracking-tight text-[#0F172A] sm:hidden">
          {routeMeta.title}
        </h1>
      </div>

      <div className="flex shrink-0 items-center">
        <ProfileMenu placement="bottom-end" />
      </div>
    </header>
  )
}
