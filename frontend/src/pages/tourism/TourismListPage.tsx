import { useMemo, useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { MapPin, Gem, Sparkles, Search, X, BookOpen, Map as MapIcon, Navigation2 } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { tourismService } from '@/services/tourismService'
import { useAuth } from '@/contexts/AuthContext'
import type { TouristPlace } from '@/types'

const CATEGORIES = ['historical', 'nature', 'religious', 'museum', 'sightseeing', 'adventure', 'shopping', 'nightlife']
const HIDDEN_GEM_CEILING = 55 // mirrors TourismService.HIDDEN_GEM_POPULARITY_CEILING
const PAGE_SIZE = 12

const selectClass =
  'h-9 rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50'

type Tab = 'browse' | 'gems' | 'recs'

export default function TourismListPage() {
  const { isAuthenticated } = useAuth()

  // Filters live in the URL so they survive reloads and the back button, and are shared by all tabs.
  const [params, setParams] = useSearchParams()
  const tab = ((params.get('tab') as Tab | null) ?? 'browse') as Tab
  const state = params.get('state') ?? ''
  const city = params.get('city') ?? ''
  const category = params.get('category') ?? ''
  const q = params.get('q') ?? ''
  const sort = (params.get('sort') as 'popular' | 'name' | null) ?? 'popular'
  const page = Math.max(1, Number(params.get('page') ?? 1))
  const [searchInput, setSearchInput] = useState(q)

  const update = (changes: Record<string, string | number | null>, resetPage = true) => {
    const next = new URLSearchParams(params)
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === '') next.delete(k)
      else next.set(k, String(v))
    }
    if (resetPage) next.delete('page')
    setParams(next)
  }

  const filters = {
    state: state || undefined,
    city: city || undefined,
    category: category || undefined,
    q: q || undefined,
    page,
    page_size: PAGE_SIZE,
  }

  const statesQuery = useQuery({ queryKey: ['tourism', 'states'], queryFn: () => tourismService.states(), staleTime: 5 * 60_000 })
  const states = statesQuery.data?.data.data ?? []

  const citiesQuery = useQuery({
    queryKey: ['tourism', 'cities', state],
    queryFn: () => tourismService.cities(state || undefined),
    staleTime: 5 * 60_000,
  })
  const cityOptions = useMemo(
    () => [...(citiesQuery.data?.data.data ?? [])].sort((a, b) => a.city.localeCompare(b.city)),
    [citiesQuery.data]
  )
  const selectedCity = cityOptions.find((c) => c.city === city && (!state || c.state === state))

  const countsQuery = useQuery({
    queryKey: ['tourism', 'category-counts', state, city, tab === 'gems'],
    queryFn: () => tourismService.categoryCounts({ state: state || undefined, city: city || undefined, hidden_gems: tab === 'gems' }),
    placeholderData: keepPreviousData,
  })
  const counts = countsQuery.data?.data.data ?? {}
  const visibleCategories = CATEGORIES.filter((c) => (counts[c] ?? 0) > 0 || c === category)

  const browseQuery = useQuery({
    queryKey: ['tourism', 'browse', filters, sort],
    queryFn: () => tourismService.list({ ...filters, sort }),
    enabled: tab === 'browse',
    placeholderData: keepPreviousData,
  })

  const gemsQuery = useQuery({
    queryKey: ['tourism', 'gems', filters],
    queryFn: () => tourismService.hiddenGems(filters),
    enabled: tab === 'gems',
    placeholderData: keepPreviousData,
  })

  const recsQuery = useQuery({
    queryKey: ['tourism-recs', state],
    queryFn: () => tourismService.recommendations(state || undefined),
    enabled: isAuthenticated && tab === 'recs',
  })

  const totalPlaces = states.reduce((n, s) => n + s.places, 0)
  const totalGems = states.reduce((n, s) => n + s.hidden_gems, 0)
  const where = city ? city : state ? state : 'India'
  const hasFilters = Boolean(state || city || category || q)

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Tourist Attractions</h1>
        <p className="text-muted-foreground">
          {totalPlaces > 0
            ? `${totalPlaces.toLocaleString('en-IN')} attractions and ${totalGems.toLocaleString('en-IN')} hidden gems across ${states.length} states & UTs — from icons to places few people know about.`
            : 'Discover places across India, from icons to hidden gems'}
        </p>
      </div>

      {/* Filters shared by every tab */}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <select className={selectClass} aria-label="State" value={state} onChange={(e) => update({ state: e.target.value, city: null })}>
          <option value="">All states</option>
          {states.map((s) => (
            <option key={s.state} value={s.state}>
              {s.state} ({s.places.toLocaleString('en-IN')})
            </option>
          ))}
        </select>
        <select
          className={selectClass}
          aria-label="City"
          disabled={citiesQuery.isLoading}
          value={selectedCity ? `${selectedCity.state}|${selectedCity.city}` : ''}
          onChange={(e) => {
            if (!e.target.value) return update({ city: null })
            const [st, ct] = e.target.value.split('|')
            update({ state: st, city: ct })
          }}
        >
          <option value="">{state ? `All cities in ${state}` : 'All cities'}</option>
          {cityOptions.map((c) => (
            <option key={`${c.state}|${c.city}`} value={`${c.state}|${c.city}`}>
              {c.city}
              {!state ? `, ${c.state}` : ''} — {c.places} place{c.places === 1 ? '' : 's'}
              {c.hidden_gems > 0 ? `, ${c.hidden_gems} gem${c.hidden_gems === 1 ? '' : 's'}` : ''}
            </option>
          ))}
        </select>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            update({ q: searchInput.trim() })
          }}
        >
          <Input placeholder="Search a place" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} className="w-48" />
          <Button type="submit" variant="outline" size="icon" aria-label="Search">
            <Search className="size-4" />
          </Button>
        </form>
        {hasFilters && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setSearchInput('')
              setParams(new URLSearchParams(tab === 'browse' ? {} : { tab }))
            }}
          >
            <X className="mr-1 size-3.5" /> Clear filters
          </Button>
        )}
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        <button
          onClick={() => update({ category: null })}
          className={`rounded-full border px-3 py-1 text-sm transition-colors ${
            !category ? 'border-primary bg-primary text-primary-foreground' : 'border-border'
          }`}
        >
          All
        </button>
        {visibleCategories.map((cat) => (
          <button
            key={cat}
            onClick={() => update({ category: category === cat ? null : cat })}
            className={`rounded-full border px-3 py-1 text-sm capitalize transition-colors ${
              category === cat ? 'border-primary bg-primary text-primary-foreground' : 'border-border'
            }`}
          >
            {cat} {counts[cat] !== undefined && <span className="tabular-nums opacity-70">{counts[cat].toLocaleString('en-IN')}</span>}
          </button>
        ))}
      </div>

      <Tabs value={tab} onValueChange={(v) => update({ tab: v === 'browse' ? null : v })}>
        <TabsList>
          <TabsTrigger value="browse">Browse</TabsTrigger>
          <TabsTrigger value="gems"><Gem className="mr-1 size-3.5" /> Hidden Gems</TabsTrigger>
          {isAuthenticated && <TabsTrigger value="recs"><Sparkles className="mr-1 size-3.5" /> For You</TabsTrigger>}
        </TabsList>

        <TabsContent value="browse" className="mt-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-sm">
            <ResultCount total={browseQuery.data?.data.total} noun="attraction" where={where} />
            <select
              className={selectClass}
              aria-label="Sort by"
              value={sort}
              onChange={(e) => update({ sort: e.target.value === 'popular' ? null : e.target.value })}
            >
              <option value="popular">Sort: Most popular</option>
              <option value="name">Sort: Name (A → Z)</option>
            </select>
          </div>
          <PlaceGrid places={browseQuery.data?.data.data} isLoading={browseQuery.isLoading} />
          <Pager page={page} totalPages={browseQuery.data?.data.total_pages ?? 0} onPage={(p) => update({ page: p }, false)} />
        </TabsContent>

        <TabsContent value="gems" className="mt-6">
          <div className="mb-4 space-y-1 text-sm">
            <ResultCount total={gemsQuery.data?.data.total} noun="hidden gem" where={where} />
            <p className="text-muted-foreground">
              Genuine sights — forts, waterfalls, ruins, viewpoints, temples — that few guidebooks or Wikipedias cover yet.
              Best-documented gems first.
            </p>
          </div>
          <PlaceGrid places={gemsQuery.data?.data.data} isLoading={gemsQuery.isLoading} />
          <Pager page={page} totalPages={gemsQuery.data?.data.total_pages ?? 0} onPage={(p) => update({ page: p }, false)} />
        </TabsContent>

        {isAuthenticated && (
          <TabsContent value="recs" className="mt-6">
            <p className="mb-4 text-sm text-muted-foreground">
              Based on your preferences and recent searches{state ? ` in ${state}` : ''}.
            </p>
            <PlaceGrid places={recsQuery.data?.data.data} isLoading={recsQuery.isLoading} />
          </TabsContent>
        )}
      </Tabs>

      <p className="mt-8 text-xs text-muted-foreground">
        Most attractions come from OpenStreetMap. “Popular” is measured by how widely a place is documented (how many
        Wikipedia languages cover it), not by visitor counts; hidden gems are places covered by three or fewer.
      </p>
    </div>
  )
}

function ResultCount({ total, noun, where }: { total?: number; noun: string; where: string }) {
  if (total === undefined) return <span className="text-muted-foreground">Loading…</span>
  return (
    <span>
      <strong>{total.toLocaleString('en-IN')}</strong> {noun}
      {total === 1 ? '' : 's'} in {where}
    </span>
  )
}

function Pager({ page, totalPages, onPage }: { page: number; totalPages: number; onPage: (p: number) => void }) {
  if (totalPages <= 1) return null
  return (
    <div className="mt-8 flex items-center justify-center gap-3 text-sm">
      <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </Button>
      <span className="tabular-nums text-muted-foreground">
        Page {page} of {totalPages.toLocaleString('en-IN')}
      </span>
      <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => onPage(page + 1)}>
        Next
      </Button>
    </div>
  )
}

function PlaceGrid({ places, isLoading }: { places?: TouristPlace[]; isLoading: boolean }) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-40" />)}
      </div>
    )
  }

  if (!places || places.length === 0) {
    return <p className="py-12 text-center text-muted-foreground">No attractions match these filters — try another city or category.</p>
  }

  return (
    <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
      {places.map((place) => {
        const isGem = place.popularity <= HIDDEN_GEM_CEILING
        const loc = place.location
        return (
          <Card key={place.id} className="flex flex-col">
            <CardContent className="flex flex-1 flex-col p-6">
              <div className="mb-2 flex flex-wrap gap-1.5">
                <Badge variant="outline" className="capitalize">{place.category}</Badge>
                {place.kind && place.kind !== place.category && place.kind !== 'attraction' && (
                  <Badge variant="secondary" className="capitalize">{place.kind}</Badge>
                )}
                {isGem && (
                  <Badge className="gap-1 bg-emerald-600 text-white hover:bg-emerald-600">
                    <Gem className="size-3" /> Hidden gem
                  </Badge>
                )}
              </div>
              <h3 className="font-semibold">{place.name}</h3>
              <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
                <MapPin className="size-3.5 shrink-0" /> {place.city}, {place.state}
              </p>
              {place.description && <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">{place.description}</p>}
              {place.best_time_to_visit && (
                <p className="mt-2 text-xs text-muted-foreground">Best time to visit: {place.best_time_to_visit}</p>
              )}

              {(place.wikipedia_url || place.osm_url || loc) && (
                <div className="mt-auto flex flex-wrap gap-x-3 gap-y-1 pt-4 text-xs">
                  {place.wikipedia_url && (
                    <a className="flex items-center gap-1 text-primary hover:underline" href={place.wikipedia_url} target="_blank" rel="noreferrer">
                      <BookOpen className="size-3.5" /> Wikipedia
                    </a>
                  )}
                  {loc && (
                    <a
                      className="flex items-center gap-1 text-primary hover:underline"
                      href={place.osm_url ?? `https://www.openstreetmap.org/?mlat=${loc.latitude}&mlon=${loc.longitude}#map=16/${loc.latitude}/${loc.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <MapIcon className="size-3.5" /> Map
                    </a>
                  )}
                  {loc && (
                    <a
                      className="flex items-center gap-1 text-primary hover:underline"
                      href={`https://www.openstreetmap.org/directions?to=${loc.latitude}%2C${loc.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <Navigation2 className="size-3.5" /> Directions
                    </a>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        )
      })}
    </div>
  )
}
