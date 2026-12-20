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
    description: 'Overview of your document library and workspace activity.',
  },
  {
    match: /^\/documents$/,
    title: 'Documents',
    description: 'Upload and manage PDF, DOCX, and TXT files in your knowledge base.',
  },
  {
    match: /^\/chat\/([^/]+)$/,
    title: 'Chat Workspace',
    description: 'Document-isolated RAG chat session.',
  },
  {
    match: /^\/chat$/,
    title: 'Chat Workspace',
    description: 'Ask questions and generate summaries grounded in your documents.',
  },
  {
    match: /^\/history$/,
    title: 'Chat History',
    description: 'Review persisted document conversations.',
  },
  {
    match: /^\/settings$/,
    title: 'Settings',
    description: 'Account details and workspace preferences.',
  },
]

/**
 * Resolve page title and description for the active pathname.
 */
export function getRouteMeta(pathname) {
  for (const entry of ROUTE_META_LIST) {
    if (entry.match.test(pathname)) {
      return {
        title: entry.title,
        description: entry.description,
      }
    }
  }

  return {
    title: 'DocMind AI',
    description: 'Document Intelligence',
  }
}
