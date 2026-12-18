import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FileCode2,
  FileSpreadsheet,
  FileText,
  Loader2,
  MessageSquare,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import toast from 'react-hot-toast'
import PageShell from '../components/common/PageShell'
import Card from '../components/common/Card'
import EmptyState from '../components/common/EmptyState'
import Button from '../components/common/Button'
import Modal from '../components/common/Modal'
import LoadingSpinner from '../components/common/LoadingSpinner'
import { documentService } from '../services/documentService'
import { getApiErrorMessage } from '../utils/error'
import { formatFileSizeFromMb, formatUploadDate } from '../utils/format'

const MAX_FILE_SIZE_MB = 50
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.txt']
const PAGE_SIZE = 10

const SUPPORTED_FORMATS = [
  {
    ext: 'PDF',
    detail: 'Up to 1,000 pages · PyMuPDF extraction',
    icon: FileText,
  },
  {
    ext: 'DOCX',
    detail: 'Validated Word archives · python-docx',
    icon: FileSpreadsheet,
  },
  {
    ext: 'TXT',
    detail: 'UTF-8 plain text documents',
    icon: FileCode2,
  },
]

function hasSupportedExtension(fileName) {
  const lower = fileName.toLowerCase()
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext))
}

export default function Documents() {
  const [documents, setDocuments] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const [isDragging, setIsDragging] = useState(false)
  const [uploadState, setUploadState] = useState(null)

  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isDeleting, setIsDeleting] = useState(false)

  const fileInputRef = useRef(null)

  const fetchDocuments = useCallback(async (targetPage = 1) => {
    setIsLoading(true)
    setLoadError('')
    try {
      const data = await documentService.list({
        page: targetPage,
        page_size: PAGE_SIZE,
      })
      setDocuments(data.items || [])
      setTotal(data.total || 0)
      setPage(data.page || targetPage)
      setTotalPages(data.total_pages || 0)
    } catch (error) {
      setLoadError(getApiErrorMessage(error, 'Could not load your documents.'))
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    documentService
      .list({ page: 1, page_size: PAGE_SIZE })
      .then((data) => {
        if (!active) return
        setDocuments(data.items || [])
        setTotal(data.total || 0)
        setPage(data.page || 1)
        setTotalPages(data.total_pages || 0)
        setLoadError('')
      })
      .catch((error) => {
        if (!active) return
        setLoadError(getApiErrorMessage(error, 'Could not load your documents.'))
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const processSelectedFiles = async (fileList) => {
    const files = Array.from(fileList || [])
    if (files.length === 0 || uploadState?.active) return

    const validFiles = []
    for (const file of files) {
      if (!hasSupportedExtension(file.name)) {
        toast.error(`${file.name}: Only PDF, DOCX, and TXT files are supported.`)
        continue
      }
      if (file.size === 0) {
        toast.error(`${file.name}: The selected file is empty.`)
        continue
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        toast.error(`${file.name}: Files must be ${MAX_FILE_SIZE_MB} MB or smaller.`)
        continue
      }
      validFiles.push(file)
    }

    if (validFiles.length === 0) return

    let uploadedCount = 0
    for (let index = 0; index < validFiles.length; index += 1) {
      const file = validFiles[index]
      setUploadState({
        active: true,
        fileName: file.name,
        current: index + 1,
        total: validFiles.length,
        percent: 0,
        stage: 'uploading',
      })

      try {
        await documentService.upload(file, (event) => {
          if (!event.total) return
          const percent = Math.min(100, Math.round((event.loaded / event.total) * 100))
          setUploadState((prev) =>
            prev
              ? {
                  ...prev,
                  percent,
                  stage: percent >= 100 ? 'processing' : 'uploading',
                }
              : prev
          )
        })
        uploadedCount += 1
        toast.success(`Processed ${file.name}`)
      } catch (error) {
        toast.error(
          `${file.name}: ${getApiErrorMessage(error, 'Document processing failed.')}`
        )
      }
    }

    setUploadState(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
    if (uploadedCount > 0) {
      await fetchDocuments(1)
    }
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    processSelectedFiles(event.dataTransfer?.files)
  }

  const handleConfirmDelete = async () => {
    if (!deleteTarget || isDeleting) return
    setIsDeleting(true)
    try {
      await documentService.remove(deleteTarget.id)
      toast.success(`Deleted ${deleteTarget.original_name}`)
      const nextPage = documents.length === 1 && page > 1 ? page - 1 : page
      setDeleteTarget(null)
      await fetchDocuments(nextPage)
    } catch (error) {
      toast.error(getApiErrorMessage(error, 'Could not delete document.'))
    } finally {
      setIsDeleting(false)
    }
  }

  const isUploading = Boolean(uploadState?.active)

  return (
    <PageShell
      title="Documents"
      description="Upload and manage PDF, DOCX, and TXT files in your knowledge base."
    >
      {/* Upload Dropzone */}
      <Card>
        <div className="flex flex-col gap-5">
          <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-sm font-semibold text-[#0F172A]">
                Upload Documents
              </h3>
              <p className="text-xs text-[#64748B]">
                Files are chunked, embedded with all-MiniLM-L6-v2, and stored per user in ChromaDB.
              </p>
            </div>
            <span className="inline-flex w-fit items-center gap-1.5 rounded-[8px] border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-xs font-medium text-[#64748B]">
              <ShieldCheck className="h-3.5 w-3.5 text-[#6366F1]" aria-hidden="true" />
              Max {MAX_FILE_SIZE_MB} MB per file
            </span>
          </div>

          <div
            onDragOver={(event) => {
              event.preventDefault()
              if (!isUploading) setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-center rounded-[12px] border border-dashed px-6 py-9 text-center transition-colors ${
              isDragging
                ? 'border-[#6366F1] bg-[#EEF2FF]/60'
                : 'border-[#CBD5E1] bg-[#F8FAFC] hover:border-[#94A3B8]'
            }`}
          >
            <input
              ref={fileInputRef}
              id="document-file-input"
              name="files"
              type="file"
              accept=".pdf,.docx,.txt"
              multiple
              disabled={isUploading}
              onChange={(event) => processSelectedFiles(event.target.files)}
              className="sr-only"
            />

            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-[10px] border border-[#E2E8F0] bg-white text-[#6366F1]">
              {isUploading ? (
                <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              ) : (
                <UploadCloud className="h-5 w-5" aria-hidden="true" />
              )}
            </div>

            {isUploading ? (
              <div className="w-full max-w-md space-y-2">
                <p className="truncate text-sm font-medium text-[#0F172A]">
                  {uploadState.stage === 'processing'
                    ? `Processing & embedding ${uploadState.fileName}`
                    : `Uploading ${uploadState.fileName}`}{' '}
                  ({uploadState.current}/{uploadState.total})
                </p>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                  <div
                    className="h-full rounded-full bg-[#6366F1] transition-all duration-150"
                    style={{ width: `${uploadState.percent}%` }}
                  />
                </div>
                <p className="text-xs text-[#64748B]">
                  {uploadState.stage === 'processing'
                    ? 'Extracting text, chunking, and saving vectors to ChromaDB...'
                    : `${uploadState.percent}% uploaded`}
                </p>
              </div>
            ) : (
              <>
                <p className="text-sm font-medium text-[#0F172A]">
                  Drag and drop files here, or browse from your device
                </p>
                <p className="mt-1 max-w-md text-xs leading-relaxed text-[#64748B]">
                  Supports PDF, DOCX, and UTF-8 TXT files up to {MAX_FILE_SIZE_MB} MB each.
                </p>
                <div className="mt-4">
                  <Button
                    type="button"
                    variant="primary"
                    size="sm"
                    onClick={() => fileInputRef.current?.click()}
                  >
                    <UploadCloud className="h-4 w-4" aria-hidden="true" />
                    Choose files
                  </Button>
                </div>
              </>
            )}
          </div>

          {/* Supported Formats */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {SUPPORTED_FORMATS.map((fmt) => {
              const Icon = fmt.icon
              return (
                <div
                  key={fmt.ext}
                  className="flex items-start gap-3 rounded-[10px] border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-3"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] border border-[#E2E8F0] bg-white text-[#4F46E5]">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#0F172A]">{fmt.ext}</p>
                    <p className="mt-0.5 text-xs text-[#64748B]">{fmt.detail}</p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </Card>

      {/* Document Library Table */}
      <Card padding="p-0" className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] px-6 py-4">
          <div>
            <h3 className="text-sm font-semibold text-[#0F172A]">
              Document Library
            </h3>
            <p className="text-xs text-[#64748B]">
              {total === 0
                ? 'User-isolated files and vector index records'
                : `${total} ${total === 1 ? 'document' : 'documents'} indexed in your workspace`}
            </p>
          </div>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => fetchDocuments(page)}
            disabled={isLoading}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} aria-hidden="true" />
            Refresh
          </Button>
        </div>

        <div className="hidden grid-cols-12 border-b border-[#E2E8F0] bg-[#F8FAFC] px-6 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-[#64748B] sm:grid">
          <div className="col-span-5">Document</div>
          <div className="col-span-2">Type</div>
          <div className="col-span-2">Size</div>
          <div className="col-span-2">Uploaded</div>
          <div className="col-span-1 text-right">Action</div>
        </div>

        {isLoading ? (
          <div className="py-12">
            <LoadingSpinner label="Loading documents..." />
          </div>
        ) : loadError ? (
          <div className="p-6">
            <EmptyState
              icon={FileText}
              title="Unable to load documents"
              description={loadError}
              action={
                <Button variant="secondary" size="sm" onClick={() => fetchDocuments(page)}>
                  Try again
                </Button>
              }
            />
          </div>
        ) : documents.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={FileText}
              title="No documents in your library"
              description="Upload a PDF, DOCX, or TXT file above to index it into your workspace knowledge base."
            />
          </div>
        ) : (
          <div className="divide-y divide-[#E2E8F0]">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="grid grid-cols-1 items-center gap-3 px-6 py-4 transition-colors hover:bg-[#F8FAFC]/70 sm:grid-cols-12"
              >
                <div className="min-w-0 sm:col-span-5">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#EEF2FF] text-[#4F46E5]">
                      <FileText className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#0F172A]">
                        {doc.original_name}
                      </p>
                      <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-[#64748B]">
                        <span className="inline-flex items-center gap-1 text-emerald-700">
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Indexed
                        </span>
                        {typeof doc.page_count === 'number' && (
                          <span>{doc.page_count} {doc.page_count === 1 ? 'page' : 'pages'}</span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs sm:col-span-2 sm:block">
                  <span className="font-medium text-[#64748B] sm:hidden">Type</span>
                  <span className="inline-flex rounded-[6px] border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 font-semibold uppercase text-[#0F172A]">
                    {doc.file_type}
                  </span>
                </div>

                <div className="flex items-center justify-between text-sm text-[#64748B] sm:col-span-2 sm:block">
                  <span className="text-xs font-medium sm:hidden">Size</span>
                  <span>{formatFileSizeFromMb(doc.file_size)}</span>
                </div>

                <div className="flex items-center justify-between text-sm text-[#64748B] sm:col-span-2 sm:block">
                  <span className="text-xs font-medium sm:hidden">Uploaded</span>
                  <span>{formatUploadDate(doc.upload_date)}</span>
                </div>

                <div className="flex justify-end gap-1 sm:col-span-1">
                  <Link
                    to={`/chat/${doc.id}`}
                    aria-label={`Chat with ${doc.original_name}`}
                    title={`Chat with ${doc.original_name}`}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] text-[#64748B] transition-colors hover:bg-[#EEF2FF] hover:text-[#4F46E5]"
                  >
                    <MessageSquare className="h-4 w-4" aria-hidden="true" />
                  </Link>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(doc)}
                    aria-label={`Delete ${doc.original_name}`}
                    title={`Delete ${doc.original_name}`}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] text-[#64748B] transition-colors hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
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
                onClick={() => fetchDocuments(page - 1)}
              >
                <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Previous
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={page >= totalPages || isLoading}
                onClick={() => fetchDocuments(page + 1)}
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={Boolean(deleteTarget)}
        onClose={() => {
          if (!isDeleting) setDeleteTarget(null)
        }}
        title="Delete document"
        description={
          deleteTarget
            ? `Permanently delete "${deleteTarget.original_name}", its ChromaDB vector chunks, and any associated chat history?`
            : ''
        }
      >
        <div className="flex justify-end gap-2.5 pt-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={isDeleting}
            onClick={() => setDeleteTarget(null)}
          >
            Cancel
          </Button>
          <Button
            variant="danger"
            size="sm"
            isLoading={isDeleting}
            onClick={handleConfirmDelete}
          >
            Delete document
          </Button>
        </div>
      </Modal>
    </PageShell>
  )
}
