import { Link } from 'react-router-dom'
import { ArrowLeft, FileText } from 'lucide-react'

const AUTH_REQUIRED = import.meta.env.VITE_AUTH_REQUIRED !== 'false'

export default function AuthCardLayout({ title, subtitle, children, footer }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F8FAFC] px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center">
          <Link
            to="/dashboard"
            className="mb-4 flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#6366F1] text-white shadow-[0_1px_2px_rgba(79,70,229,0.25)] transition-colors hover:bg-[#4F46E5]"
            aria-label="DocMind AI"
          >
            <FileText className="h-5 w-5" aria-hidden="true" />
          </Link>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
            {title}
          </h1>
          {subtitle && (
            <p className="mt-1 text-sm text-[#64748B]">{subtitle}</p>
          )}
        </div>

        <div className="rounded-[14px] border border-[#E2E8F0] bg-white p-6 shadow-[0_1px_3px_rgba(15,23,42,0.04)] sm:p-7">
          {children}
        </div>

        {footer && (
          <div className="text-center text-sm text-[#64748B]">{footer}</div>
        )}

        {!AUTH_REQUIRED && (
          <div className="text-center">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#64748B] transition-colors hover:text-[#0F172A]"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Return to workspace preview
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
