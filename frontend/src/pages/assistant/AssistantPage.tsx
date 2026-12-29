import { useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import ReactMarkdown from 'react-markdown'
import { AlertTriangle, MessageCircle, Send, Sparkles } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Spinner } from '@/components/ui/spinner'
import { assistantService } from '@/services/assistantService'
import { extractErrorMessage } from '@/services/apiClient'
import type { ChatSource } from '@/types'
import { cn } from '@/utils/cn'

interface DisplayMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: ChatSource[]
  provider?: string
}

const SUGGESTED_PROMPTS = [
  'What is special about Mysore Palace?',
  'What should I pack for a monsoon trip to Kerala?',
  'Is it safe to travel solo in Rajasthan?',
  'How much should I budget for 3 days in Delhi?',
]

export default function AssistantPage() {
  const [messages, setMessages] = useState<DisplayMessage[]>([
    {
      role: 'assistant',
      content:
        "Hi! I'm the Travel Fusion assistant, grounded in our landmark, destination, and budget data via RAG. Ask me about trip planning, landmarks, safety, culture, or budgeting for travel in India.",
    },
  ])
  const [input, setInput] = useState('')
  const [sessionId, setSessionId] = useState<string | undefined>(undefined)

  const chatMutation = useMutation({
    mutationFn: (message: string) => assistantService.chat(message, sessionId),
    onSuccess: (res) => {
      const { reply, session_id, sources, provider } = res.data.data
      setSessionId(session_id)
      setMessages((prev) => [...prev, { role: 'assistant', content: reply, sources, provider }])
    },
    onError: (err) => {
      setMessages((prev) => [...prev, { role: 'assistant', content: `⚠️ ${extractErrorMessage(err)}` }])
    },
  })

  const handleSend = (e: FormEvent) => {
    e.preventDefault()
    const trimmed = input.trim()
    if (!trimmed || chatMutation.isPending) return
    setMessages((prev) => [...prev, { role: 'user', content: trimmed }])
    setInput('')
    chatMutation.mutate(trimmed)
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-4rem)] max-w-3xl flex-col px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-4 flex items-center gap-2">
        <MessageCircle className="size-6 text-primary" />
        <h1 className="text-2xl font-bold">AI Travel Assistant</h1>
        <Badge variant="accent">RAG + AI</Badge>
      </div>

      <Card className="flex flex-1 flex-col overflow-hidden">
        <CardContent className="flex-1 space-y-4 overflow-y-auto p-6">
          {messages.map((msg, i) => (
            <div key={i} className={cn('flex', msg.role === 'user' ? 'justify-end' : 'justify-start')}>
              <div
                className={cn(
                  'max-w-[85%] rounded-2xl px-4 py-2 text-sm',
                  msg.role === 'user' ? 'bg-primary text-primary-foreground' : 'bg-secondary text-secondary-foreground'
                )}
              >
                {msg.role === 'assistant' ? (
                  <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-1 prose-ul:my-1">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                ) : (
                  msg.content
                )}
                {((msg.sources && msg.sources.length > 0) || msg.provider) && (
                  <div className="mt-2 flex flex-wrap items-center gap-1 border-t border-border/50 pt-2">
                    {msg.sources?.slice(0, 4).map((s, si) => (
                      <span key={si} className="rounded-full bg-background/60 px-2 py-0.5 text-[10px] text-muted-foreground">
                        {s.ref}
                      </span>
                    ))}
                    {msg.provider && (
                      <span className="ml-auto text-[10px] italic text-muted-foreground/70">via {msg.provider}</span>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
          {chatMutation.isPending && (
            <div className="flex justify-start">
              <div className="flex items-center gap-2 rounded-2xl bg-secondary px-4 py-2 text-sm text-secondary-foreground">
                <Spinner className="size-3" /> Thinking…
              </div>
            </div>
          )}
        </CardContent>

        <div className="border-t border-border p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            {SUGGESTED_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => setInput(prompt)}
                className="flex items-center gap-1 rounded-full border border-border px-3 py-1 text-xs text-muted-foreground hover:bg-secondary"
              >
                <Sparkles className="size-3" /> {prompt}
              </button>
            ))}
          </div>
          <form onSubmit={handleSend} className="flex gap-2">
            <Input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about your trip…" />
            <Button type="submit" disabled={!input.trim() || chatMutation.isPending}>
              {chatMutation.isPending ? <Spinner className="size-4" /> : <Send className="size-4" />}
            </Button>
          </form>
          {chatMutation.isError && (
            <p className="mt-2 flex items-center gap-1 text-xs text-destructive">
              <AlertTriangle className="size-3" /> Message failed to send — see the error above.
            </p>
          )}
        </div>
      </Card>
    </div>
  )
}
