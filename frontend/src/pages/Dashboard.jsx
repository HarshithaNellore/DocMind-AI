import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  MessageSquare,
  Upload,
} from 'lucide-react'
import EmptyState from '../components/common/EmptyState'
import Button from '../components/common/Button'
import LoadingSpinner from '../components/common/LoadingSpinner'
import { useAuth } from '../hooks/useAuth'
import { documentService } from '../services/documentService'
import { chatService } from '../services/chatService'
import { getApiErrorMessage } from '../utils/error'
import { formatDateTime } from '../utils/format'

export default function Dashboard() {
  const { user, isAuthenticated } = useAuth()
  const [summary, setSummary] = useState(null)
  const [recentChats, setRecentChats] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [docsError, setDocsError] = useState('')
  const [chatsError, setChatsError] = useState('')

  const fetchOverview = useCallback(async () => {
    setIsLoading(true)
    setDocsError('')
    setChatsError('')

    const [docsResult, chatsResult] = await Promise.allSettled([
      documentService.list({ page: 1, page_size: 5 }),
      chatService.listHistory({ page: 1, page_size: 5 }),
    ])

    if (docsResult.status === 'fulfilled') {
      setSummary(docsResult.value.summary || null)
    } else {
      setDocsError(getApiErrorMessage(docsResult.reason, 'Unable to load document overview.'))
    }

    if (chatsResult.status === 'fulfilled') {
      setRecentChats(chatsResult.value.items || [])
    } else {
      setChatsError(getApiErrorMessage(chatsResult.reason, 'Unable to load recent chats.'))
    }

    setIsLoading(false)
  }, [])

  useEffect(() => {
    let active = true
    Promise.allSettled([
      documentService.list({ page: 1, page_size: 5 }),
      chatService.listHistory({ page: 1, page_size: 5 }),
    ])
      .then(([docsResult, chatsResult]) => {
        if (!active) return
        if (docsResult.status === 'fulfilled') {
          setSummary(docsResult.value.summary || null)
          setDocsError('')
        } else {
          setDocsError(getApiErrorMessage(docsResult.reason, 'Unable to load document overview.'))
        }

        if (chatsResult.status === 'fulfilled') {
          setRecentChats(chatsResult.value.items || [])
          setChatsError('')
        } else {
          setChatsError(getApiErrorMessage(chatsResult.reason, 'Unable to load recent chats.'))
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  const statistics = [
    {
      id: 'documents',
      label: 'Documents',
      value: summary ? String(summary.total_documents) : '—',
    },
    {
      id: 'pages',
      label: 'PDF Pages',
      value:
        summary && summary.total_pdf_pages !== null
          ? String(summary.total_pdf_pages)
          : '—',
    },
    {
      id: 'storage',
      label: 'Storage',
      value: summary ? `${summary.total_storage_mb.toFixed(2)} MB` : '—',
    },
  ]

  return (
    <div className="space-y-8 pt-2">
      {/* Welcome section (open layout, no enclosing card) */}
      <section className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-2">
          <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] sm:text-[28px]">
            {isAuthenticated && user?.username
              ? `Welcome to DocMind AI, ${user.username}`
              : 'Welcome to DocMind AI'}
          </h2>
          <p className="max-w-2xl text-sm leading-relaxed text-[#64748B]">
            Your intelligent workspace for managing documents, discovering insights,
            and having meaningful conversations with your content.
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2.5">
          <Link to="/documents">
            <Button variant="secondary" size="md">
              <Upload className="h-4 w-4" aria-hidden="true" />
              Upload Document
            </Button>
          </Link>
          <Link to="/chat">
            <Button variant="primary" size="md">
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
              Open Chat
            </Button>
          </Link>
        </div>
      </section>

      {/* Single horizontal statistics card */}
      <section aria-label="Workspace statistics" className="space-y-2">
        <div className="rounded-[12px] border border-[#E2E8F0] bg-white">
          <div className="grid grid-cols-1 divide-y divide-[#E2E8F0] sm:grid-cols-3 sm:divide-x sm:divide-y-0">
            {statistics.map((stat) => (
              <div key={stat.id} className="px-6 py-5">
                <p className="text-xs font-medium text-[#64748B]">{stat.label}</p>
                <p className="mt-1.5 text-2xl font-semibold tracking-tight tabular-nums text-[#0F172A]">
                  {isLoading ? '—' : stat.value}
                </p>
              </div>
            ))}
          </div>
        </div>

        {docsError && !isLoading && (
          <div className="flex items-center justify-between gap-3 px-1 text-xs text-red-600">
            <span>{docsError}</span>
            <button
              type="button"
              onClick={fetchOverview}
              className="font-medium underline underline-offset-2 transition-colors hover:text-red-700"
            >
              Retry
            </button>
          </div>
        )}
      </section>

      {/* Recent Activity section only (open list with subtle dividers) */}
      <section aria-labelledby="recent-activity-heading">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
          <h3
            id="recent-activity-heading"
            className="text-sm font-semibold text-[#0F172A]"
          >
            Recent Activity
          </h3>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-medium text-[#4F46E5] transition-colors hover:text-[#4338CA]"
          >
            View history
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>

        {isLoading ? (
          <div className="py-12">
            <LoadingSpinner label="Loading recent activity..." />
          </div>
        ) : chatsError ? (
          <div className="py-8">
            <EmptyState
              icon={MessageSquare}
              title="Could not load recent activity"
              description={chatsError}
              action={
                <Button variant="secondary" size="sm" onClick={fetchOverview}>
                  Retry
                </Button>
              }
            />
          </div>
        ) : recentChats.length === 0 ? (
          <div className="py-10">
            <EmptyState
              icon={MessageSquare}
              title="No recent activity yet"
              description="Select an uploaded document in Chat Workspace to start a grounded conversation."
              action={
                <Link to="/chat">
                  <Button variant="secondary" size="sm">
                    Open Chat
                  </Button>
                </Link>
              }
            />
          </div>
        ) : (
          <ul className="divide-y divide-[#E2E8F0]">
            {recentChats.map((session) => (
              <li key={session.session_id}>
                <Link
                  to={`/chat/${session.document_id}`}
                  className="-mx-3 flex items-center justify-between gap-4 rounded-[10px] px-3 py-3.5 transition-colors hover:bg-white"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <MessageSquare
                      className="h-4 w-4 shrink-0 text-[#64748B]"
                      aria-hidden="true"
                    />
                    <div className="flex min-w-0 flex-col gap-0.5 sm:flex-row sm:items-center sm:gap-2">
                      <span className="truncate text-sm font-medium text-[#0F172A]">
                        {session.document_name}
                      </span>
                      <span className="hidden text-[#CBD5E1] sm:inline" aria-hidden="true">
                        ·
                      </span>
                      <span className="shrink-0 text-xs text-[#64748B]">
                        {session.message_count}{' '}
                        {session.message_count === 1 ? 'message' : 'messages'}
                      </span>
                    </div>
                  </div>
                  <span className="shrink-0 text-xs tabular-nums text-[#64748B]">
                    {formatDateTime(session.last_updated)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
