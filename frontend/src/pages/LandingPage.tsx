import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useQuery } from '@tanstack/react-query'
import { Search, Camera, MessageCircle, MapPin, Star, Landmark as LandmarkIcon, Compass, Wallet } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { landmarkService } from '@/services/landmarkService'
import { tourismService } from '@/services/tourismService'

export default function LandingPage() {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()

  const handleSearch = (e: FormEvent) => {
    e.preventDefault()
    if (query.trim()) navigate(`/landmarks?search=${encodeURIComponent(query.trim())}`)
  }

  const { data: landmarksPage, isLoading: landmarksLoading } = useQuery({
    queryKey: ['landing-landmarks'],
    queryFn: () => landmarkService.list({ page: 1, page_size: 6 }),
  })

  const { data: touristPlacesPage, isLoading: placesLoading } = useQuery({
    queryKey: ['landing-places'],
    queryFn: () => tourismService.list({ page: 1, page_size: 6 }),
  })

  const stats = [
    { label: 'Landmarks recognized by our AI', value: landmarksPage?.data.total ?? '—' },
    { label: 'Tourist attractions catalogued', value: touristPlacesPage?.data.total ?? '—' },
    { label: 'Indian states covered', value: 7 },
  ]

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-primary/10 via-background to-background">
        <div className="mx-auto max-w-5xl px-4 py-24 text-center sm:px-6 lg:px-8">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}>
            <Badge variant="accent" className="mb-4">AI-Powered Travel Planning</Badge>
            <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
              Explore India, <span className="text-primary">intelligently</span>
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-lg text-muted-foreground">
              Identify landmarks from a photo, get AI-generated itineraries, and plan your trip budget —
              all in one platform built for Indian travel.
            </p>
          </motion.div>

          <motion.form
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            onSubmit={handleSearch}
            className="mx-auto mt-8 flex max-w-xl gap-2"
          >
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search destinations, landmarks, or attractions…"
                className="h-12 pl-10"
              />
            </div>
            <Button type="submit" size="lg" className="h-12">
              Search
            </Button>
          </motion.form>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="mt-8 flex flex-wrap justify-center gap-3"
          >
            <Button variant="outline" asChild>
              <Link to="/landmarks/recognize"><Camera className="mr-1 size-4" /> Identify a landmark</Link>
            </Button>
            <Button variant="outline" asChild>
              <Link to="/trips"><Compass className="mr-1 size-4" /> Plan a trip</Link>
            </Button>
            <Button variant="outline" asChild>
              <Link to="/assistant"><MessageCircle className="mr-1 size-4" /> Ask the AI assistant</Link>
            </Button>
          </motion.div>
        </div>
      </section>

      {/* Stats */}
      <section className="border-y border-border bg-secondary/30">
        <div className="mx-auto grid max-w-5xl grid-cols-1 gap-6 px-4 py-10 sm:grid-cols-3 sm:px-6 lg:px-8">
          {stats.map((stat) => (
            <div key={stat.label} className="text-center">
              <div className="text-3xl font-bold text-primary">{stat.value}</div>
              <div className="mt-1 text-sm text-muted-foreground">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Featured landmarks */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold">Featured Landmarks</h2>
            <p className="text-muted-foreground">Popular monuments our AI can recognize from a single photo</p>
          </div>
          <Button variant="ghost" asChild>
            <Link to="/landmarks">View all</Link>
          </Button>
        </div>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {landmarksLoading
            ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-48" />)
            : landmarksPage?.data.data.map((landmark) => (
                <Link key={landmark.id} to={`/landmarks/${landmark.id}`}>
                  <Card className="h-full transition-shadow hover:shadow-md">
                    <CardContent className="p-6">
                      <div className="mb-3 flex size-12 items-center justify-center rounded-lg bg-primary/10">
                        <LandmarkIcon className="size-6 text-primary" />
                      </div>
                      <h3 className="font-semibold">{landmark.name}</h3>
                      <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
                        <MapPin className="size-3.5" /> {landmark.city}, {landmark.state}
                      </p>
                      {landmark.unesco_status && (
                        <Badge variant="secondary" className="mt-3">
                          UNESCO Site
                        </Badge>
                      )}
                    </CardContent>
                  </Card>
                </Link>
              ))}
        </div>
      </section>

      {/* Trending attractions */}
      <section className="bg-secondary/30 py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mb-8 flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold">Trending Attractions</h2>
              <p className="text-muted-foreground">Recommended tourist places across India</p>
            </div>
            <Button variant="ghost" asChild>
              <Link to="/tourism">View all</Link>
            </Button>
          </div>

          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {placesLoading
              ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-40" />)
              : touristPlacesPage?.data.data.map((place) => (
                  <Card key={place.id}>
                    <CardContent className="p-6">
                      <Badge variant="outline" className="mb-2 capitalize">{place.category}</Badge>
                      <h3 className="font-semibold">{place.name}</h3>
                      <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
                        <MapPin className="size-3.5" /> {place.city}, {place.state}
                      </p>
                    </CardContent>
                  </Card>
                ))}
          </div>
        </div>
      </section>

      {/* AI feature banners */}
      <section className="mx-auto grid max-w-7xl gap-6 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:px-8">
        <Card className="overflow-hidden bg-gradient-to-br from-primary/10 to-transparent">
          <CardContent className="p-8">
            <Camera className="mb-4 size-10 text-primary" />
            <h3 className="text-xl font-bold">AI Landmark Recognition</h3>
            <p className="mt-2 text-muted-foreground">
              Upload a photo of any monument and instantly get its history, visiting hours, nearby attractions, and
              travel tips.
            </p>
            <Button className="mt-4" asChild>
              <Link to="/landmarks/recognize">Try it now</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="overflow-hidden bg-gradient-to-br from-accent/10 to-transparent">
          <CardContent className="p-8">
            <MessageCircle className="mb-4 size-10 text-accent" />
            <h3 className="text-xl font-bold">AI Travel Assistant</h3>
            <p className="mt-2 text-muted-foreground">
              Ask about visas, safety, packing, or local food — your AI travel companion remembers context throughout
              the conversation.
            </p>
            <Button className="mt-4" variant="secondary" asChild>
              <Link to="/assistant">Start chatting</Link>
            </Button>
          </CardContent>
        </Card>
      </section>

      {/* CTA */}
      <section className="border-t border-border bg-primary/5 py-16 text-center">
        <Wallet className="mx-auto mb-4 size-10 text-primary" />
        <h2 className="text-2xl font-bold">Plan your next trip in minutes</h2>
        <p className="mx-auto mt-2 max-w-xl text-muted-foreground">
          Tell us your destination and budget — we'll generate a day-by-day itinerary with hotels, attractions, and
          cost estimates.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Button size="lg" asChild>
            <Link to="/register">Get started free</Link>
          </Button>
          <Button size="lg" variant="outline" asChild>
            <Link to="/trips"><Star className="mr-1 size-4" /> See how it works</Link>
          </Button>
        </div>
      </section>
    </div>
  )
}
