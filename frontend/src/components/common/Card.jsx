export default function Card({ children, className = '', padding = 'p-6' }) {
  return (
    <section
      className={`rounded-[12px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.03)] ${padding} ${className}`}
    >
      {children}
    </section>
  )
}
