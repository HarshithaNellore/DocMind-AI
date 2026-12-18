import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  FileText,
  HardDrive,
  MessageSquare,
  Sparkles,
  Upload,
} from 'lucide-react'
import PageShell from '../components/common/PageShell'
import Card from '../components/common/Card'
import EmptyState from '../components/common/EmptyState'
import Button from '../components/common/Button'
import LoadingSpinner from '../components/common/LoadingSpinner'
import { useAuth } from '../hooks/useAuth'
import { documentService } from '../services/documentService'
import { chatService } from '../services/chatService'
import { getApiErrorMessage } from '../utils/error'
import { formatDateTime, formatFileSizeFromMb, formatUploadDate } from '../utils/format'

export default function Dashboard() {
  const { user, isAuthenticated } = useAuth()
  const [recentDocs, setRecentDocs] = useState([])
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
      setRecentDocs(docsResult.value.items || [])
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
          setRecentDocs(docsResult.value.items || [])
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

  const metricCards = [
    {
      id: 'documents',
      label: 'Documents',
      value: summary ? String(summary.total_documents) : '—',
      caption: 'Stored in MySQL library',
      icon: FileText,
    },
    {
      id: 'pages',
      label: 'Total Pages',
      value:
        summary && summary.total_pdf_pages !== null
          ? String(summary.total_pdf_pages)
          : '—',
      caption:
        summary && summary.total_pdf_pages === null
          ? 'Unavailable (DOCX/TXT do not report pages)'
          : 'Indexed across PDFs',
      icon: BookOpen,
    },
    {
      id: 'storage',
      label: 'Storage Used',
      value: summary ? `${summary.total_storage_mb.toFixed(2)} MB` : '—',
      caption: 'Up to 50 MB per file',
      icon: HardDrive,
    },
  ]

  return (
    <PageShell
      title="Dashboard"
      description="Overview of your document library and workspace activity."
    >
      {/* Welcome / Introduction */}
      <Card>
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 rounded-[8px] bg-[#EEF2FF] px-2.5 py-1 text-xs font-medium text-[#4F46E5]">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              <span>DocMind AI · Document Intelligence</span>
            </div>
            <h3 className="text-lg font-semibold tracking-tight text-[#0F172A]">
              {isAuthenticated
                ? `Welcome back, ${user?.username}`
                : 'Welcome to your DocMind AI workspace'}
            </h3>
            <p className="max-w-2xl text-sm leading-relaxed text-[#64748B]">
              Upload PDF, DOCX, and TXT files to build an isolated vector knowledge base,
              generate structured summaries, and run source-grounded conversations with your documents.
            </p>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2.5">
            <Link to="/documents">
              <Button variant="secondary" size="md">
                <Upload className="h-4 w-4" aria-hidden="true" />
                Documents
              </Button>
            </Link>
            <Link to="/chat">
              <Button variant="primary" size="md">
                <MessageSquare className="h-4 w-4" aria-hidden="true" />
                Chat Workspace
              </Button>
            </Link>
          </div>
        </div>
      </Card>

      {/* Library Metrics (from MySQL Document aggregates) */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {metricCards.map((metric) => {
          const Icon = metric.icon
          return (
            <Card key={metric.id} padding="p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-[#64748B]">
                    {metric.label}
                  </p>
                  <p className="mt-2 text-2xl font-semibold tracking-tight text-[#0F172A]">
                    {metric.value}
                  </p>
                  <p className="mt-1 text-xs text-[#64748B]">{metric.caption}</p>
                </div>
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
                  <Icon className="h-4.5 w-4.5" aria-hidden="true" />
                </div>
              </div>
            </Card>
          )
        })}
      </div>

      {/* Document Overview & Recent Activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card padding="p-0" className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#E2E8F0] px-6 py-4">
            <div>
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Document Library Overview
              </h3>
              <p className="text-xs text-[#64748B]">
                Recent uploads and indexed files
              </p>
            </div>
            <Link
              to="/documents"
              className="inline-flex items-center gap-1 text-xs font-medium text-[#4F46E5] transition-colors hover:text-[#4338CA]"
            >
              Open library
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>

          {isLoading ? (
            <div className="py-12">
              <LoadingSpinner label="Loading library..." />
            </div>
          ) : docsError ? (
            <div className="p-6">
              <EmptyState
                icon={FileText}
                title="Could not load documents"
                description={docsError}
                action={
                  <Button variant="secondary" size="sm" onClick={fetchOverview}>
                    Retry
                  </Button>
                }
              />
            </div>
          ) : recentDocs.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={FileText}
                title="No documents uploaded yet"
                description="Upload a PDF, DOCX, or TXT file in Documents to start building your knowledge base."
                action={
                  <Link to="/documents">
                    <Button variant="secondary" size="sm">
                      Go to Documents
                    </Button>
                  </Link>
                }
              />
            </div>
          ) : (
            <div className="divide-y divide-[#E2E8F0]">
              {recentDocs.map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-center justify-between gap-3 px-6 py-3.5"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#EEF2FF] text-[#4F46E5]">
                      <FileText className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#0F172A]">
                        {doc.original_name}
                      </p>
                      <p className="text-xs text-[#64748B]">
                        {doc.file_type.toUpperCase()} · {formatFileSizeFromMb(doc.file_size)}
                      </p>
                    </div>
                  </div>
                  <span className="shrink-0 text-xs text-[#64748B]">
                    {formatUploadDate(doc.upload_date)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card padding="p-0" className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#E2E8F0] px-6 py-4">
            <div>
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Recent Chat Activity
              </h3>
              <p className="text-xs text-[#64748B]">
                Document-isolated RAG sessions
              </p>
            </div>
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
              <LoadingSpinner label="Loading recent chats..." />
            </div>
          ) : chatsError ? (
            <div className="p-6">
              <EmptyState
                icon={MessageSquare}
                title="Could not load recent chats"
                description={chatsError}
                action={
                  <Button variant="secondary" size="sm" onClick={fetchOverview}>
                    Retry
                  </Button>
                }
              />
            </div>
          ) : recentChats.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={MessageSquare}
                title="No conversations yet"
                description="Select an uploaded document in Chat Workspace to start a grounded conversation."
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
              {recentChats.map((session) => (
                <Link
                  key={session.session_id}
                  to={`/chat/${session.document_id}`}
                  className="flex items-center justify-between gap-3 px-6 py-3.5 transition-colors hover:bg-[#F8FAFC]/80"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#EEF2FF] text-[#4F46E5]">
                      <MessageSquare className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#0F172A]">
                        {session.document_name}
                      </p>
                      <p className="text-xs text-[#64748B]">
                        {session.message_count}{' '}
                        {session.message_count === 1 ? 'message' : 'messages'}
                      </p>
                    </div>
                  </div>
                  <span className="shrink-0 text-xs text-[#64748B]">
                    {formatDateTime(session.last_updated)}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  )
}
