import docmindLogo from '../../assets/docmind-logo.webp'

const SIZE_CLASSES = {
  sm: 'h-7 w-7 rounded-[8px]',
  md: 'h-9 w-9 rounded-[10px]',
  lg: 'h-10 w-10 rounded-[10px]',
}

export default function BrandLogo({ size = 'md', className = '' }) {
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.md

  return (
    <img
      src={docmindLogo}
      alt="DocMind AI"
      width={256}
      height={256}
      className={`shrink-0 select-none object-cover shadow-[0_1px_3px_rgba(15,23,42,0.18)] ring-1 ring-black/5 ${sizeClass} ${className}`}
    />
  )
}
