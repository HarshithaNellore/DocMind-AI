import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  History,
  Settings,
} from 'lucide-react'

/**
 * Navigation groups aligned strictly with existing backend capabilities.
 * Collections, global document search, and notifications are omitted until
 * corresponding backend endpoints/models exist.
 */
export const NAV_SECTIONS = [
  {
    id: 'main',
    label: 'MAIN',
    items: [
      {
        id: 'dashboard',
        label: 'Dashboard',
        path: '/dashboard',
        icon: LayoutDashboard,
      },
      {
        id: 'documents',
        label: 'Documents',
        path: '/documents',
        icon: FileText,
      },
      {
        id: 'chat',
        label: 'Chat Workspace',
        path: '/chat',
        icon: MessageSquare,
      },
      {
        id: 'history',
        label: 'Chat History',
        path: '/history',
        icon: History,
      },
    ],
  },
  {
    id: 'workspace',
    label: 'WORKSPACE',
    items: [
      {
        id: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: Settings,
      },
    ],
  },
]

const ROUTE_META_LIST = [
  {
    match: /^\/dashboard$/,
    title: 'Dashboard',
    section: 'Main',
    description: 'Overview of your document library and workspace activity.',
  },
  {
    match: /^\/documents$/,
    title: 'Documents',
    section: 'Main',
    description: 'Upload and manage PDF, DOCX, and TXT files in your knowledge base.',
  },
  {
    match: /^\/chat\/([^/]+)$/,
    title: 'Conversation',
    section: 'Chat Workspace',
    parentPath: '/chat',
    description: 'Document-isolated RAG chat session.',
  },
  {
    match: /^\/chat$/,
    title: 'Chat Workspace',
    section: 'Main',
    description: 'Ask questions and generate summaries grounded in your documents.',
  },
  {
    match: /^\/history$/,
    title: 'Chat History',
    section: 'Main',
    description: 'Review persisted document conversations.',
  },
  {
    match: /^\/settings$/,
    title: 'Settings',
    section: 'Workspace',
    description: 'Account details and workspace preferences.',
  },
]

/**
 * Resolve page title and breadcrumb segments for the active pathname.
 */
export function getRouteMeta(pathname) {
  for (const entry of ROUTE_META_LIST) {
    const match = pathname.match(entry.match)
    if (match) {
      const breadcrumbs = [{ label: entry.section }]
      if (entry.parentPath) {
        breadcrumbs.push({ label: entry.title, path: entry.parentPath })
        breadcrumbs.push({ label: `#${match[1]}` })
      } else {
        breadcrumbs.push({ label: entry.title })
      }

      return {
        title: entry.parentPath ? `${entry.title} #${match[1]}` : entry.title,
        description: entry.description,
        breadcrumbs,
      }
    }
  }

  return {
    title: 'DocMind AI',
    description: 'Document Intelligence',
    breadcrumbs: [{ label: 'Workspace' }, { label: 'DocMind AI' }],
  }
}
