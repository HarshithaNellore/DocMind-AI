import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  FileText,
  FolderOpen,
  History,
  MessageSquare,
  Sparkles,
  Upload,
} from 'lucide-react'
import Button from '../components/common/Button'
import BrandLogo from '../components/common/BrandLogo'
import LandingNavbar from '../components/landing/LandingNavbar'
import HeroPreview from '../components/landing/HeroPreview'

const CURRENT_YEAR = new Date().getFullYear()

const FEATURES = [
  {
    icon: FileText,
    title: 'Intelligent Document Processing',
    description:
      'Upload and process PDF, DOCX, and TXT documents into a structured, searchable knowledge base.',
  },
  {
    icon: MessageSquare,
    title: 'AI-Powered Conversations',
    description:
      'Ask questions about your documents using natural language and follow up smoothly across turns.',
  },
  {
    icon: Sparkles,
    title: 'Context-Aware Answers',
    description:
      'Receive answers grounded strictly in the content retrieved from your selected uploaded document.',
  },
  {
    icon: BookOpen,
    title: 'Source Citations',
    description:
      'Trace answers back to the exact supporting document excerpts, chunk references, and pages where available.',
  },
  {
    icon: FolderOpen,
    title: 'Document Management',
    description:
      'Upload, inspect, organize, and remove documents cleanly from one private workspace.',
  },
  {
    icon: History,
    title: 'Persistent Chat History',
    description:
      'Pick up right where you left off with saved document conversations and restored source citations.',
  },
]

const STEPS = [
  {
    number: '01',
    icon: Upload,
    title: 'Upload your document',
    description:
      'Add PDF, DOCX, or TXT files up to 50 MB into your isolated personal document library.',
  },
  {
    number: '02',
    icon: Sparkles,
    title: 'Let DocMind AI process it',
    description:
      'Text is extracted, split into semantic chunks, embedded, and stored in your private vector index.',
  },
  {
    number: '03',
    icon: MessageSquare,
    title: 'Ask and verify with citations',
    description:
      'Chat naturally or generate a summary, with inline source references beneath each grounded answer.',
  },
]

export default function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#0F172A]">
      <LandingNavbar />

      <main className="flex-1">
        {/* Hero section */}
        <section
          id="home"
          className="relative overflow-hidden bg-[radial-gradient(ellipse_at_top_right,rgba(99,102,241,0.09),transparent_60%)] pb-16 pt-12 sm:pb-20 sm:pt-16 lg:pb-24 lg:pt-20"
        >
          <div className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
            <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-12">
              <div className="text-center lg:col-span-5 lg:text-left">
                <div className="mb-5 inline-flex items-center gap-1.5 rounded-full border border-[#E2E8F0] bg-white px-3.5 py-1 text-xs font-medium text-[#4F46E5] shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Document Intelligence &amp; Conversational RAG</span>
                </div>

                <h1 className="text-4xl font-bold leading-[1.08] tracking-[-0.03em] text-[#0F172A] sm:text-5xl xl:text-[56px]">
                  Your Documents. Understood.
                </h1>

                <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-[#64748B] sm:text-lg lg:mx-0">
                  Transform your documents into knowledge. Upload files, ask questions,
                  and get intelligent answers powered by AI.
                </p>

                <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row lg:justify-start">
                  <Link to="/register" className="w-full sm:w-auto">
                    <Button variant="primary" size="lg" className="w-full sm:w-auto">
                      Get Started Free
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Button>
                  </Link>
                  <Link to="/login" className="w-full sm:w-auto">
                    <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                      Login
                    </Button>
                  </Link>
                </div>

                <p className="mt-5 text-xs text-[#64748B]">
                  PDF, DOCX, and TXT support · Inline source citations · Private per-account workspaces
                </p>
              </div>

              <div className="lg:col-span-7">
                <HeroPreview />
              </div>
            </div>
          </div>
        </section>

        {/* Features section */}
        <section id="features" className="scroll-mt-20 py-16 sm:py-20">
          <div className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-xs font-semibold uppercase tracking-widest text-[#4F46E5]">
                Features
              </p>
              <h2 className="mt-2.5 text-3xl font-semibold tracking-tight text-[#0F172A] sm:text-4xl">
                Built for focused document intelligence
              </h2>
              <p className="mt-3 text-base leading-relaxed text-[#64748B]">
                Everything you need to move from static files to accurate, traceable conversations.
              </p>
            </div>

            <div className="mt-12 grid grid-cols-1 gap-5 sm:mt-14 sm:grid-cols-2 lg:grid-cols-3 lg:gap-6">
              {FEATURES.map((feature) => {
                const Icon = feature.icon
                return (
                  <div
                    key={feature.title}
                    className="group rounded-[14px] border border-[#E2E8F0] bg-white p-6 transition-all duration-200 hover:border-[#CBD5E1] hover:shadow-[0_10px_28px_-14px_rgba(15,23,42,0.1)]"
                  >
                    <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5] transition-colors group-hover:bg-[#6366F1] group-hover:text-white">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <h3 className="text-base font-semibold text-[#0F172A]">
                      {feature.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                      {feature.description}
                    </p>
                  </div>
                )
              })}
            </div>
          </div>
        </section>

        {/* How It Works section */}
        <section
          id="how-it-works"
          className="scroll-mt-20 bg-[#F8FAFC] py-16 sm:py-20"
        >
          <div className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-xs font-semibold uppercase tracking-widest text-[#4F46E5]">
                How It Works
              </p>
              <h2 className="mt-2.5 text-3xl font-semibold tracking-tight text-[#0F172A] sm:text-4xl">
                Three steps from file to answer
              </h2>
              <p className="mt-3 text-base leading-relaxed text-[#64748B]">
                No complex setup required. Upload a document and start asking questions right away.
              </p>
            </div>

            <div className="mt-12 grid grid-cols-1 gap-6 sm:mt-14 md:grid-cols-3 md:gap-8">
              {STEPS.map((step) => {
                const Icon = step.icon
                return (
                  <div
                    key={step.number}
                    className="relative rounded-[14px] border border-[#E2E8F0] bg-white p-6 shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
                  >
                    <div className="flex items-center justify-between">
                      <span className="flex h-10 w-10 items-center justify-center rounded-[10px] bg-[#EEF2FF] text-[#4F46E5]">
                        <Icon className="h-5 w-5" aria-hidden="true" />
                      </span>
                      <span className="text-xs font-semibold tracking-wider text-[#94A3B8]">
                        {step.number}
                      </span>
                    </div>
                    <h3 className="mt-5 text-base font-semibold text-[#0F172A]">
                      {step.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                      {step.description}
                    </p>
                  </div>
                )
              })}
            </div>
          </div>
        </section>

        {/* Final Call-to-Action */}
        <section className="py-16 sm:py-20">
          <div className="mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-12">
            <div className="relative overflow-hidden rounded-[20px] bg-[#0F172A] px-6 py-14 text-center sm:px-12 sm:py-16">
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(99,102,241,0.28),transparent_55%)]"
              />
              <div className="relative mx-auto max-w-2xl">
                <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-4xl">
                  Ready to make your documents more intelligent?
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
                  Start exploring your documents with AI-powered conversations.
                </p>
                <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
                  <Link to="/register" className="w-full sm:w-auto">
                    <Button
                      variant="secondary"
                      size="lg"
                      className="w-full border-transparent bg-white text-[#0F172A] hover:bg-slate-100 sm:w-auto"
                    >
                      Create Your Free Account
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Button>
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex h-11 items-center justify-center px-4 text-sm font-medium text-slate-200 transition-colors hover:text-white"
                  >
                    Already have an account? Login
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-[#E2E8F0] bg-[#F8FAFC] py-6">
        <div className="mx-auto flex w-full max-w-[1440px] flex-col items-center justify-between gap-4 px-5 text-xs text-[#64748B] sm:flex-row sm:px-8 lg:px-12">
          <a href="#home" className="inline-flex items-center gap-2 text-[#0F172A]">
            <BrandLogo size="sm" />
            <span className="text-sm font-semibold tracking-tight">DocMind AI</span>
          </a>

          <nav aria-label="Footer navigation" className="flex flex-wrap items-center justify-center gap-x-5 gap-y-2">
            <a href="#home" className="transition-colors hover:text-[#0F172A]">
              Home
            </a>
            <a href="#features" className="transition-colors hover:text-[#0F172A]">
              Features
            </a>
            <a href="#how-it-works" className="transition-colors hover:text-[#0F172A]">
              How It Works
            </a>
            <Link to="/login" className="transition-colors hover:text-[#0F172A]">
              Login
            </Link>
            <Link to="/register" className="transition-colors hover:text-[#0F172A]">
              Register
            </Link>
          </nav>

          <p>© {CURRENT_YEAR} DocMind AI</p>
        </div>
      </footer>
    </div>
  )
}
