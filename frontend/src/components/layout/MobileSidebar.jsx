import { useEffect, useRef } from 'react'
import { useApp } from '../../hooks/useApp'
import SidebarNav from './SidebarNav'

export default function MobileSidebar() {
  const { isMobileSidebarOpen, closeMobileSidebar } = useApp()
  const drawerRef = useRef(null)

  useEffect(() => {
    if (!isMobileSidebarOpen) {
      if (
        drawerRef.current &&
        document.activeElement instanceof HTMLElement &&
        drawerRef.current.contains(document.activeElement)
      ) {
        document.activeElement.blur()
      }
      return undefined
    }

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        closeMobileSidebar()
      }
    }

    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', handleKeyDown)

    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [isMobileSidebarOpen, closeMobileSidebar])

  return (
    <div
      ref={drawerRef}
      inert={!isMobileSidebarOpen}
      className={`fixed inset-0 z-50 lg:hidden ${
        isMobileSidebarOpen
          ? 'pointer-events-auto visible'
          : 'pointer-events-none invisible'
      }`}
    >
      {/* Backdrop */}
      <div
        onClick={closeMobileSidebar}
        className={`fixed inset-0 bg-slate-900/40 transition-opacity duration-200 ${
          isMobileSidebarOpen ? 'opacity-100' : 'opacity-0'
        }`}
      />

      {/* Drawer */}
      <aside
        aria-label="Mobile navigation"
        className={`fixed inset-y-0 left-0 z-10 w-[272px] max-w-[85vw] border-r border-[#E2E8F0] bg-white shadow-xl transition-transform duration-200 ease-out ${
          isMobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <SidebarNav isMobile onCloseMobile={closeMobileSidebar} />
      </aside>
    </div>
  )
}
