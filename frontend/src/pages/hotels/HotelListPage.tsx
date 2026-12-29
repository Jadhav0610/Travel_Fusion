import { useMemo, useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { Hotel as HotelIcon, MapPin, Star, IndianRupee, TrendingUp, Search, X, Trophy } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { hotelService, type HotelSort } from '@/services/hotelService'
import type { Hotel } from '@/types'

const PAGE_SIZE = 24

const SORT_OPTIONS: { value: HotelSort; label: string }[] = [
  { value: 'best_rated', label: 'Best rated' },
  { value: 'stars', label: 'Star class (high → low)' },
  { value: 'price_low', label: 'Price (low → high)' },
  { value: 'price_high', label: 'Price (high → low)' },
  { value: 'name', label: 'Name (A → Z)' },
]

const STAR_FILTERS = [
  { value: 0, label: 'Any' },
  { value: 3, label: '3★ & up' },
  { value: 4, label: '4★ & up' },
  { value: 5, label: '5★' },
]

const selectClass =
  'h-9 rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50'

function isRated(h: Hotel) {
  return h.rating > 0 || (h.stars ?? 0) > 0
}

function HotelCard({ hotel, rank }: { hotel: Hotel; rank: number | null }) {
  return (
    <Link to={`/hotels/${hotel.id}`} className="block">
      <Card className="h-full transition-colors hover:border-primary">
        <CardContent className="p-6">
          <div className="mb-3 flex items-start justify-between gap-2">
            <div className="flex size-12 items-center justify-center rounded-lg bg-primary/10">
              <HotelIcon className="size-6 text-primary" />
            </div>
            {rank !== null && rank <= 3 ? (
              <Badge className="gap-1 bg-amber-500 text-white hover:bg-amber-500">
                <Trophy className="size-3" /> #{rank}
              </Badge>
            ) : rank !== null ? (
              <Badge variant="outline">#{rank}</Badge>
            ) : null}
          </div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-semibold">{hotel.name}</h3>
            {hotel.source === 'openstreetmap' && (
              <Badge variant="outline" className="shrink-0 text-[10px]">via OpenStreetMap</Badge>
            )}
          </div>
          <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
            <MapPin className="size-3.5 shrink-0" /> <span className="truncate">{hotel.address ?? `${hotel.city}, ${hotel.state}`}</span>
          </p>
          {hotel.address && <p className="ml-[18px] text-xs text-muted-foreground">{hotel.city}, {hotel.state}</p>}

          <div className="mt-3 space-y-1.5 text-sm">
            {hotel.stars ? (
              <p className="flex items-center gap-1.5">
                <span className="tracking-tight text-amber-500" aria-hidden>{'★'.repeat(Math.round(hotel.stars))}</span>
                <span>{hotel.stars}-star hotel</span>
              </p>
            ) : null}
            <p className="flex items-center gap-1">
              {hotel.rating > 0 ? (
                <>
                  <Star className="size-3.5 fill-accent text-accent" /> {hotel.rating.toFixed(1)}
                  <span className="text-muted-foreground">
                    · {hotel.review_count} review{hotel.review_count === 1 ? '' : 's'}
                  </span>
                </>
              ) : (
                <span className="text-muted-foreground">No guest reviews yet</span>
              )}
            </p>
          </div>

          <div className="mt-3 flex items-center justify-between border-t border-border pt-3">
            <span className="flex items-center gap-1 font-medium">
              <IndianRupee className="size-3.5" /> {hotel.price_per_night_inr.toLocaleString('en-IN')}/night
              {hotel.price_is_estimated && <span className="text-xs font-normal text-muted-foreground">(est.)</span>}
            </span>
            {hotel.distance_from_center_km != null && (
              <span className="text-xs text-muted-foreground">{hotel.distance_from_center_km} km from centre</span>
            )}
          </div>
          {hotel.hotel_type.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1">
              {hotel.hotel_type.map((t) => <Badge key={t} variant="outline" className="capitalize">{t}</Badge>)}
            </div>
          )}
        </CardContent>
      </Card>
    </Link>
  )
}

export default function HotelListPage() {
  // Filters live in the URL so "back" from a hotel's detail page returns to the same city/sort/page.
  const [params, setParams] = useSearchParams()
  const state = params.get('state') ?? ''
  const city = params.get('city') ?? ''
  const q = params.get('q') ?? ''
  const sort = (params.get('sort') as HotelSort | null) ?? 'best_rated'
  const minStars = Number(params.get('stars') ?? 0)
  const maxBudget = params.get('budget') ?? ''
  const page = Math.max(1, Number(params.get('page') ?? 1))

  const [searchInput, setSearchInput] = useState(q)
  const [budgetInput, setBudgetInput] = useState(maxBudget)

  const update = (changes: Record<string, string | number | null>, resetPage = true) => {
    const next = new URLSearchParams(params)
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === '' || v === 0) next.delete(k)
      else next.set(k, String(v))
    }
    if (resetPage) next.delete('page')
    setParams(next)
  }

  const statesQuery = useQuery({ queryKey: ['hotels', 'states'], queryFn: () => hotelService.states(), staleTime: 5 * 60_000 })
  const states = statesQuery.data?.data.data ?? []

  const citiesQuery = useQuery({
    queryKey: ['hotels', 'cities', state],
    queryFn: () => hotelService.cities(state || undefined),
    staleTime: 5 * 60_000,
  })
  const cityOptions = useMemo(
    () => [...(citiesQuery.data?.data.data ?? [])].sort((a, b) => a.city.localeCompare(b.city)),
    [citiesQuery.data]
  )
  const selectedCity = cityOptions.find((c) => c.city === city && (!state || c.state === state))

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ['hotels', 'browse', state, city, q, sort, minStars, maxBudget, page],
    queryFn: () =>
      hotelService.browse({
        state: state || undefined,
        city: city || undefined,
        q: q || undefined,
        sort,
        min_stars: minStars || undefined,
        max_budget_inr: maxBudget ? Number(maxBudget) : undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    placeholderData: keepPreviousData,
  })

  const { data: insights } = useQuery({ queryKey: ['hotel-insights'], queryFn: () => hotelService.demandInsights() })

  const result = data?.data
  const hotels = result?.data ?? []
  const totalHotels = states.reduce((n, s) => n + s.hotels, 0)
  const place = city ? city : state ? state : 'India'

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Hotel Recommendations</h1>
        <p className="text-muted-foreground">
          {totalHotels > 0
            ? `${totalHotels.toLocaleString('en-IN')} hotels across ${states.length} states & UTs — pick a city and sort by best rated.`
            : 'Find stays city-wise and sort by best rated.'}
        </p>
      </div>

      {/* Location + sort */}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <select
          className={selectClass}
          aria-label="State"
          value={state}
          onChange={(e) => update({ state: e.target.value, city: null })}
        >
          <option value="">All states</option>
          {states.map((s) => (
            <option key={s.state} value={s.state}>
              {s.state} ({s.hotels.toLocaleString('en-IN')})
            </option>
          ))}
        </select>

        <select
          className={selectClass}
          aria-label="City"
          value={selectedCity ? `${selectedCity.state}|${selectedCity.city}` : ''}
          disabled={citiesQuery.isLoading}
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
              {!state ? `, ${c.state}` : ''} — {c.hotels.toLocaleString('en-IN')} hotel{c.hotels === 1 ? '' : 's'}
              {c.rated > 0 ? `, ${c.rated} rated` : ''}
            </option>
          ))}
        </select>

        <select className={selectClass} aria-label="Sort by" value={sort} onChange={(e) => update({ sort: e.target.value === 'best_rated' ? null : e.target.value })}>
          {SORT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              Sort: {o.label}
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
          <Input placeholder="Hotel name" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} className="w-44" />
          <Button type="submit" variant="outline" size="icon" aria-label="Search">
            <Search className="size-4" />
          </Button>
        </form>
      </div>

      {/* Quality + budget */}
      <div className="mb-8 flex flex-wrap items-center gap-2">
        <span className="text-sm text-muted-foreground">Star class:</span>
        {STAR_FILTERS.map((f) => (
          <button
            key={f.value}
            onClick={() => update({ stars: f.value })}
            aria-pressed={minStars === f.value}
            className={`rounded-full border px-3 py-1 text-sm transition-colors ${
              minStars === f.value ? 'border-primary bg-primary text-primary-foreground' : 'border-border'
            }`}
          >
            {f.label}
          </button>
        ))}
        <form
          className="ml-auto flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            update({ budget: budgetInput })
          }}
        >
          <Input
            placeholder="Max budget/night (₹)"
            type="number"
            min={0}
            value={budgetInput}
            onChange={(e) => setBudgetInput(e.target.value)}
            className="w-48"
          />
          <Button type="submit" variant="outline">Apply</Button>
        </form>
      </div>

      {/* Result summary + active filters */}
      <div className="mb-4 flex flex-wrap items-center gap-2 text-sm">
        {result ? (
          <span>
            <strong>{result.total.toLocaleString('en-IN')}</strong> hotel{result.total === 1 ? '' : 's'} in {place}
            {selectedCity && selectedCity.rated > 0 ? ` · ${selectedCity.rated} rated` : ''}
            {sort === 'best_rated' ? ' · best rated first' : ''}
          </span>
        ) : (
          <span className="text-muted-foreground">Loading…</span>
        )}
        {isFetching && result && <span className="text-xs text-muted-foreground">Updating…</span>}
        {(state || city || q || minStars > 0 || maxBudget) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setSearchInput('')
              setBudgetInput('')
              setParams(new URLSearchParams(sort === 'best_rated' ? {} : { sort }))
            }}
          >
            <X className="mr-1 size-3.5" /> Clear filters
          </Button>
        )}
      </div>

      {isLoading && (
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-48" />)}
        </div>
      )}

      {!isLoading && hotels.length === 0 && (
        <Card>
          <CardContent className="py-16 text-center text-muted-foreground">
            No hotels match these filters. Try another city, a lower star class, or a higher budget.
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {hotels.map((hotel, i) => (
          <HotelCard
            key={hotel.id}
            hotel={hotel}
            rank={sort === 'best_rated' && isRated(hotel) ? (page - 1) * PAGE_SIZE + i + 1 : null}
          />
        ))}
      </div>

      {result && result.total_pages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-3 text-sm">
          <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => update({ page: page - 1 }, false)}>
            Previous
          </Button>
          <span className="tabular-nums text-muted-foreground">
            Page {page} of {result.total_pages.toLocaleString('en-IN')}
          </span>
          <Button variant="outline" size="sm" disabled={page >= result.total_pages} onClick={() => update({ page: page + 1 }, false)}>
            Next
          </Button>
        </div>
      )}

      <p className="mt-6 text-xs text-muted-foreground">
        Best rated = Travel Fusion guest reviews first, then official star class. Hotel names and locations come from
        OpenStreetMap; nightly prices marked “est.” are city-level estimates, not live quotes.
      </p>

      {insights?.data.data && (
        <Card className="mt-10">
          <CardContent className="p-6">
            <h3 className="mb-3 flex items-center gap-1.5 font-semibold">
              <TrendingUp className="size-4" /> Booking Trends
            </h3>
            <p className="mb-3 text-xs text-muted-foreground">{String(insights.data.data.source)}</p>
            <div className="grid gap-4 sm:grid-cols-2">
              {Object.entries(insights.data.data.by_hotel_type as Record<string, Record<string, number>>).map(([type, stats]) => (
                <div key={type} className="rounded-md border border-border p-4 text-sm">
                  <p className="mb-2 font-medium">{type}</p>
                  <p className="text-muted-foreground">Cancellation rate: {(stats.cancellation_rate * 100).toFixed(1)}%</p>
                  <p className="text-muted-foreground">Avg. lead time: {stats.avg_lead_time_days} days</p>
                  <p className="text-muted-foreground">Avg. stay: {stats.avg_length_of_stay_nights} nights</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
