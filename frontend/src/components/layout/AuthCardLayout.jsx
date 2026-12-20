import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import BrandLogo from '../common/BrandLogo'
import authIllustration from '../../assets/auth-illustration.webp'

const AUTH_REQUIRED = import.meta.env.VITE_AUTH_REQUIRED !== 'false'

export default function AuthCardLayout({
  title,
  subtitle,
  children,
  footer,
  illustration = authIllustration,
  illustrationAlt = 'Secure account sign-in illustration',
  illustrationTitle = 'Secure, isolated document workspaces',
  illustrationDescription = 'Your documents, vector indexes, and conversations stay private to your account.',
  illustrationPosition = 'right',
  illustrationWidth = 450,
  illustrationHeight = 450,
  illustrationMaxWidthClass = 'max-w-[400px]',
  illustrationPanelBgClass = 'bg-[#EEF2FF]/60',
  formPanelBgClass = 'bg-white',
}) {
  const isMediaLeft = illustrationPosition === 'left'

  return (
    <div className="min-h-screen bg-white lg:grid lg:grid-cols-2">
      {/* Form column */}
      <div
        className={`flex min-h-screen flex-col items-center justify-center px-6 py-10 sm:px-10 lg:px-12 ${formPanelBgClass} ${
          isMediaLeft ? 'lg:order-2' : 'lg:order-1'
        }`}
      >
        <div className="w-full max-w-[400px]">
          <div className="mb-7">
            <Link
              to="/dashboard"
              className="mb-6 inline-flex items-center gap-2.5 text-[#0F172A] transition-opacity hover:opacity-90"
              aria-label="DocMind AI"
            >
              <BrandLogo size="lg" />
              <span className="text-base font-semibold tracking-tight">
                DocMind AI
              </span>
            </Link>

            <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
              {title}
            </h1>
            {subtitle && (
              <p className="mt-1.5 text-sm text-[#64748B]">{subtitle}</p>
            )}
          </div>

          <div>{children}</div>

          {footer && (
            <div className="mt-6 text-center text-sm text-[#64748B]">
              {footer}
            </div>
          )}

          {!AUTH_REQUIRED && (
            <div className="mt-5 text-center">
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

      {/* Illustration column */}
      <div
        className={`hidden min-h-screen flex-col items-center justify-center px-10 py-12 lg:flex xl:px-16 ${illustrationPanelBgClass} ${
          isMediaLeft
            ? 'border-r border-[#E2E8F0]/70 lg:order-1'
            : 'border-l border-[#E2E8F0]/70 lg:order-2'
        }`}
      >
        <div className="flex w-full max-w-[560px] flex-col items-center text-center">
          <img
            src={illustration}
            alt={illustrationAlt}
            width={illustrationWidth}
            height={illustrationHeight}
            className={`h-auto w-full ${illustrationMaxWidthClass} select-none object-contain`}
          />
          <h2 className="mt-6 text-lg font-semibold tracking-tight text-[#0F172A]">
            {illustrationTitle}
          </h2>
          <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-[#64748B]">
            {illustrationDescription}
          </p>
        </div>
      </div>
    </div>
  )
}
