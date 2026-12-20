import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import AuthCardLayout from '../components/layout/AuthCardLayout'
import Input from '../components/common/Input'
import Button from '../components/common/Button'
import registerIllustration from '../assets/register-illustration.jpg'
import { useAuth } from '../hooks/useAuth'
import { getApiErrorMessage } from '../utils/error'

const USERNAME_PATTERN = /^[A-Za-z0-9_.-]{3,50}$/
const EMAIL_PATTERN = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/

export default function Register() {
  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
  })
  const [errors, setErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)

  const { register } = useAuth()
  const navigate = useNavigate()

  const handleChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }))
  }

  const validate = () => {
    const nextErrors = {}
    const trimmedUser = form.username.trim()
    const trimmedEmail = form.email.trim().toLowerCase()
    const passwordBytes = new TextEncoder().encode(form.password).length

    if (!USERNAME_PATTERN.test(trimmedUser)) {
      nextErrors.username =
        'Use 3–50 characters (letters, numbers, dots, dashes, or underscores).'
    }
    if (!trimmedEmail || trimmedEmail.length > 100 || !EMAIL_PATTERN.test(trimmedEmail)) {
      nextErrors.email = 'Enter a valid email address.'
    }
    if (form.password.length < 12) {
      nextErrors.password = 'Use a password with at least 12 characters.'
    } else if (passwordBytes > 72) {
      nextErrors.password = 'Password must be 72 UTF-8 bytes or fewer.'
    }
    if (form.password !== form.confirmPassword) {
      nextErrors.confirmPassword = 'Passwords do not match.'
    }

    setErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (!validate()) return

    setSubmitting(true)
    try {
      await register({
        username: form.username.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
      })
      toast.success('Account created! Welcome to DocMind AI.')
      navigate('/dashboard', { replace: true })
    } catch (error) {
      toast.error(
        getApiErrorMessage(error, 'Registration could not be completed. Please try again.')
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthCardLayout
      title="Create your account"
      subtitle="Start using DocMind AI"
      illustration={registerIllustration}
      illustrationAlt="Account registration illustration"
      illustrationTitle="Create your private knowledge space"
      illustrationDescription="Upload PDF, DOCX, and TXT files and start grounded conversations in seconds."
      illustrationPosition="left"
      illustrationWidth={1470}
      illustrationHeight={980}
      illustrationMaxWidthClass="max-w-[540px]"
      illustrationPanelBgClass="bg-white"
      formPanelBgClass="bg-[#F8FAFC]/70"
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-[#6366F1] hover:text-[#4F46E5]">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Input
          label="Username"
          name="username"
          autoComplete="username"
          placeholder="3–50 characters"
          value={form.username}
          onChange={handleChange('username')}
          error={errors.username}
        />

        <Input
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          placeholder="you@company.com"
          value={form.email}
          onChange={handleChange('email')}
          error={errors.email}
        />

        <Input
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          placeholder="At least 12 characters"
          value={form.password}
          onChange={handleChange('password')}
          error={errors.password}
        />

        <Input
          label="Confirm Password"
          name="confirmPassword"
          type="password"
          autoComplete="new-password"
          placeholder="Re-enter your password"
          value={form.confirmPassword}
          onChange={handleChange('confirmPassword')}
          error={errors.confirmPassword}
        />

        <Button type="submit" isLoading={submitting} className="w-full">
          Create Account
        </Button>
      </form>
    </AuthCardLayout>
  )
}
