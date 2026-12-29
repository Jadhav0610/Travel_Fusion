import { useState, type ReactNode } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Download, MapPin, Users, Wallet, Sun, Moon, Sunrise, Utensils, Bed, Backpack, ShieldAlert, Lightbulb } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { tripService } from '@/services/tripService'
import { downloadBlob } from '@/utils/downloadBlob'

export default function TripDetailPage() {
  const { id } = useParams<{ id: string }>()
  const [exporting, setExporting] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['trip', id],
    queryFn: () => tripService.getById(id!),
    enabled: !!id,
  })
  const trip = data?.data.data

  const handleExport = async () => {
    if (!id) return
    setExporting(true)
    try {
      const res = await tripService.exportPdf(id)
      downloadBlob(res.data, `trip-${id}.pdf`)
    } finally {
      setExporting(false)
    }
  }

  if (isLoading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!trip) return <p className="py-20 text-center text-muted-foreground">Trip not found.</p>

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">{trip.title}</h1>
          <div className="mt-2 flex flex-wrap gap-4 text-sm text-muted-foreground">
            <span className="flex items-center gap-1"><MapPin className="size-3.5" /> {trip.destination}</span>
            <span className="flex items-center gap-1"><Users className="size-3.5" /> {trip.group_size} traveler(s)</span>
            <span className="flex items-center gap-1"><Wallet className="size-3.5" /> ₹{trip.budget_inr.toLocaleString('en-IN')}</span>
          </div>
        </div>
        <Button variant="outline" onClick={handleExport} disabled={exporting}>
          <Download className="mr-1 size-4" /> {exporting ? 'Exporting…' : 'Export PDF'}
        </Button>
      </div>

      <div className="space-y-6">
        {trip.day_plans.map((day) => (
          <Card key={day.day_number}>
            <CardHeader>
              <CardTitle className="text-lg">{day.title}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <ActivityRow icon={<Sunrise className="size-4" />} label="Morning" items={day.morning_activities} />
              <ActivityRow icon={<Sun className="size-4" />} label="Afternoon" items={day.afternoon_activities} />
              <ActivityRow icon={<Moon className="size-4" />} label="Evening" items={day.evening_activities} />
              <div className="flex items-start gap-2">
                <Utensils className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                <p>
                  <span className="font-medium">Meals: </span>
                  {day.meals.breakfast}, {day.meals.lunch}, {day.meals.dinner}
                </p>
              </div>
              {day.night_stay && (
                <div className="flex items-start gap-2">
                  <Bed className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                  <p>{day.night_stay}</p>
                </div>
              )}
              <Badge variant="outline">Est. ₹{day.estimated_cost_inr.toLocaleString('en-IN')}</Badge>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="mt-8 grid gap-6 sm:grid-cols-2">
        <InfoCard icon={<Backpack className="size-4" />} title="Packing Checklist" items={trip.packing_checklist} />
        <InfoCard icon={<Lightbulb className="size-4" />} title="Travel Tips" items={trip.travel_tips} />
        <InfoCard icon={<ShieldAlert className="size-4" />} title="Safety Tips" items={trip.safety_tips} />
        <InfoCard icon={<Lightbulb className="size-4" />} title="Alternative Plans" items={trip.alternative_plans} />
      </div>
    </div>
  )
}

function ActivityRow({ icon, label, items }: { icon: ReactNode; label: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <div className="flex items-start gap-2">
      <span className="mt-0.5 shrink-0 text-muted-foreground">{icon}</span>
      <p>
        <span className="font-medium">{label}: </span>
        {items.join('; ')}
      </p>
    </div>
  )
}

function InfoCard({ icon, title, items }: { icon: ReactNode; title: string; items: string[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          {icon} {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <ul className="list-inside list-disc space-y-1 text-sm text-muted-foreground">
          {items.map((item, i) => <li key={i}>{item}</li>)}
        </ul>
      </CardContent>
    </Card>
  )
}
