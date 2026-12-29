import { useState, type ReactNode } from 'react'
import { useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import {
  MapPin, Clock, Ticket, Camera, Landmark as LandmarkIcon, Heart, Star, Calendar, Info, ShieldAlert,
} from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { landmarkService } from '@/services/landmarkService'
import { favoriteService } from '@/services/favoriteService'
import { reviewService } from '@/services/reviewService'
import { useAuth } from '@/contexts/AuthContext'
import { extractErrorMessage } from '@/services/apiClient'

export default function LandmarkDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { isAuthenticated } = useAuth()
  const queryClient = useQueryClient()
  const [reviewText, setReviewText] = useState('')
  const [reviewRating, setReviewRating] = useState(5)
  const [reviewError, setReviewError] = useState<string | null>(null)

  const { data, isLoading } = useQuery({
    queryKey: ['landmark', id],
    queryFn: () => landmarkService.getById(id!),
    enabled: !!id,
  })
  const landmark = data?.data.data

  const { data: reviewsData } = useQuery({
    queryKey: ['reviews', 'landmark', id],
    queryFn: () => reviewService.listForTarget('landmark', id!),
    enabled: !!id,
  })

  const favoriteMutation = useMutation({
    mutationFn: () => favoriteService.toggle('landmark', id!),
  })

  const reviewMutation = useMutation({
    mutationFn: () => reviewService.create({ target_type: 'landmark', target_id: id!, rating: reviewRating, comment: reviewText }),
    onSuccess: () => {
      setReviewText('')
      queryClient.invalidateQueries({ queryKey: ['reviews', 'landmark', id] })
    },
    onError: (err) => setReviewError(extractErrorMessage(err)),
  })

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!landmark) {
    return <p className="py-20 text-center text-muted-foreground">Landmark not found.</p>
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <div className="mb-2 flex flex-wrap gap-2">
            {landmark.unesco_status && <Badge variant="secondary">UNESCO World Heritage Site</Badge>}
            {landmark.architectural_style && <Badge variant="outline">{landmark.architectural_style}</Badge>}
          </div>
          <h1 className="text-3xl font-bold">{landmark.name}</h1>
          <p className="mt-1 flex items-center gap-1 text-muted-foreground">
            <MapPin className="size-4" /> {landmark.city}, {landmark.state}
          </p>
        </div>
        {isAuthenticated && (
          <Button variant="outline" onClick={() => favoriteMutation.mutate()} disabled={favoriteMutation.isPending}>
            <Heart className={favoriteMutation.data?.data.data.is_favorited ? 'fill-destructive text-destructive' : ''} />
          </Button>
        )}
      </div>

      <p className="mb-8 text-lg leading-relaxed">{landmark.description}</p>

      <div className="mb-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <InfoStat icon={<Calendar className="size-4" />} label="Built" value={landmark.construction_year ?? 'Unknown'} />
        <InfoStat icon={<Clock className="size-4" />} label="Hours" value={landmark.opening_time && landmark.closing_time ? `${landmark.opening_time} - ${landmark.closing_time}` : 'Varies'} />
        <InfoStat
          icon={<Ticket className="size-4" />}
          label="Entry Fee"
          value={landmark.entry_fee_inr?.indian != null ? `₹${landmark.entry_fee_inr.indian} (Indian)` : 'Free'}
        />
        <InfoStat icon={<LandmarkIcon className="size-4" />} label="Best Season" value={landmark.best_season ?? 'Year-round'} />
      </div>

      <Tabs defaultValue="history" className="mb-8">
        <TabsList className="flex-wrap">
          <TabsTrigger value="history">History</TabsTrigger>
          <TabsTrigger value="visit">Visitor Info</TabsTrigger>
          <TabsTrigger value="tips">Tips & Facts</TabsTrigger>
          <TabsTrigger value="faqs">FAQs</TabsTrigger>
          <TabsTrigger value="map">Map</TabsTrigger>
        </TabsList>

        <TabsContent value="history" className="mt-4 space-y-3 text-sm leading-relaxed">
          <p>{landmark.history}</p>
          <div className="grid grid-cols-2 gap-3 pt-2 sm:grid-cols-3">
            {landmark.architect && <DetailRow label="Architect" value={landmark.architect} />}
            {landmark.dynasty && <DetailRow label="Dynasty" value={landmark.dynasty} />}
            {landmark.builder && <DetailRow label="Built by" value={landmark.builder} />}
          </div>
        </TabsContent>

        <TabsContent value="visit" className="mt-4 space-y-4 text-sm">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {landmark.nearest_railway_station && <DetailRow label="Nearest Railway Station" value={landmark.nearest_railway_station} />}
            {landmark.nearest_airport && <DetailRow label="Nearest Airport" value={landmark.nearest_airport} />}
            {landmark.nearest_bus_stop && <DetailRow label="Nearest Bus Stop" value={landmark.nearest_bus_stop} />}
            {landmark.average_visit_duration_hours && (
              <DetailRow label="Suggested Visit Duration" value={`${landmark.average_visit_duration_hours} hours`} />
            )}
            {landmark.photography_rules && <DetailRow label="Photography Rules" value={landmark.photography_rules} />}
          </div>
          {landmark.suggested_itinerary.length > 0 && (
            <div>
              <h4 className="mb-2 font-semibold">Suggested Itinerary</h4>
              <ul className="list-inside list-disc space-y-1 text-muted-foreground">
                {landmark.suggested_itinerary.map((item, i) => <li key={i}>{item}</li>)}
              </ul>
            </div>
          )}
        </TabsContent>

        <TabsContent value="tips" className="mt-4 space-y-5 text-sm">
          <TipList icon={<Info className="size-4" />} title="Interesting Facts" items={landmark.interesting_facts} />
          <TipList icon={<Camera className="size-4" />} title="Photography Tips" items={landmark.photography_tips} />
          <TipList icon={<LandmarkIcon className="size-4" />} title="Travel Tips" items={landmark.travel_tips} />
          <TipList icon={<ShieldAlert className="size-4" />} title="Safety Tips" items={landmark.safety_tips} />
        </TabsContent>

        <TabsContent value="faqs" className="mt-4 space-y-4">
          {landmark.faqs.length === 0 && <p className="text-muted-foreground">No FAQs yet.</p>}
          {landmark.faqs.map((faq, i) => (
            <div key={i}>
              <p className="font-medium">{faq.question}</p>
              <p className="text-sm text-muted-foreground">{faq.answer}</p>
            </div>
          ))}
        </TabsContent>

        <TabsContent value="map" className="mt-4">
          <div className="h-80 overflow-hidden rounded-lg border border-border">
            <MapContainer center={[landmark.location.latitude, landmark.location.longitude]} zoom={14} className="size-full">
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
              <Marker position={[landmark.location.latitude, landmark.location.longitude]}>
                <Popup>{landmark.name}</Popup>
              </Marker>
            </MapContainer>
          </div>
        </TabsContent>
      </Tabs>

      <Card>
        <CardHeader>
          <CardTitle>Reviews {reviewsData?.data.data.total_reviews ? `(${reviewsData.data.data.total_reviews})` : ''}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {isAuthenticated && (
            <div className="space-y-2 rounded-md border border-border p-4">
              <div className="flex items-center gap-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button key={star} type="button" onClick={() => setReviewRating(star)}>
                    <Star className={`size-5 ${star <= reviewRating ? 'fill-accent text-accent' : 'text-muted-foreground'}`} />
                  </button>
                ))}
              </div>
              <Textarea
                placeholder="Share your experience…"
                value={reviewText}
                onChange={(e) => setReviewText(e.target.value)}
              />
              {reviewError && <p className="text-xs text-destructive">{reviewError}</p>}
              <Button size="sm" disabled={!reviewText.trim() || reviewMutation.isPending} onClick={() => reviewMutation.mutate()}>
                Post review
              </Button>
            </div>
          )}

          {reviewsData?.data.data.reviews.map((review) => (
            <div key={review.id} className="border-b border-border pb-3 last:border-0">
              <div className="flex items-center gap-1">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Star key={i} className={`size-3.5 ${i < review.rating ? 'fill-accent text-accent' : 'text-muted-foreground'}`} />
                ))}
              </div>
              <p className="mt-1 text-sm">{review.comment}</p>
            </div>
          ))}
          {reviewsData?.data.data.reviews.length === 0 && (
            <p className="text-sm text-muted-foreground">No reviews yet — be the first to share your experience.</p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function InfoStat({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border p-4 text-center">
      <div className="mb-1 flex justify-center text-primary">{icon}</div>
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="mt-0.5 text-sm font-medium">{value}</div>
    </div>
  )
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="font-medium">{value}</div>
    </div>
  )
}

function TipList({ icon, title, items }: { icon: ReactNode; title: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <div>
      <h4 className="mb-2 flex items-center gap-1.5 font-semibold">
        {icon} {title}
      </h4>
      <ul className="list-inside list-disc space-y-1 text-muted-foreground">
        {items.map((item, i) => <li key={i}>{item}</li>)}
      </ul>
    </div>
  )
}
