import { Bot, CheckCircle2, FileText, Sparkles, User } from 'lucide-react'

const SAMPLE_DOCS = [
  { name: 'architecture-spec.pdf', meta: 'PDF · 12 pages', active: true },
  { name: 'onboarding-guide.docx', meta: 'DOCX · Indexed', active: false },
  { name: 'meeting-notes.txt', meta: 'TXT · Indexed', active: false },
]

export default function HeroPreview() {
  return (
    <div className="w-full">
      <div className="overflow-hidden rounded-[16px] border border-[#E2E8F0] bg-white shadow-[0_24px_60px_-20px_rgba(15,23,42,0.14)]">
        {/* Window bar */}
        <div className="flex items-center justify-between border-b border-[#E2E8F0] bg-[#F8FAFC] px-4 py-2.5">
          <div className="flex items-center gap-1.5" aria-hidden="true">
            <span className="h-2.5 w-2.5 rounded-full bg-[#CBD5E1]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#CBD5E1]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#CBD5E1]" />
          </div>
          <span className="text-[11px] font-medium text-[#64748B]">
            DocMind AI — Workspace Preview
          </span>
          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700">
            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
            Grounded
          </span>
        </div>

        {/* Workspace interior preview */}
        <div className="grid grid-cols-1 md:grid-cols-12">
          {/* Left document list */}
          <div className="hidden border-r border-[#E2E8F0] bg-[#F8FAFC]/60 p-4 md:col-span-4 md:block">
            <p className="mb-3 px-2 text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
              Document Library
            </p>
            <div className="space-y-1.5">
              {SAMPLE_DOCS.map((doc) => (
                <div
                  key={doc.name}
                  className={`flex items-center gap-2.5 rounded-[10px] px-2.5 py-2 text-left transition-colors ${
                    doc.active
                      ? 'bg-[#EEF2FF] text-[#4F46E5]'
                      : 'text-[#475569]'
                  }`}
                >
                  <FileText className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-[#0F172A]">
                      {doc.name}
                    </p>
                    <p className="text-[11px] text-[#64748B]">{doc.meta}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Right chat preview */}
          <div className="flex flex-col justify-between bg-white p-5 sm:p-6 md:col-span-8">
            <div className="space-y-4">
              {/* User message */}
              <div className="flex items-start justify-end gap-2.5">
                <div className="max-w-[85%] rounded-[12px] bg-[#6366F1] px-3.5 py-2.5 text-left text-xs leading-relaxed text-white sm:text-sm">
                  What is the target recovery time objective outlined in the specification?
                </div>
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#F1F5F9] text-[#64748B]">
                  <User className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </div>

              {/* Assistant message */}
              <div className="flex items-start gap-2.5">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#EEF2FF] text-[#4F46E5]">
                  <Bot className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1 space-y-2">
                  <div className="rounded-[12px] border border-[#E2E8F0] bg-[#F8FAFC]/60 px-3.5 py-2.5 text-left text-xs leading-relaxed text-[#0F172A] sm:text-sm">
                    The failover section specifies a Recovery Time Objective (RTO) of{' '}
                    <span className="font-semibold">15 minutes</span> and a Recovery Point
                    Objective (RPO) of <span className="font-semibold">5 minutes</span>, backed
                    by daily snapshots.
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 px-0.5 text-[11px] text-[#64748B]">
                    <span className="font-medium text-[#475569]">Sources:</span>
                    <span className="rounded bg-[#EEF2FF] px-1.5 py-0.5 font-medium text-[#4F46E5]">
                      architecture-spec.pdf · Page 4
                    </span>
                    <span className="rounded border border-[#E2E8F0] bg-white px-1.5 py-0.5 text-[#64748B]">
                      Chunk 7
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Subtle input mockup */}
            <div className="mt-5 flex items-center justify-between rounded-[10px] border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2.5 text-xs text-[#94A3B8]">
              <span>Ask a follow-up question about your document...</span>
              <span className="inline-flex items-center gap-1 rounded-[7px] bg-[#6366F1] px-2.5 py-1 text-[11px] font-medium text-white">
                <Sparkles className="h-3 w-3" aria-hidden="true" />
                Ask
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
