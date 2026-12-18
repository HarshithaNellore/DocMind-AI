import { Loader2 } from 'lucide-react'

export default function LoadingSpinner({ label = 'Loading...', fullPage = false }) {
  const content = (
    <div className="flex flex-col items-center justify-center gap-2.5 text-[#64748B]">
      <Loader2 className="h-6 w-6 animate-spin text-[#6366F1]" aria-hidden="true" />
      {label && <span className="text-sm font-medium">{label}</span>}
    </div>
  )

  if (fullPage) {
    return (
      <div className="flex min-h-screen w-full items-center justify-center bg-[#F8FAFC]">
        {content}
      </div>
    )
  }

  return content
}
