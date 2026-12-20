import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  Bot,
  ChevronDown,
  ChevronRight,
  FileText,
  Loader2,
  MessageSquare,
  Send,
  Sparkles,
  Trash2,
  Upload,
  User,
} from 'lucide-react'
import toast from 'react-hot-toast'
import PageShell from '../components/common/PageShell'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadingSpinner from '../components/common/LoadingSpinner'
import Modal from '../components/common/Modal'
import { chatService } from '../services/chatService'
import { getApiErrorMessage } from '../utils/error'
import { formatDateTime } from '../utils/format'

const MAX_MESSAGE_LENGTH = 4000

function formatSourceLabel(src) {
  const parts = [src.document_name]
  if (typeof src.page === 'number') {
    parts.push(`Page ${src.page}`)
  }
  if (src.chunk_id !== null && src.chunk_id !== undefined && String(src.chunk_id).trim() !== '') {
    parts.push(`Chunk ${src.chunk_id}`)
  }
  return parts.join(' · ')
}

function InlineMessageSources({ sources }) {
  const [expanded, setExpanded] = useState(false)

  if (!sources || sources.length === 0) return null

  const hasExcerpts = sources.some((src) => Boolean(src.excerpt))

  return (
    <div className="pt-1 text-xs text-[#64748B]">
      <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
        {hasExcerpts ? (
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            aria-expanded={expanded}
            className="inline-flex items-center gap-1 font-medium text-[#64748B] transition-colors hover:text-[#0F172A]"
          >
            {expanded ? (
              <ChevronDown className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            )}
            <span>Sources:</span>
          </button>
        ) : (
          <span className="font-medium">Sources:</span>
        )}
        <div className="flex min-w-0 flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[#64748B]">
          {sources.map((src, idx) => (
            <span
              key={`${src.document_name}-${src.page ?? 'na'}-${src.chunk_id ?? idx}`}
              className="max-w-full break-words sm:truncate sm:whitespace-nowrap"
            >
              [{formatSourceLabel(src)}]
            </span>
          ))}
        </div>
      </div>

      {expanded && hasExcerpts && (
        <ul className="mt-2 space-y-2 border-l-2 border-[#E2E8F0] pl-3">
          {sources.map((src, idx) => (
            <li key={`${src.document_name}-${src.page ?? 'na'}-${src.chunk_id ?? idx}`}>
              <p className="font-medium text-[#475569]">{formatSourceLabel(src)}</p>
              {src.excerpt && (
                <p className="mt-0.5 leading-relaxed text-[#64748B]">{src.excerpt}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function ChatWorkspace() {
  const { conversationId } = useParams()
  const navigate = useNavigate()

  const [documents, setDocuments] = useState([])
  const [docsLoading, setDocsLoading] = useState(true)
  const [docsError, setDocsError] = useState('')

  const [selectedDocId, setSelectedDocId] = useState(() =>
    conversationId ? Number(conversationId) : null
  )
  const [loadedHistoryDocId, setLoadedHistoryDocId] = useState(null)
  const [messages, setMessages] = useState([])
  const [historyError, setHistoryError] = useState('')
  const historyLoading = Boolean(selectedDocId) && loadedHistoryDocId !== selectedDocId

  const [draft, setDraft] = useState('')
  const [isGenerating, setIsGenerating] = useState(false)
  const [clearModalOpen, setClearModalOpen] = useState(false)
  const [isClearing, setIsClearing] = useState(false)

  const messagesEndRef = useRef(null)

  // Load documents eligible for chat
  useEffect(() => {
    let active = true
    chatService
      .listDocuments()
      .then((items) => {
        if (!active) return
        const docList = Array.isArray(items) ? items : []
        setDocuments(docList)
        setDocsError('')

        if (docList.length === 0) {
          setSelectedDocId(null)
          return
        }

        const routeId = conversationId ? Number(conversationId) : null
        const matchingDoc = routeId ? docList.find((doc) => doc.id === routeId) : null
        if (matchingDoc) {
          setSelectedDocId(matchingDoc.id)
        } else if (!routeId) {
          setSelectedDocId(docList[0].id)
        } else {
          setSelectedDocId(null)
          setHistoryError('The requested document was not found in your workspace.')
        }
      })
      .catch((error) => {
        if (!active) return
        setDocsError(getApiErrorMessage(error, 'Could not load your documents.'))
      })
      .finally(() => {
        if (active) setDocsLoading(false)
      })

    return () => {
      active = false
    }
  }, [conversationId])

  const activeDoc = useMemo(
    () => documents.find((doc) => doc.id === selectedDocId) || null,
    [documents, selectedDocId]
  )

  // Load persisted messages when active document changes
  useEffect(() => {
    if (!selectedDocId) return undefined

    let active = true
    chatService
      .getDocumentHistory(selectedDocId)
      .then((data) => {
        if (!active) return
        const loaded = (data.messages || []).map((msg) => ({
          ...msg,
          sources: msg.sources || [],
        }))
        setMessages(loaded)
        setHistoryError('')
      })
      .catch((error) => {
        if (!active) return
        setMessages([])
        setHistoryError(getApiErrorMessage(error, 'Could not load conversation history.'))
      })
      .finally(() => {
        if (active) setLoadedHistoryDocId(selectedDocId)
      })

    return () => {
      active = false
    }
  }, [selectedDocId])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, isGenerating])

  const handleSelectDocument = (event) => {
    const nextId = Number(event.target.value)
    if (!nextId || nextId === selectedDocId || isGenerating) return
    setSelectedDocId(nextId)
    navigate(`/chat/${nextId}`)
  }

  const handleSend = useCallback(async () => {
    const trimmed = draft.trim()
    if (!trimmed || !selectedDocId || isGenerating) return
    if (trimmed.length > MAX_MESSAGE_LENGTH) {
      toast.error(`Message must be ${MAX_MESSAGE_LENGTH} characters or fewer.`)
      return
    }

    setIsGenerating(true)
    const previousDraft = draft
    setDraft('')

    try {
      const result = await chatService.sendMessage(selectedDocId, trimmed)
      const turnSources = result.sources || []
      setMessages((prev) => [
        ...prev,
        { ...result.user_message, sources: [] },
        { ...result.assistant_message, sources: turnSources },
      ])
    } catch (error) {
      setDraft(previousDraft)
      toast.error(
        getApiErrorMessage(error, 'Could not generate a response. Please try again.')
      )
    } finally {
      setIsGenerating(false)
    }
  }, [draft, isGenerating, selectedDocId])

  const handleSummarize = async () => {
    if (!selectedDocId || isGenerating) return
    setIsGenerating(true)
    try {
      const result = await chatService.summarizeDocument(selectedDocId)
      const turnSources = result.sources || []
      setMessages((prev) => [
        ...prev,
        { ...result.user_message, sources: [] },
        { ...result.assistant_message, sources: turnSources },
      ])
      toast.success('Summary generated')
    } catch (error) {
      toast.error(
        getApiErrorMessage(error, 'Could not generate a summary. Please try again.')
      )
    } finally {
      setIsGenerating(false)
    }
  }

  const handleClearChat = async () => {
    if (!selectedDocId || isClearing) return
    setIsClearing(true)
    try {
      await chatService.clearHistory(selectedDocId)
      setMessages([])
      setClearModalOpen(false)
      toast.success('Conversation history cleared')
    } catch (error) {
      toast.error(getApiErrorMessage(error, 'Could not clear conversation history.'))
    } finally {
      setIsClearing(false)
    }
  }

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSend()
    }
  }

  if (docsLoading) {
    return (
      <PageShell
        title="Chat Workspace"
        description="Ask questions and generate summaries grounded in your documents."
      >
        <div className="py-16">
          <LoadingSpinner label="Loading workspace documents..." />
        </div>
      </PageShell>
    )
  }

  if (docsError) {
    return (
      <PageShell
        title="Chat Workspace"
        description="Ask questions and generate summaries grounded in your documents."
      >
        <EmptyState
          icon={FileText}
          title="Unable to load documents"
          description={docsError}
          action={
            <Button variant="secondary" size="sm" onClick={() => navigate(0)}>
              Retry
            </Button>
          }
        />
      </PageShell>
    )
  }

  if (documents.length === 0) {
    return (
      <PageShell
        title="Chat Workspace"
        description="Ask questions and generate summaries grounded in your documents."
      >
        <EmptyState
          icon={FileText}
          title="No documents available for chat"
          description="Upload a PDF, DOCX, or TXT document first to start a grounded Q&A conversation."
          action={
            <Link to="/documents">
              <Button variant="primary" size="sm">
                <Upload className="h-4 w-4" aria-hidden="true" />
                Go to Documents
              </Button>
            </Link>
          }
        />
      </PageShell>
    )
  }

  return (
    <div className="flex h-[calc(100vh-6rem)] min-h-[480px] flex-col">
      {/* Compact Workspace Toolbar */}
      <div className="flex shrink-0 flex-col gap-2.5 border-b border-[#E2E8F0] pb-3.5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 flex-1 items-center gap-3">
          <h2 className="hidden shrink-0 text-xl font-semibold tracking-tight text-[#0F172A] sm:block">
            Chat Workspace
          </h2>
          <span className="hidden text-[#CBD5E1] sm:inline" aria-hidden="true">
            /
          </span>
          <div className="min-w-0 flex-1">
            <label htmlFor="chat-document-selector" className="sr-only">
              Select document for chat
            </label>
            <select
              id="chat-document-selector"
              name="document_id"
              value={selectedDocId ?? ''}
              disabled={isGenerating}
              onChange={handleSelectDocument}
              className="w-full max-w-md truncate rounded-[8px] border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-sm font-medium text-[#0F172A] focus:border-[#6366F1] focus:outline-none disabled:opacity-60"
            >
              {documents.map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.original_name} ({doc.file_type.toUpperCase()})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex shrink-0 items-center justify-end gap-1.5">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={!selectedDocId || isGenerating || historyLoading}
            onClick={handleSummarize}
          >
            <Sparkles className="h-3.5 w-3.5 text-[#4F46E5]" aria-hidden="true" />
            Summarize
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={!selectedDocId || isGenerating || messages.length === 0}
            onClick={() => setClearModalOpen(true)}
            aria-label="Clear conversation history"
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">Clear</span>
          </Button>
        </div>
      </div>

      {/* Focused Full-Width Conversation Thread */}
      <div className="flex-1 overflow-y-auto py-6">
        {historyLoading ? (
          <div className="flex h-full items-center justify-center py-16">
            <LoadingSpinner label="Loading conversation..." />
          </div>
        ) : historyError ? (
          <div className="py-10">
            <EmptyState
              icon={MessageSquare}
              title="Could not open conversation"
              description={historyError}
              action={
                <Link to="/documents">
                  <Button variant="secondary" size="sm">
                    Back to Documents
                  </Button>
                </Link>
              }
            />
          </div>
        ) : messages.length === 0 && !isGenerating ? (
          <div className="flex h-full flex-col items-center justify-center py-12 text-center">
            <MessageSquare className="mb-3 h-7 w-7 text-[#94A3B8]" aria-hidden="true" />
            <h3 className="text-base font-semibold text-[#0F172A]">
              Ask a question about {activeDoc?.original_name}
            </h3>
            <p className="mt-1.5 max-w-md text-sm text-[#64748B]">
              Responses are grounded strictly in content retrieved from this document,
              with source references shown directly beneath each answer.
            </p>
          </div>
        ) : (
          <div className="w-full space-y-6">
            {messages.map((msg) => {
              const isUser = msg.role === 'user'
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#EEF2FF] text-[#4F46E5]">
                      <Bot className="h-3.5 w-3.5" aria-hidden="true" />
                    </div>
                  )}

                  <div
                    className={`min-w-0 space-y-1.5 ${
                      isUser ? 'max-w-[82%] items-end text-right' : 'max-w-[94%] flex-1'
                    }`}
                  >
                    <div
                      className={`inline-block rounded-[12px] px-4 py-3 text-left text-sm leading-relaxed ${
                        isUser
                          ? 'bg-[#6366F1] text-white'
                          : 'bg-white text-[#0F172A] shadow-[0_1px_2px_rgba(15,23,42,0.04)] ring-1 ring-[#E2E8F0]'
                      }`}
                    >
                      <p className="whitespace-pre-wrap break-words">{msg.content}</p>
                    </div>

                    {!isUser && (
                      <div className="space-y-1 px-0.5">
                        <InlineMessageSources sources={msg.sources} />
                        <p className="text-[11px] tabular-nums text-[#94A3B8]">
                          {formatDateTime(msg.created_at)}
                        </p>
                      </div>
                    )}

                    {isUser && (
                      <p className="px-0.5 text-[11px] tabular-nums text-[#94A3B8]">
                        {formatDateTime(msg.created_at)}
                      </p>
                    )}
                  </div>

                  {isUser && (
                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#F1F5F9] text-[#64748B]">
                      <User className="h-3.5 w-3.5" aria-hidden="true" />
                    </div>
                  )}
                </div>
              )
            })}

            {isGenerating && (
              <div className="flex items-start gap-3">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#EEF2FF] text-[#4F46E5]">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                </div>
                <div className="rounded-[12px] bg-white px-4 py-3 text-sm text-[#64748B] ring-1 ring-[#E2E8F0]">
                  Retrieving document context and generating response...
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Composer */}
      <div className="shrink-0 pt-3">
        <div className="flex w-full items-end gap-2.5 rounded-[12px] border border-[#E2E8F0] bg-white p-2.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] focus-within:border-[#6366F1]">
          <textarea
            id="chat-message-input"
            name="message"
            rows={2}
            maxLength={MAX_MESSAGE_LENGTH}
            value={draft}
            disabled={!selectedDocId || isGenerating || Boolean(historyError)}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={handleKeyDown}
            aria-label="Ask a question about your document"
            placeholder={
              activeDoc
                ? 'Ask a question about this document...'
                : 'Select a document to ask a question...'
            }
            className="flex-1 resize-none bg-transparent px-1.5 py-1 text-sm text-[#0F172A] placeholder:text-[#94A3B8] focus:outline-none disabled:cursor-not-allowed"
          />
          <Button
            type="button"
            size="md"
            disabled={!selectedDocId || !draft.trim() || isGenerating || Boolean(historyError)}
            isLoading={isGenerating}
            onClick={handleSend}
            aria-label="Send message"
          >
            {!isGenerating && <Send className="h-4 w-4" aria-hidden="true" />}
            <span className="hidden sm:inline">Send</span>
          </Button>
        </div>
      </div>

      {/* Clear Conversation Modal */}
      <Modal
        isOpen={clearModalOpen}
        onClose={() => {
          if (!isClearing) setClearModalOpen(false)
        }}
        title="Clear conversation history"
        description={
          activeDoc
            ? `Delete all messages in the conversation for "${activeDoc.original_name}"? Your uploaded document and embeddings will remain intact.`
            : ''
        }
      >
        <div className="flex justify-end gap-2.5 pt-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={isClearing}
            onClick={() => setClearModalOpen(false)}
          >
            Cancel
          </Button>
          <Button
            variant="danger"
            size="sm"
            isLoading={isClearing}
            onClick={handleClearChat}
          >
            Clear history
          </Button>
        </div>
      </Modal>
    </div>
  )
}
