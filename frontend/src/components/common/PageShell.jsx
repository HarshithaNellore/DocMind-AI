export default function PageShell({ title, description, children }) {
  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
          {title}
        </h2>
        {description && (
          <p className="text-sm text-[#64748B]">{description}</p>
        )}
      </div>
      {children}
    </div>
  )
}
