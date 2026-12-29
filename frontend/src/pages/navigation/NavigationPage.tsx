import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker, useMap, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import { Navigation2, MapPin, Route as RouteIcon, Layers, ExternalLink } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import 'leaflet/dist/leaflet.css'
import { navigationService, type NearbyPOI } from '@/services/navigationService'
import { placeService, PLACE_CATEGORIES, type Bounds, type PlaceCategory } from '@/services/placeService'
import { CATEGORY_META, placeDisplayName } from '@/constants/placeCategories'
import { extractErrorMessage } from '@/services/apiClient'

// Vite bundles Leaflet's default marker icons incorrectly without this fix.
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as { _getIconUrl?: unknown })._getIconUrl
L.Icon.Default.mergeOptions({ iconRetinaUrl: markerIcon2x, iconUrl: markerIcon, shadowUrl: markerShadow })

const DELHI_CENTER: [number, number] = [28.6139, 77.209]
const MIN_ZOOM_FOR_PLACES = 12

const selectClass =
  'h-9 w-full rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50'

function ClickHandler({ onClick }: { onClick: (lat: number, lng: number) => void }) {
  useMapEvents({ click: (e) => onClick(e.latlng.lat, e.latlng.lng) })
  return null
}

/** Reports the visible area after every pan/zoom, and flies the camera when `target` changes. */
function ViewController({
  onView,
  target,
}: {
  onView: (bounds: Bounds, zoom: number) => void
  target: { center: [number, number]; zoom: number; key: number } | null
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
    if (target) map.flyTo(target.center, target.zoom, { duration: 0.8 })
  }, [target, map])
  return null
}

function roundBounds(b: Bounds): Bounds {
  const r = (n: number) => Math.round(n * 1000) / 1000
  return { south: r(b.south), west: r(b.west), north: r(b.north), east: r(b.east) }
}

export default function NavigationPage() {
  const [origin, setOrigin] = useState<[number, number] | null>(null)
  const [destination, setDestination] = useState<[number, number] | null>(null)
  const [profile, setProfile] = useState<'driving-car' | 'foot-walking' | 'cycling-regular'>('driving-car')
  const [nearbyResults, setNearbyResults] = useState<NearbyPOI[]>([])
  const [error, setError] = useState<string | null>(null)

  const [layers, setLayers] = useState<PlaceCategory[]>([...PLACE_CATEGORIES])
  const [view, setView] = useState<{ bounds: Bounds; zoom: number } | null>(null)
  const [target, setTarget] = useState<{ center: [number, number]; zoom: number; key: number } | null>(null)
  const [cityKey, setCityKey] = useState('')

  const routeMutation = useMutation({
    mutationFn: () =>
      navigationService.getRoute({
        origin_lat: origin![0],
        origin_lon: origin![1],
        destination_lat: destination![0],
        destination_lon: destination![1],
        profile,
      }),
    onError: (err) => setError(extractErrorMessage(err)),
  })

  const nearbyMutation = useMutation({
    mutationFn: (category: string) => {
      const center: [number, number] = origin ?? (view ? [(view.bounds.south + view.bounds.north) / 2, (view.bounds.west + view.bounds.east) / 2] : DELHI_CENTER)
      return navigationService.findNearby({ latitude: center[0], longitude: center[1], category })
    },
    onSuccess: (res) => setNearbyResults(res.data.data),
    onError: (err) => setError(extractErrorMessage(err)),
  })

  // All-India OpenStreetMap places (see scripts/import_osm_places.py), loaded for the visible area.
  const layerParam = layers.join(',')
  const zoomedIn = (view?.zoom ?? 0) >= MIN_ZOOM_FOR_PLACES
  const rounded = view ? roundBounds(view.bounds) : null
  const placesQuery = useQuery({
    queryKey: ['places', 'bounds', rounded, layerParam],
    queryFn: () => placeService.inBounds(rounded!, layerParam),
    enabled: zoomedIn && rounded !== null && layers.length > 0,
    placeholderData: keepPreviousData,
    staleTime: 60_000,
  })
  const placeMeta = zoomedIn && layers.length > 0 ? placesQuery.data?.data.data : undefined
  const placeMarkers = placeMeta?.places ?? []

  const citiesQuery = useQuery({
    queryKey: ['places', 'cities', 'all-india'],
    queryFn: () => placeService.cities({ limit: 5000 }),
    staleTime: 10 * 60_000,
  })
  const cityOptions = useMemo(
    () => [...(citiesQuery.data?.data.data ?? [])].sort((a, b) => a.state.localeCompare(b.state) || a.city.localeCompare(b.city)),
    [citiesQuery.data]
  )

  const goToCity = (key: string) => {
    setCityKey(key)
    const c = cityOptions.find((x) => `${x.state}|${x.city}` === key)
    if (c) setTarget({ center: [c.latitude, c.longitude], zoom: 14, key: Date.now() })
  }

  const toggleLayer = (c: PlaceCategory) =>
    setLayers((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : PLACE_CATEGORIES.filter((x) => prev.includes(x) || x === c)))

  const handleMapClick = (lat: number, lng: number) => {
    if (!origin) setOrigin([lat, lng])
    else if (!destination) setDestination([lat, lng])
    else {
      setOrigin([lat, lng])
      setDestination(null)
      routeMutation.reset()
    }
  }

  const routeTo = (lat: number, lng: number) => {
    setDestination([lat, lng])
    routeMutation.reset()
    setError(null)
  }

  const route = routeMutation.data?.data.data
  const polylineCoords: [number, number][] = route ? (decodePolyline(route.polyline) as [number, number][]) : []

  let overlayText: string
  if (layers.length === 0) overlayText = 'Turn on a category to show places'
  else if (!zoomedIn) overlayText = 'Zoom in to see hotels, restaurants, hospitals, petrol pumps & attractions'
  else if (!placeMeta) overlayText = 'Loading places…'
  else if (placeMeta.truncated)
    overlayText = `Showing ${placeMarkers.length.toLocaleString('en-IN')} of ${placeMeta.total_in_view.toLocaleString('en-IN')} places here — zoom in for all`
  else overlayText = `${placeMarkers.length.toLocaleString('en-IN')} places in view`

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">Maps</h1>
        <p className="text-muted-foreground">
          Hotels, restaurants, hospitals, petrol pumps and attractions across India. Click the map to set an origin, then a
          destination, or use <span className="font-medium">Route here</span> on any place.
        </p>
      </div>

      <div className="mb-4 flex flex-wrap gap-2">
        {PLACE_CATEGORIES.map((c) => {
          const { label, color, Icon } = CATEGORY_META[c]
          const active = layers.includes(c)
          return (
            <button
              key={c}
              onClick={() => toggleLayer(c)}
              aria-pressed={active}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm transition-colors ${
                active ? 'border-transparent text-white' : 'border-border text-muted-foreground'
              }`}
              style={active ? { backgroundColor: color } : undefined}
            >
              <Icon className="size-3.5" />
              {label}
            </button>
          )
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="relative h-[560px] overflow-hidden rounded-lg border border-border">
            <MapContainer center={DELHI_CENTER} zoom={13} preferCanvas className="size-full">
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
              <ClickHandler onClick={handleMapClick} />
              <ViewController onView={(bounds, zoom) => setView({ bounds, zoom })} target={target} />

              {placeMarkers.map((p) => (
                <CircleMarker
                  key={p.id}
                  center={[p.latitude, p.longitude]}
                  radius={6}
                  pathOptions={{ color: '#ffffff', weight: 1, fillColor: CATEGORY_META[p.category].color, fillOpacity: 0.9 }}
                  bubblingMouseEvents={false}
                >
                  <Popup>
                    <strong>{placeDisplayName(p.name, p.category)}</strong>
                    <br />
                    {CATEGORY_META[p.category].singular} · {p.city}
                    <br />
                    <button
                      type="button"
                      className="mt-1.5 rounded bg-indigo-500 px-2 py-0.5 text-xs font-medium text-white"
                      onClick={() => routeTo(p.latitude, p.longitude)}
                    >
                      Route here
                    </button>
                  </Popup>
                </CircleMarker>
              ))}

              {origin && (
                <Marker position={origin}>
                  <Popup>Origin</Popup>
                </Marker>
              )}
              {destination && (
                <Marker position={destination}>
                  <Popup>Destination</Popup>
                </Marker>
              )}
              {polylineCoords.length > 0 && <Polyline positions={polylineCoords} color="#6366f1" weight={5} />}
              {nearbyResults.map((poi, i) => (
                <Marker key={i} position={[poi.latitude, poi.longitude]}>
                  <Popup>{poi.name}</Popup>
                </Marker>
              ))}
            </MapContainer>

            <div className="pointer-events-none absolute bottom-3 left-3 z-[1000] rounded-md bg-background/90 px-3 py-1.5 text-xs shadow">
              {overlayText}
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Layers className="size-4" /> Go to city
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <select
                className={selectClass}
                value={cityKey}
                onChange={(e) => goToCity(e.target.value)}
                disabled={citiesQuery.isLoading}
                aria-label="Go to city"
              >
                <option value="">{citiesQuery.isLoading ? 'Loading cities…' : `Choose from ${cityOptions.length.toLocaleString('en-IN')} cities & towns`}</option>
                {cityOptions.map((c) => (
                  <option key={`${c.state}|${c.city}`} value={`${c.state}|${c.city}`}>
                    {c.city}, {c.state} ({c.total.toLocaleString('en-IN')})
                  </option>
                ))}
              </select>
              <Link to="/explore" className="flex items-center gap-1 text-xs text-primary hover:underline">
                <ExternalLink className="size-3" /> Browse city-wise lists on Explore
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <RouteIcon className="size-4" /> Route
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex gap-2">
                {(['driving-car', 'foot-walking', 'cycling-regular'] as const).map((p) => (
                  <button
                    key={p}
                    onClick={() => setProfile(p)}
                    className={`rounded-full border px-2.5 py-1 text-xs capitalize transition-colors ${
                      profile === p ? 'border-primary bg-primary text-primary-foreground' : 'border-border'
                    }`}
                  >
                    {p.split('-')[0]}
                  </button>
                ))}
              </div>
              <p className="text-xs text-muted-foreground">
                {origin ? `Origin set (${origin[0].toFixed(3)}, ${origin[1].toFixed(3)})` : 'Click map to set origin'}
              </p>
              <p className="text-xs text-muted-foreground">
                {destination ? `Destination set (${destination[0].toFixed(3)}, ${destination[1].toFixed(3)})` : 'Then click for destination'}
              </p>
              <Button
                className="w-full"
                disabled={!origin || !destination || routeMutation.isPending}
                onClick={() => {
                  setError(null)
                  routeMutation.mutate()
                }}
              >
                <Navigation2 className="mr-1 size-4" /> Get route
              </Button>
              {route && (
                <div className="rounded-md bg-secondary/50 p-3 text-sm">
                  <p>{route.distance_km} km · {route.duration_minutes} min</p>
                </div>
              )}
              {error && <p className="text-xs text-destructive">{error}</p>}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <MapPin className="size-4" /> Nearby
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-xs text-muted-foreground">Around your origin, or the map centre if none is set.</p>
              <div className="flex flex-wrap gap-1.5">
                {PLACE_CATEGORIES.map((cat) => {
                  const { label, color, Icon } = CATEGORY_META[cat]
                  return (
                    <button
                      key={cat}
                      onClick={() => nearbyMutation.mutate(cat)}
                      className="flex items-center gap-1 rounded-full border border-border px-2.5 py-0.5 text-xs transition-colors hover:bg-secondary"
                    >
                      <Icon className="size-3" style={{ color }} />
                      {label}
                    </button>
                  )
                })}
              </div>
              {nearbyMutation.isPending && <p className="text-xs text-muted-foreground">Searching…</p>}
              <ul className="max-h-48 space-y-1 overflow-y-auto text-xs">
                {nearbyResults.map((poi, i) => (
                  <li key={i}>
                    <button
                      className="w-full truncate rounded px-1 py-0.5 text-left text-muted-foreground hover:bg-secondary hover:text-foreground"
                      onClick={() => setTarget({ center: [poi.latitude, poi.longitude], zoom: 17, key: Date.now() })}
                    >
                      {poi.name}
                    </button>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}

// Decodes Google's encoded polyline algorithm format (used by OpenRouteService's default response).
function decodePolyline(encoded: string): [number, number][] {
  const points: [number, number][] = []
  let index = 0, lat = 0, lng = 0

  while (index < encoded.length) {
    let shift = 0, result = 0, byte: number
    do {
      byte = encoded.charCodeAt(index++) - 63
      result |= (byte & 0x1f) << shift
      shift += 5
    } while (byte >= 0x20)
    lat += result & 1 ? ~(result >> 1) : result >> 1

    shift = 0
    result = 0
    do {
      byte = encoded.charCodeAt(index++) - 63
      result |= (byte & 0x1f) << shift
      shift += 5
    } while (byte >= 0x20)
    lng += result & 1 ? ~(result >> 1) : result >> 1

    points.push([lat / 1e5, lng / 1e5])
  }
  return points
}
