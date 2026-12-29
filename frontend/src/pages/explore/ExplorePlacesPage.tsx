import { useEffect, useMemo, useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { MapContainer, TileLayer, CircleMarker, Popup, Tooltip, useMap, useMapEvents } from 'react-leaflet'
import type { LatLngBoundsExpression } from 'leaflet'
import { MapPin, Phone, Globe, Clock, ExternalLink, Search, X } from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import {
  placeService,
  PLACE_CATEGORIES,
  type Bounds,
  type CategoryCounts,
  type CitySummary,
  type PlaceCategory,
  type PlaceMarker,
} from '@/services/placeService'
import { CATEGORY_META, placeDisplayName as displayName } from '@/constants/placeCategories'

const INDIA_CENTER: [number, number] = [22.5, 79]
const MIN_ZOOM_FOR_PLACES = 11
const PAGE_SIZE = 30

const selectClass =
  'h-9 rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50'

function roundBounds(b: Bounds): Bounds {
  const r = (n: number) => Math.round(n * 1000) / 1000
  return { south: r(b.south), west: r(b.west), north: r(b.north), east: r(b.east) }
}

/** Reports viewport changes and lets the page drive the camera. */
function MapController({
  onView,
  target,
}: {
  onView: (bounds: Bounds, zoom: number) => void
  target: { bounds?: LatLngBoundsExpression; center?: [number, number]; zoom?: number; key: number } | null
}) {
  const map = useMap()

  const report = () => {
    const b = map.getBounds()
    onView({ south: b.getSouth(), west: b.getWest(), north: b.getNorth(), east: b.getEast() }, map.getZoom())
  }

  useMapEvents({ moveend: report })

  useEffect(() => {
    report()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (!target) return
    if (target.bounds) map.flyToBounds(target.bounds, { padding: [30, 30], duration: 0.8, maxZoom: 13 })
    else if (target.center) map.flyTo(target.center, target.zoom ?? 13, { duration: 0.8 })
  }, [target, map])

  return null
}

export default function ExplorePlacesPage() {
  const [state, setState] = useState('')
  const [city, setCity] = useState('')
  const [categories, setCategories] = useState<PlaceCategory[]>([...PLACE_CATEGORIES])
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [view, setView] = useState<{ bounds: Bounds; zoom: number } | null>(null)
  const [target, setTarget] = useState<{ bounds?: LatLngBoundsExpression; center?: [number, number]; zoom?: number; key: number } | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const categoryParam = categories.join(',')

  const statesQuery = useQuery({ queryKey: ['places', 'states'], queryFn: () => placeService.states(), staleTime: 5 * 60_000 })
  const states = statesQuery.data?.data.data ?? []

  const citiesQuery = useQuery({
    queryKey: ['places', 'cities', state],
    queryFn: () => placeService.cities({ state: state || undefined, limit: state ? 2000 : 400 }),
    staleTime: 5 * 60_000,
  })
  const cities = citiesQuery.data?.data.data ?? []
  const sortedCityOptions = useMemo(() => [...cities].sort((a, b) => a.city.localeCompare(b.city)), [cities])
  const selectedCity = cities.find((c) => c.city === city)

  const listQuery = useQuery({
    queryKey: ['places', 'list', state, city, categoryParam, search, page],
    queryFn: () =>
      placeService.search({
        state: state || undefined,
        city: city || undefined,
        categories: categoryParam,
        q: search || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    enabled: categories.length > 0 && Boolean(state || city || search),
    placeholderData: keepPreviousData,
  })

  const zoomedIn = (view?.zoom ?? 0) >= MIN_ZOOM_FOR_PLACES
  const roundedBounds = view ? roundBounds(view.bounds) : null
  const markersQuery = useQuery({
    queryKey: ['places', 'bounds', roundedBounds, categoryParam],
    queryFn: () => placeService.inBounds(roundedBounds!, categoryParam),
    enabled: zoomedIn && roundedBounds !== null && categories.length > 0,
    placeholderData: keepPreviousData,
    staleTime: 60_000,
  })
  const markers: PlaceMarker[] = zoomedIn ? markersQuery.data?.data.data.places ?? [] : []
  const markerMeta = markersQuery.data?.data.data

  const detailQuery = useQuery({
    queryKey: ['places', 'detail', selectedId],
    queryFn: () => placeService.get(selectedId!),
    enabled: selectedId !== null,
  })
  const detail = detailQuery.data?.data.data

  // Counts shown on the category chips follow the narrowest selection: city > state > all India.
  const counts: CategoryCounts = useMemo(() => {
    if (selectedCity) return selectedCity.by_category
    if (state) return states.find((s) => s.state === state)?.by_category ?? {}
    const all: CategoryCounts = {}
    for (const s of states) for (const c of PLACE_CATEGORIES) all[c] = (all[c] ?? 0) + (s.by_category[c] ?? 0)
    return all
  }, [selectedCity, state, states])
  const indiaTotal = states.reduce((sum, s) => sum + s.total, 0)

  const flyToCities = (list: CitySummary[]) => {
    if (list.length === 0) return
    const lats = list.map((c) => c.latitude)
    const lons = list.map((c) => c.longitude)
    setTarget({
      bounds: [
        [Math.min(...lats), Math.min(...lons)],
        [Math.max(...lats), Math.max(...lons)],
      ],
      key: Date.now(),
    })
  }

  // When a state is picked, frame all its towns once they load.
  useEffect(() => {
    if (state && !city && citiesQuery.data) flyToCities(citiesQuery.data.data.data)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state, citiesQuery.data])

  const chooseState = (value: string) => {
    setState(value)
    setCity('')
    setPage(1)
    setSelectedId(null)
    if (!value) setTarget({ center: INDIA_CENTER, zoom: 5, key: Date.now() })
  }

  const chooseCity = (value: string) => {
    setCity(value)
    setPage(1)
    setSelectedId(null)
    const c = cities.find((x) => x.city === value)
    if (c) {
      if (!state) setState(c.state)
      setTarget({ center: [c.latitude, c.longitude], zoom: 13, key: Date.now() })
    }
  }

  const toggleCategory = (c: PlaceCategory) => {
    setPage(1)
    setCategories((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : PLACE_CATEGORIES.filter((x) => prev.includes(x) || x === c)))
  }

  const focusPlace = (id: string, lat: number, lon: number) => {
    setSelectedId(id)
    setTarget({ center: [lat, lon], zoom: 17, key: Date.now() })
  }

  const list = listQuery.data?.data
  const totalPages = list?.total_pages ?? 0

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">Explore India</h1>
        <p className="text-muted-foreground">
          {indiaTotal > 0
            ? `${indiaTotal.toLocaleString('en-IN')} hotels, restaurants, hospitals, petrol pumps and attractions across ${states.length} states & UTs, from OpenStreetMap.`
            : 'Hotels, restaurants, hospitals, petrol pumps and attractions across India, from OpenStreetMap.'}
        </p>
      </div>

      {/* Filters */}
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <select className={selectClass} value={state} onChange={(e) => chooseState(e.target.value)} aria-label="State">
          <option value="">All India</option>
          {states.map((s) => (
            <option key={s.state} value={s.state}>
              {s.state} ({s.total.toLocaleString('en-IN')})
            </option>
          ))}
        </select>
        <select
          className={selectClass}
          value={city}
          onChange={(e) => chooseCity(e.target.value)}
          aria-label="City"
          disabled={citiesQuery.isLoading}
        >
          <option value="">{state ? `All cities in ${state}` : 'Choose a city'}</option>
          {sortedCityOptions.map((c) => (
            <option key={`${c.state}|${c.city}`} value={c.city}>
              {c.city}
              {!state ? `, ${c.state}` : ''} ({c.total.toLocaleString('en-IN')})
            </option>
          ))}
        </select>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            setPage(1)
            setSearch(searchInput.trim())
          }}
        >
          <Input placeholder="Search by name" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} className="w-48" />
          <Button type="submit" variant="outline" size="icon" aria-label="Search">
            <Search className="size-4" />
          </Button>
          {search && (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Clear search"
              onClick={() => {
                setSearch('')
                setSearchInput('')
              }}
            >
              <X className="size-4" />
            </Button>
          )}
        </form>
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        {PLACE_CATEGORIES.map((c) => {
          const { label, color, Icon } = CATEGORY_META[c]
          const active = categories.includes(c)
          return (
            <button
              key={c}
              onClick={() => toggleCategory(c)}
              aria-pressed={active}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm transition-colors ${
                active ? 'border-transparent text-white' : 'border-border text-muted-foreground'
              }`}
              style={active ? { backgroundColor: color } : undefined}
            >
              <Icon className="size-3.5" />
              {label}
              {counts[c] !== undefined && <span className="tabular-nums opacity-80">{counts[c]!.toLocaleString('en-IN')}</span>}
            </button>
          )
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Map */}
        <div className="lg:col-span-2">
          <div className="relative h-[600px] overflow-hidden rounded-lg border border-border">
            <MapContainer center={INDIA_CENTER} zoom={5} preferCanvas className="size-full">
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
              <MapController onView={(bounds, zoom) => setView({ bounds, zoom })} target={target} />

              {/* Zoomed out: one bubble per city, sized by how many places it has */}
              {!zoomedIn &&
                cities.map((c) => (
                  <CircleMarker
                    key={`${c.state}|${c.city}`}
                    center={[c.latitude, c.longitude]}
                    radius={Math.min(4 + Math.sqrt(c.total) / 2, 22)}
                    pathOptions={{ color: '#6366f1', fillColor: '#6366f1', fillOpacity: 0.35, weight: 1 }}
                    eventHandlers={{ click: () => chooseCity(c.city) }}
                  >
                    <Tooltip>
                      {c.city}, {c.state}: {c.total.toLocaleString('en-IN')} places
                    </Tooltip>
                  </CircleMarker>
                ))}

              {markers.map((m) => (
                <CircleMarker
                  key={m.id}
                  center={[m.latitude, m.longitude]}
                  radius={m.id === selectedId ? 9 : 6}
                  pathOptions={{
                    color: m.id === selectedId ? '#111827' : '#ffffff',
                    weight: m.id === selectedId ? 2.5 : 1,
                    fillColor: CATEGORY_META[m.category].color,
                    fillOpacity: 0.9,
                  }}
                  eventHandlers={{ click: () => setSelectedId(m.id) }}
                >
                  <Popup>
                    <strong>{displayName(m.name, m.category)}</strong>
                    <br />
                    {CATEGORY_META[m.category].singular}
                    {m.subtype && m.subtype !== m.category && m.subtype !== 'fuel' ? ` · ${m.subtype.replace(/_/g, ' ')}` : ''} · {m.city}
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>

            <div className="pointer-events-none absolute bottom-3 left-3 z-[1000] rounded-md bg-background/90 px-3 py-1.5 text-xs shadow">
              {!zoomedIn
                ? 'Zoom in or pick a city to see individual places'
                : markersQuery.isFetching && !markerMeta
                  ? 'Loading places…'
                  : markerMeta?.truncated
                    ? `Showing ${markers.length.toLocaleString('en-IN')} of ${markerMeta.total_in_view.toLocaleString('en-IN')} here — zoom in for all`
                    : `${markers.length.toLocaleString('en-IN')} places in view`}
            </div>
          </div>
        </div>

        {/* Side panel: selected place, then the list */}
        <div className="space-y-4">
          {selectedId && (
            <Card>
              <CardContent className="space-y-2 p-4">
                {detailQuery.isLoading || !detail ? (
                  <Skeleton className="h-24" />
                ) : (
                  <>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold">{displayName(detail.name, detail.category)}</p>
                        <p className="text-xs text-muted-foreground">
                          {detail.city}, {detail.state}
                        </p>
                      </div>
                      <Button variant="ghost" size="icon" aria-label="Close" onClick={() => setSelectedId(null)}>
                        <X className="size-4" />
                      </Button>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      <Badge style={{ backgroundColor: CATEGORY_META[detail.category].color }} className="text-white">
                        {CATEGORY_META[detail.category].singular}
                      </Badge>
                      {detail.subtype && !['fuel', 'restaurant', 'hospital', detail.category].includes(detail.subtype) && (
                        <Badge variant="outline" className="capitalize">{detail.subtype.replace(/_/g, ' ')}</Badge>
                      )}
                      {detail.stars && <Badge variant="outline">{detail.stars}★</Badge>}
                      {detail.brand && <Badge variant="outline">{detail.brand}</Badge>}
                    </div>
                    <div className="space-y-1 text-sm">
                      {detail.address && (
                        <p className="flex gap-1.5"><MapPin className="mt-0.5 size-3.5 shrink-0" /> {detail.address}</p>
                      )}
                      {detail.cuisine && <p className="capitalize text-muted-foreground">Cuisine: {detail.cuisine.replace(/;/g, ', ').replace(/_/g, ' ')}</p>}
                      {detail.opening_hours && (
                        <p className="flex gap-1.5"><Clock className="mt-0.5 size-3.5 shrink-0" /> {detail.opening_hours}</p>
                      )}
                      {detail.phone && (
                        <p className="flex gap-1.5"><Phone className="mt-0.5 size-3.5 shrink-0" /> <a className="hover:underline" href={`tel:${detail.phone.split(';')[0]}`}>{detail.phone}</a></p>
                      )}
                      {detail.website && (
                        <p className="flex gap-1.5 break-all"><Globe className="mt-0.5 size-3.5 shrink-0" /> <a className="text-primary hover:underline" href={detail.website} target="_blank" rel="noreferrer">{detail.website}</a></p>
                      )}
                    </div>
                    <div className="flex gap-2 pt-1">
                      <Button size="sm" variant="outline" asChild>
                        <a href={`https://www.openstreetmap.org/directions?to=${detail.latitude}%2C${detail.longitude}`} target="_blank" rel="noreferrer">
                          Directions
                        </a>
                      </Button>
                      <Button size="sm" variant="ghost" asChild>
                        <a href={detail.osm_url} target="_blank" rel="noreferrer"><ExternalLink className="mr-1 size-3.5" /> OpenStreetMap</a>
                      </Button>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardContent className="p-0">
              <div className="border-b border-border px-4 py-3 text-sm">
                {!state && !city && !search ? (
                  <span className="text-muted-foreground">Pick a state or city, or search by name, to list places.</span>
                ) : list ? (
                  <span>
                    <strong>{list.total.toLocaleString('en-IN')}</strong> places
                    {city ? ` in ${city}` : state ? ` in ${state}` : ''}
                    {search ? ` matching "${search}"` : ''}
                  </span>
                ) : (
                  <span className="text-muted-foreground">Loading…</span>
                )}
              </div>

              <div className="max-h-[480px] overflow-y-auto">
                {listQuery.isLoading &&
                  Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="m-3 h-12" />)}
                {list?.data.map((p) => {
                  const { Icon, color } = CATEGORY_META[p.category]
                  return (
                    <button
                      key={p.id}
                      onClick={() => focusPlace(p.id, p.latitude, p.longitude)}
                      className={`flex w-full items-start gap-3 border-b border-border px-4 py-2.5 text-left transition-colors last:border-0 hover:bg-secondary ${
                        p.id === selectedId ? 'bg-secondary' : ''
                      }`}
                    >
                      <Icon className="mt-0.5 size-4 shrink-0" style={{ color }} />
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium">{displayName(p.name, p.category)}</span>
                        <span className="block truncate text-xs text-muted-foreground">
                          {p.address ?? `${p.city}, ${p.state}`}
                        </span>
                      </span>
                    </button>
                  )
                })}
                {list && list.data.length === 0 && (
                  <p className="px-4 py-8 text-center text-sm text-muted-foreground">No places match these filters.</p>
                )}
              </div>

              {totalPages > 1 && (
                <div className="flex items-center justify-between border-t border-border px-4 py-2 text-xs">
                  <Button size="sm" variant="ghost" disabled={page <= 1} onClick={() => setPage((n) => n - 1)}>
                    Previous
                  </Button>
                  <span className="tabular-nums text-muted-foreground">
                    Page {page} of {totalPages}
                  </span>
                  <Button size="sm" variant="ghost" disabled={page >= totalPages} onClick={() => setPage((n) => n + 1)}>
                    Next
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
