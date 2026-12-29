import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { MailCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import { authService } from '@/services/authService'
import { extractErrorMessage } from '@/services/apiClient'
import { useAuth } from '@/contexts/AuthContext'

export default function VerifyOtpPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { setTokens } = useAuth()
  const emailFromState = (location.state as { email?: string })?.email ?? ''

  const [email, setEmail] = useState(emailFromState)
  const [otp, setOtp] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isResending, setIsResending] = useState(false)

  const handleVerify = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setIsSubmitting(true)
    try {
      const { data } = await authService.verifyOtp(email, otp)
      setTokens(data.data.access_token, data.data.refresh_token)
      navigate('/dashboard', { replace: true })
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleResend = async () => {
    setError(null)
    setInfo(null)
    setIsResending(true)
    try {
      await authService.resendOtp(email)
      setInfo('A new OTP has been sent to your email.')
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setIsResending(false)
    }
  }

  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }} className="w-full max-w-md">
        <Card>
          <CardHeader className="items-center text-center">
            <MailCheck className="mb-2 size-8 text-primary" />
            <CardTitle className="text-2xl">Verify your email</CardTitle>
            <CardDescription>Enter the 6-digit code we sent to your email</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleVerify} className="space-y-4">
              <div className="space-y-1.5 text-left">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div className="space-y-1.5 text-left">
                <Label htmlFor="otp">Verification code</Label>
                <Input
                  id="otp"
                  inputMode="numeric"
                  maxLength={6}
                  placeholder="123456"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                  required
                />
              </div>

              {error && <p className="text-sm text-destructive">{error}</p>}
              {info && <p className="text-sm text-primary">{info}</p>}

              <Button type="submit" className="w-full" disabled={isSubmitting || otp.length !== 6}>
                {isSubmitting && <Spinner />}
                Verify
              </Button>
            </form>

            <Button variant="link" className="mt-2 w-full" onClick={handleResend} disabled={isResending || !email}>
              {isResending && <Spinner />}
              Resend code
            </Button>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}
