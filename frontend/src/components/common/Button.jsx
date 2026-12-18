import { Loader2 } from 'lucide-react'

const VARIANT_CLASSES = {
  primary:
    'bg-[#6366F1] text-white hover:bg-[#4F46E5] border border-transparent shadow-[0_1px_2px_rgba(15,23,42,0.06)]',
  secondary:
    'bg-white text-[#0F172A] hover:bg-[#F8FAFC] border border-[#E2E8F0] shadow-[0_1px_2px_rgba(15,23,42,0.03)]',
  ghost:
    'bg-transparent text-[#64748B] hover:text-[#0F172A] hover:bg-[#F1F5F9] border border-transparent',
  danger:
    'bg-red-600 text-white hover:bg-red-700 border border-transparent shadow-[0_1px_2px_rgba(15,23,42,0.06)]',
}

const SIZE_CLASSES = {
  sm: 'h-8 px-3 text-xs rounded-[10px] gap-1.5',
  md: 'h-10 px-4 text-sm rounded-[10px] gap-2',
  lg: 'h-11 px-5 text-sm rounded-[12px] gap-2',
}

export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  isLoading = false,
  disabled = false,
  className = '',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || isLoading}
      className={`inline-flex items-center justify-center font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6366F1] disabled:cursor-not-allowed disabled:opacity-50 ${VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary} ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${className}`}
      {...props}
    >
      {isLoading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  )
}
