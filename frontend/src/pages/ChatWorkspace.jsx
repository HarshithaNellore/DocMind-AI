import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  BookOpen,
  Bot,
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
import Card from '../components/common/Card'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadingSpinner from '../components/common/LoadingSpinner'
import Modal from '../components/common/Modal'
import { chatService } from '../services/chatService'
import { getApiErrorMessage } from '../utils/error'
import { formatDateTime } from '../utils/format'

const MAX_MESSAGE_LENGTH = 4000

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
  const [activeCitations, setActiveCitations] = useState([])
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
        const lastWithSources = [...loaded]
          .reverse()
          .find((msg) => msg.role === 'assistant' && msg.sources.length > 0)
        setActiveCitations(lastWithSources ? lastWithSources.sources : [])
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
      setActiveCitations(turnSources)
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
      setActiveCitations(turnSources)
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
      setActiveCitations([])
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
        description="Ask questions and generate summaries grounded in your selected document."
      >
        <Card className="py-16">
          <LoadingSpinner label="Loading workspace documents..." />
        </Card>
      </PageShell>
    )
  }

  if (docsError) {
    return (
      <PageShell
        title="Chat Workspace"
        description="Ask questions and generate summaries grounded in your selected document."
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
        description="Ask questions and generate summaries grounded in your selected document."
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
    <PageShell
      title={activeDoc ? `Chat · ${activeDoc.original_name}` : 'Chat Workspace'}
      description="Ask questions and generate summaries grounded in your selected document."
    >
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Main Conversational Panel */}
        <Card padding="p-0" className="flex min-h-[580px] max-h-[76vh] flex-col overflow-hidden xl:col-span-8">
          {/* Document Selector Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] px-5 py-3.5">
            <div className="flex min-w-0 flex-1 items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#EEF2FF] text-[#4F46E5]">
                <FileText className="h-4 w-4" aria-hidden="true" />
              </div>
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
                  className="w-full max-w-sm truncate rounded-[8px] border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-sm font-medium text-[#0F172A] focus:border-[#6366F1] focus:outline-none disabled:opacity-60"
                >
                  {documents.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.original_name} ({doc.file_type.toUpperCase()})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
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

          {/* Message Thread */}
          <div className="flex-1 overflow-y-auto bg-[#F8FAFC]/60 px-4 py-5 sm:px-6">
            {historyLoading ? (
              <div className="flex h-full items-center justify-center py-16">
                <LoadingSpinner label="Loading conversation..." />
              </div>
            ) : historyError ? (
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
            ) : messages.length === 0 && !isGenerating ? (
              <div className="flex h-full flex-col items-center justify-center py-10 text-center">
                <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#EEF2FF] text-[#4F46E5]">
                  <MessageSquare className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="text-base font-semibold text-[#0F172A]">
                  Ask a question about {activeDoc?.original_name}
                </h3>
                <p className="mt-1.5 max-w-md text-sm text-[#64748B]">
                  Answers are generated strictly from chunks retrieved from this document,
                  with source citations shown alongside each response.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {messages.map((msg) => {
                  const isUser = msg.role === 'user'
                  return (
                    <div
                      key={msg.id}
                      className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                    >
                      {!isUser && (
                        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
                          <Bot className="h-4 w-4" aria-hidden="true" />
                        </div>
                      )}

                      <div
                        className={`max-w-[85%] space-y-2 rounded-[12px] px-4 py-3 text-sm leading-relaxed ${
                          isUser
                            ? 'bg-[#6366F1] text-white'
                            : 'border border-[#E2E8F0] bg-white text-[#0F172A] shadow-[0_1px_2px_rgba(15,23,42,0.03)]'
                        }`}
                      >
                        <p className="whitespace-pre-wrap break-words">{msg.content}</p>

                        {!isUser && msg.sources && msg.sources.length > 0 && (
                          <div className="border-t border-[#E2E8F0] pt-2.5">
                            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                              Sources ({msg.sources.length})
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                              {msg.sources.map((src, idx) => (
                                <span
                                  key={`${src.document_name}-${src.page ?? 'na'}-${src.chunk_id ?? idx}`}
                                  className="inline-flex items-center gap-1 rounded-[6px] border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[11px] font-medium text-[#0F172A]"
                                >
                                  <FileText className="h-3 w-3 text-[#4F46E5]" aria-hidden="true" />
                                  {src.document_name}
                                  {typeof src.page === 'number' && ` · p.${src.page}`}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        <p
                          className={`text-[11px] ${
                            isUser ? 'text-indigo-100' : 'text-[#94A3B8]'
                          }`}
                        >
                          {formatDateTime(msg.created_at)}
                        </p>
                      </div>

                      {isUser && (
                        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] border border-[#E2E8F0] bg-white text-[#64748B]">
                          <User className="h-4 w-4" aria-hidden="true" />
                        </div>
                      )}
                    </div>
                  )
                })}

                {isGenerating && (
                  <div className="flex items-start gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    </div>
                    <div className="rounded-[12px] border border-[#E2E8F0] bg-white px-4 py-3 text-sm text-[#64748B]">
                      Retrieving document context and generating response...
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Composer */}
          <div className="border-t border-[#E2E8F0] bg-white p-4">
            <div className="flex items-end gap-2.5 rounded-[12px] border border-[#E2E8F0] bg-[#F8FAFC] p-2.5 focus-within:border-[#6366F1] focus-within:bg-white">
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
                    ? `Ask about ${activeDoc.original_name}... (Enter to send, Shift+Enter for newline)`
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
        </Card>

        {/* Source Citations & Session Info Rail */}
        <div className="space-y-4 xl:col-span-4">
          <Card padding="p-5">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#4F46E5]" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Source Citations
              </h3>
            </div>
            <p className="mt-1 text-xs leading-relaxed text-[#64748B]">
              Supporting passages retrieved from ChromaDB for the latest response.
            </p>

            {activeCitations.length === 0 ? (
              <div className="mt-4 rounded-[10px] border border-dashed border-[#E2E8F0] bg-[#F8FAFC] px-4 py-6 text-center">
                <p className="text-xs font-medium text-[#64748B]">
                  {messages.length > 0
                    ? 'Ask a new question to view live chunk citations for that turn.'
                    : 'No citations yet for this session.'}
                </p>
              </div>
            ) : (
              <div className="mt-4 max-h-[420px] space-y-3 overflow-y-auto pr-1">
                {activeCitations.map((src, index) => (
                  <div
                    key={`${src.document_name}-${src.page ?? 'na'}-${src.chunk_id ?? index}`}
                    className="rounded-[10px] border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="truncate font-semibold text-[#0F172A]">
                        {src.document_name}
                      </span>
                      <div className="flex shrink-0 items-center gap-1.5 text-[11px] text-[#4F46E5]">
                        {typeof src.page === 'number' && (
                          <span className="rounded bg-[#EEF2FF] px-1.5 py-0.5 font-medium">
                            Page {src.page}
                          </span>
                        )}
                        {src.chunk_id && (
                          <span className="rounded bg-white px-1.5 py-0.5 text-[#64748B] border border-[#E2E8F0]">
                            Chunk {src.chunk_id}
                          </span>
                        )}
                      </div>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-[#475569]">
                      {src.excerpt}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card padding="p-5">
            <h3 className="text-sm font-semibold text-[#0F172A]">
              Session Details
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-[#64748B]">
              Each document maintains one persistent conversation session in MySQL (`ChatSession`).
              Retrieval is strictly filtered to the active document inside your user collection.
            </p>
          </Card>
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
    </PageShell>
  )
}
