import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  FileText,
  History,
  MessageSquare,
  RefreshCw,
} from 'lucide-react'
import PageShell from '../components/common/PageShell'
import Card from '../components/common/Card'
import EmptyState from '../components/common/EmptyState'
import Button from '../components/common/Button'
import LoadingSpinner from '../components/common/LoadingSpinner'
import { chatService } from '../services/chatService'
import { getApiErrorMessage } from '../utils/error'
import { formatDateTime } from '../utils/format'

const PAGE_SIZE = 15

export default function ChatHistory() {
  const [sessions, setSessions] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const fetchSessions = useCallback(async (targetPage = 1) => {
    setIsLoading(true)
    setLoadError('')
    try {
      const data = await chatService.listHistory({
        page: targetPage,
        page_size: PAGE_SIZE,
      })
      setSessions(data.items || [])
      setTotal(data.total || 0)
      setPage(data.page || targetPage)
      setTotalPages(data.total_pages || 0)
    } catch (error) {
      setLoadError(getApiErrorMessage(error, 'Could not load conversation history.'))
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    chatService
      .listHistory({ page: 1, page_size: PAGE_SIZE })
      .then((data) => {
        if (!active) return
        setSessions(data.items || [])
        setTotal(data.total || 0)
        setPage(data.page || 1)
        setTotalPages(data.total_pages || 0)
        setLoadError('')
      })
      .catch((error) => {
        if (!active) return
        setLoadError(getApiErrorMessage(error, 'Could not load conversation history.'))
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <PageShell
      title="Chat History"
      description="Review persisted document conversations."
    >
      <Card padding="p-0" className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] px-6 py-4">
          <div>
            <h3 className="text-sm font-semibold text-[#0F172A]">
              Conversation Sessions
            </h3>
            <p className="text-xs text-[#64748B]">
              {total === 0
                ? 'One persistent session per document stored in MySQL'
                : `${total} active document ${total === 1 ? 'conversation' : 'conversations'}`}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => fetchSessions(page)}
              disabled={isLoading}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} aria-hidden="true" />
              Refresh
            </Button>
            <Link to="/chat">
              <Button variant="primary" size="sm">
                <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
                Chat Workspace
              </Button>
            </Link>
          </div>
        </div>

        <div className="hidden grid-cols-12 border-b border-[#E2E8F0] bg-[#F8FAFC] px-6 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-[#64748B] sm:grid">
          <div className="col-span-5">Document</div>
          <div className="col-span-2">Messages</div>
          <div className="col-span-3">Last Updated</div>
          <div className="col-span-2 text-right">Action</div>
        </div>

        {isLoading ? (
          <div className="py-12">
            <LoadingSpinner label="Loading chat history..." />
          </div>
        ) : loadError ? (
          <div className="p-6">
            <EmptyState
              icon={History}
              title="Unable to load chat history"
              description={loadError}
              action={
                <Button variant="secondary" size="sm" onClick={() => fetchSessions(page)}>
                  Retry
                </Button>
              }
            />
          </div>
        ) : sessions.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={History}
              title="No conversation history yet"
              description="Ask a question or summarize a document in Chat Workspace to start your first persisted conversation."
              action={
                <Link to="/chat">
                  <Button variant="secondary" size="sm">
                    Open Chat Workspace
                  </Button>
                </Link>
              }
            />
          </div>
        ) : (
          <div className="divide-y divide-[#E2E8F0]">
            {sessions.map((session) => (
              <div
                key={session.session_id}
                className="grid grid-cols-1 items-center gap-3 px-6 py-4 transition-colors hover:bg-[#F8FAFC]/70 sm:grid-cols-12"
              >
                <div className="flex min-w-0 items-center gap-3 sm:col-span-5">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#EEF2FF] text-[#4F46E5]">
                    <FileText className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-[#0F172A]">
                      {session.document_name}
                    </p>
                    <span className="mt-0.5 inline-flex rounded-[6px] border border-[#E2E8F0] bg-[#F8FAFC] px-1.5 py-0.5 text-[11px] font-semibold uppercase text-[#64748B]">
                      {session.file_type}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between text-sm text-[#64748B] sm:col-span-2 sm:block">
                  <span className="text-xs font-medium sm:hidden">Messages</span>
                  <span>
                    {session.message_count} {session.message_count === 1 ? 'message' : 'messages'}
                  </span>
                </div>

                <div className="flex items-center justify-between text-sm text-[#64748B] sm:col-span-3 sm:block">
                  <span className="text-xs font-medium sm:hidden">Last Updated</span>
                  <span>{formatDateTime(session.last_updated)}</span>
                </div>

                <div className="flex justify-end sm:col-span-2">
                  <Link to={`/chat/${session.document_id}`}>
                    <Button variant="secondary" size="sm">
                      Open
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}

        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[#E2E8F0] bg-[#F8FAFC] px-6 py-3">
            <p className="text-xs text-[#64748B]">
              Page {page} of {totalPages}
            </p>
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={page <= 1 || isLoading}
                onClick={() => fetchSessions(page - 1)}
              >
                <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Previous
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={page >= totalPages || isLoading}
                onClick={() => fetchSessions(page + 1)}
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Button>
            </div>
          </div>
        )}
      </Card>
    </PageShell>
  )
}
