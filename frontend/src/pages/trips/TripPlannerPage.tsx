import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { Sparkles, Wand2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Spinner } from '@/components/ui/spinner'
import { tripService, type TripPlanPayload } from '@/services/tripService'
import { extractErrorMessage } from '@/services/apiClient'

const TRAVEL_TYPES = ['solo', 'couple', 'family', 'friends', 'business']
const PREFERENCE_OPTIONS = ['adventure', 'beach', 'history', 'nature', 'food', 'nightlife', 'religious', 'shopping']

export default function TripPlannerPage() {
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)

  const [form, setForm] = useState<TripPlanPayload>({
    destination: '',
    duration_days: 3,
    budget_inr: 15000,
    group_size: 2,
    travel_type: 'couple',
    preferences: [],
    food_preference: 'any',
  })
  const [prompt, setPrompt] = useState('')

  const structuredMutation = useMutation({
    mutationFn: () => tripService.planFromStructured(form),
    onSuccess: (res) => navigate(`/trips/${res.data.data.id}`),
    onError: (err) => setError(extractErrorMessage(err)),
  })

  const promptMutation = useMutation({
    mutationFn: () => tripService.planFromPrompt(prompt),
    onSuccess: (res) => navigate(`/trips/${res.data.data.id}`),
    onError: (err) => setError(extractErrorMessage(err)),
  })

  const togglePreference = (pref: string) => {
    setForm((f) => ({
      ...f,
      preferences: f.preferences?.includes(pref) ? f.preferences.filter((p) => p !== pref) : [...(f.preferences ?? []), pref],
    }))
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 text-center">
        <Sparkles className="mx-auto mb-3 size-10 text-primary" />
        <h1 className="text-3xl font-bold">Smart Trip Planner</h1>
        <p className="mt-2 text-muted-foreground">Tell us your plans and we'll build a day-by-day itinerary</p>
      </div>

      <Tabs defaultValue="structured">
        <TabsList className="mx-auto mb-6 grid w-full grid-cols-2">
          <TabsTrigger value="structured">Guided form</TabsTrigger>
          <TabsTrigger value="prompt">Describe it</TabsTrigger>
        </TabsList>

        <TabsContent value="structured">
          <Card>
            <CardContent className="space-y-4 pt-6">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label>Destination</Label>
                  <Input value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} placeholder="Goa" />
                </div>
                <div className="space-y-1.5">
                  <Label>Duration (days)</Label>
                  <Input type="number" min={1} max={30} value={form.duration_days} onChange={(e) => setForm({ ...form, duration_days: Number(e.target.value) })} />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label>Budget (INR)</Label>
                  <Input type="number" min={1} value={form.budget_inr} onChange={(e) => setForm({ ...form, budget_inr: Number(e.target.value) })} />
                </div>
                <div className="space-y-1.5">
                  <Label>Group size</Label>
                  <Input type="number" min={1} value={form.group_size} onChange={(e) => setForm({ ...form, group_size: Number(e.target.value) })} />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label>Travel type</Label>
                <div className="flex flex-wrap gap-2">
                  {TRAVEL_TYPES.map((type) => (
                    <button
                      key={type}
                      type="button"
                      onClick={() => setForm({ ...form, travel_type: type })}
                      className={`rounded-full border px-3 py-1 text-sm capitalize transition-colors ${
                        form.travel_type === type ? 'border-primary bg-primary text-primary-foreground' : 'border-border'
                      }`}
                    >
                      {type}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <Label>Preferences</Label>
                <div className="flex flex-wrap gap-2">
                  {PREFERENCE_OPTIONS.map((pref) => (
                    <button
                      key={pref}
                      type="button"
                      onClick={() => togglePreference(pref)}
                      className={`rounded-full border px-3 py-1 text-sm capitalize transition-colors ${
                        form.preferences?.includes(pref) ? 'border-accent bg-accent text-accent-foreground' : 'border-border'
                      }`}
                    >
                      {pref}
                    </button>
                  ))}
                </div>
              </div>

              {error && <p className="text-sm text-destructive">{error}</p>}

              <Button
                className="w-full"
                disabled={!form.destination || structuredMutation.isPending}
                onClick={() => {
                  setError(null)
                  structuredMutation.mutate()
                }}
              >
                {structuredMutation.isPending && <Spinner />}
                Generate itinerary
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="prompt">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Describe your trip</CardTitle>
              <CardDescription>e.g. "I want a romantic 3-day Goa trip under ₹15,000"</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea rows={4} value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Tell us about your dream trip…" />
              {error && <p className="text-sm text-destructive">{error}</p>}
              <Button
                className="w-full"
                disabled={prompt.trim().length < 5 || promptMutation.isPending}
                onClick={() => {
                  setError(null)
                  promptMutation.mutate()
                }}
              >
                {promptMutation.isPending ? <Spinner /> : <Wand2 className="mr-1 size-4" />}
                Generate from prompt
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
