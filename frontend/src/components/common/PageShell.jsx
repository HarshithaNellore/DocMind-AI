export default function PageShell({ title, description, children }) {
  return (
    <div className="space-y-6">
      <div className="border-b border-[#E2E8F0] pb-4">
        <h2 className="text-xl font-semibold tracking-tight text-[#0F172A]">
          {title}
        </h2>
        {description && (
          <p className="mt-1 text-sm text-[#64748B]">{description}</p>
        )}
      </div>
      {children}
    </div>
  )
}
