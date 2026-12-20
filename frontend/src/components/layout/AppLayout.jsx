import { Outlet } from 'react-router-dom'
import { useApp } from '../../hooks/useApp'
import Sidebar from './Sidebar'
import MobileSidebar from './MobileSidebar'
import Header from './Header'

export default function AppLayout() {
  const { isSidebarCollapsed } = useApp()

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <Sidebar />
      <MobileSidebar />

      <div
        className={`flex min-h-screen flex-col transition-[padding] duration-200 ease-out ${
          isSidebarCollapsed ? 'lg:pl-[72px]' : 'lg:pl-[272px]'
        }`}
      >
        <Header />

        <main className="flex-1 px-5 pb-8 pt-2 sm:px-7 lg:px-8">
          <div className="w-full">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
