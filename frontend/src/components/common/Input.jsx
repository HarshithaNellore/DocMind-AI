import { forwardRef, useId } from 'react'

const Input = forwardRef(function Input(
  { label, error, helperText, id, className = '', ...props },
  ref
) {
  const generatedId = useId()
  const inputId = id || generatedId

  return (
    <div className="space-y-1.5">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-[#0F172A]"
        >
          {label}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        aria-invalid={Boolean(error)}
        className={`w-full rounded-[10px] border bg-white px-3.5 py-2.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors duration-150 focus:outline-none focus:ring-2 focus:ring-[#6366F1]/20 ${
          error
            ? 'border-red-400 focus:border-red-500'
            : 'border-[#E2E8F0] focus:border-[#6366F1]'
        } ${className}`}
        {...props}
      />
      {error ? (
        <p className="text-xs text-red-600" role="alert">
          {error}
        </p>
      ) : helperText ? (
        <p className="text-xs text-[#64748B]">{helperText}</p>
      ) : null}
    </div>
  )
})

export default Input
