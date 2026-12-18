import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import Button from '../components/common/Button'

export default function NotFound() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] px-4">
      <div className="w-full max-w-md rounded-[14px] border border-[#E2E8F0] bg-white p-8 text-center shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#6366F1]">
          404
        </p>
        <h1 className="mt-2 text-xl font-semibold text-[#0F172A]">
          Page not found
        </h1>
        <p className="mt-2 text-sm text-[#64748B]">
          The page you requested does not exist in DocMind AI.
        </p>
        <div className="mt-6">
          <Link to="/dashboard">
            <Button variant="primary">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to Dashboard
            </Button>
          </Link>
        </div>
      </div>
    </div>
  )
}
