import { useCallback, useMemo, useState } from 'react'
import { AppContext } from './contexts'

const SIDEBAR_STORAGE_KEY = 'docmind_sidebar_collapsed'

export function AppProvider({ children }) {
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
    } catch {
      return false
    }
  })

  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false)

  const toggleSidebar = useCallback(() => {
    setIsSidebarCollapsed((prev) => {
      const next = !prev
      try {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next))
      } catch {
        // Ignore storage write errors in restricted browser contexts.
      }
      return next
    })
  }, [])

  const openMobileSidebar = useCallback(() => setIsMobileSidebarOpen(true), [])
  const closeMobileSidebar = useCallback(() => setIsMobileSidebarOpen(false), [])

  const value = useMemo(
    () => ({
      isSidebarCollapsed,
      isMobileSidebarOpen,
      toggleSidebar,
      openMobileSidebar,
      closeMobileSidebar,
    }),
    [
      isSidebarCollapsed,
      isMobileSidebarOpen,
      toggleSidebar,
      openMobileSidebar,
      closeMobileSidebar,
    ]
  )

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}
