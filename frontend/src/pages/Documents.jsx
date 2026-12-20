import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ChevronLeft,
  ChevronRight,
  FileText,
  Loader2,
  MessageSquare,
  RefreshCw,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import toast from 'react-hot-toast'
import PageShell from '../components/common/PageShell'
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
      description="Upload and manage files in your knowledge base."
    >
      {/* Simplified Upload Area */}
      <section aria-labelledby="upload-documents-heading" className="space-y-3">
        <div>
          <h3
            id="upload-documents-heading"
            className="text-sm font-semibold text-[#0F172A]"
          >
            Upload Documents
          </h3>
          <p className="mt-0.5 text-xs text-[#64748B]">
            Add files to index them for grounded chat and summaries.
          </p>
        </div>

        <div
          onDragOver={(event) => {
            event.preventDefault()
            if (!isUploading) setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center rounded-[12px] border border-dashed px-6 py-8 text-center transition-colors ${
            isDragging
              ? 'border-[#6366F1] bg-[#EEF2FF]/60'
              : 'border-[#CBD5E1] bg-white hover:border-[#94A3B8]'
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

          {isUploading ? (
            <div className="w-full max-w-md space-y-2.5">
              <div className="flex items-center justify-center gap-2 text-sm font-medium text-[#0F172A]">
                <Loader2 className="h-4 w-4 animate-spin text-[#6366F1]" aria-hidden="true" />
                <span className="truncate">
                  {uploadState.stage === 'processing'
                    ? `Processing & embedding ${uploadState.fileName}`
                    : `Uploading ${uploadState.fileName}`}{' '}
                  ({uploadState.current}/{uploadState.total})
                </span>
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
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
              <UploadCloud className="mb-2.5 h-5 w-5 text-[#64748B]" aria-hidden="true" />
              <p className="text-sm font-medium text-[#0F172A]">
                Drag and drop files here, or browse from your device
              </p>
              <p className="mt-1 text-xs text-[#64748B]">
                Supported formats: PDF, DOCX, and TXT · Up to {MAX_FILE_SIZE_MB} MB per file
              </p>
              <div className="mt-4">
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => fileInputRef.current?.click()}
                >
                  Choose files
                </Button>
              </div>
            </>
          )}
        </div>
      </section>

      {/* Clean Open Document Library */}
      <section aria-labelledby="document-library-heading" className="pt-2">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] pb-3">
          <div className="flex items-baseline gap-2.5">
            <h3
              id="document-library-heading"
              className="text-sm font-semibold text-[#0F172A]"
            >
              Document Library
            </h3>
            {total > 0 && (
              <span className="text-xs tabular-nums text-[#64748B]">
                {total} {total === 1 ? 'file' : 'files'}
              </span>
            )}
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={() => fetchDocuments(page)}
            disabled={isLoading}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} aria-hidden="true" />
            Refresh
          </Button>
        </div>

        {isLoading ? (
          <div className="py-12">
            <LoadingSpinner label="Loading documents..." />
          </div>
        ) : loadError ? (
          <div className="py-8">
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
          <div className="py-10">
            <EmptyState
              icon={FileText}
              title="No documents in your library"
              description="Upload a PDF, DOCX, or TXT file to start building your knowledge base."
              action={
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() => fileInputRef.current?.click()}
                >
                  Upload Document
                </Button>
              }
            />
          </div>
        ) : (
          <>
            <div className="hidden grid-cols-12 border-b border-[#E2E8F0]/80 py-2.5 text-xs font-medium text-[#64748B] sm:grid">
              <div className="col-span-5">Name</div>
              <div className="col-span-1">Type</div>
              <div className="col-span-2">Size</div>
              <div className="col-span-2">Uploaded</div>
              <div className="col-span-1">Status</div>
              <div className="col-span-1 text-right">Actions</div>
            </div>

            <ul className="divide-y divide-[#E2E8F0]">
              {documents.map((doc) => (
                <li
                  key={doc.id}
                  className="-mx-2 grid grid-cols-1 items-center gap-2.5 rounded-[10px] px-2 py-3.5 transition-colors hover:bg-white sm:grid-cols-12 sm:gap-3"
                >
                  <div className="flex min-w-0 items-center gap-3 sm:col-span-5">
                    <FileText
                      className="h-4 w-4 shrink-0 text-[#64748B]"
                      aria-hidden="true"
                    />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#0F172A]">
                        {doc.original_name}
                      </p>
                      {typeof doc.page_count === 'number' && (
                        <p className="text-xs text-[#64748B]">
                          {doc.page_count} {doc.page_count === 1 ? 'page' : 'pages'}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-xs uppercase text-[#64748B] sm:col-span-1 sm:block">
                    <span className="font-medium normal-case sm:hidden">Type</span>
                    <span className="font-medium">{doc.file_type}</span>
                  </div>

                  <div className="flex items-center justify-between text-xs tabular-nums text-[#64748B] sm:col-span-2 sm:block">
                    <span className="font-medium sm:hidden">Size</span>
                    <span>{formatFileSizeFromMb(doc.file_size)}</span>
                  </div>

                  <div className="flex items-center justify-between text-xs tabular-nums text-[#64748B] sm:col-span-2 sm:block">
                    <span className="font-medium sm:hidden">Uploaded</span>
                    <span>{formatUploadDate(doc.upload_date)}</span>
                  </div>

                  <div className="flex items-center justify-between text-xs text-emerald-700 sm:col-span-1 sm:block">
                    <span className="font-medium text-[#64748B] sm:hidden">Status</span>
                    <span>Indexed</span>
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
                </li>
              ))}
            </ul>
          </>
        )}

        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[#E2E8F0] pt-4">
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
      </section>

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
