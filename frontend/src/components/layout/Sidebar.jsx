import { useApp } from '../../hooks/useApp'
import SidebarNav from './SidebarNav'

export default function Sidebar() {
  const { isSidebarCollapsed, toggleSidebar } = useApp()

  return (
    <aside
      aria-label="Sidebar"
      className={`fixed inset-y-0 left-0 z-30 hidden border-r border-[#E2E8F0]/60 bg-white transition-[width] duration-200 ease-out lg:block ${
        isSidebarCollapsed ? 'w-[72px]' : 'w-[272px]'
      }`}
    >
      <SidebarNav
        collapsed={isSidebarCollapsed}
        onToggleCollapse={toggleSidebar}
      />
    </aside>
  )
}
