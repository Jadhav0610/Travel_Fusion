import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { ArrowLeft, ExternalLink, IndianRupee, MapPin, Navigation2, Star } from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { hotelService } from '@/services/hotelService'

// Vite bundles Leaflet's default marker icons incorrectly without this fix.
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as { _getIconUrl?: unknown })._getIconUrl
L.Icon.Default.mergeOptions({ iconRetinaUrl: markerIcon2x, iconUrl: markerIcon, shadowUrl: markerShadow })

export default function HotelDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { data, isLoading, isError } = useQuery({
    queryKey: ['hotel', id],
    queryFn: () => hotelService.getById(id!),
    enabled: !!id,
  })
  const hotel = data?.data.data

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10">
        <Skeleton className="h-96" />
      </div>
    )
  }

  if (isError || !hotel) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-center text-muted-foreground">
        Hotel not found. <Link to="/hotels" className="text-primary underline">Back to hotels</Link>
      </div>
    )
  }

  const { latitude, longitude } = hotel.location
  const directionsUrl = `https://www.openstreetmap.org/directions?to=${latitude}%2C${longitude}`
  const osmUrl = hotel.osm_url ?? `https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=17/${latitude}/${longitude}`

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <Link to="/hotels" className="mb-4 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> Back to hotels
      </Link>

      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold">{hotel.name}</h1>
          <p className="mt-1 flex items-center gap-1 text-muted-foreground">
            <MapPin className="size-4" /> {hotel.address ? `${hotel.address}, ` : ''}{hotel.city}, {hotel.state}
          </p>
        </div>
        {hotel.source === 'openstreetmap' && <Badge variant="outline">via OpenStreetMap</Badge>}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="h-[420px] overflow-hidden rounded-lg border border-border">
            <MapContainer center={[latitude, longitude]} zoom={16} className="size-full">
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
              <Marker position={[latitude, longitude]}>
                <Popup>{hotel.name}</Popup>
              </Marker>
            </MapContainer>
          </div>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Guest rating</span>
                {hotel.rating > 0 ? (
                  <span className="flex items-center gap-1">
                    <Star className="size-3.5 fill-accent text-accent" /> {hotel.rating.toFixed(1)}
                    {hotel.review_count > 0 && (
                      <span className="text-xs text-muted-foreground">
                        ({hotel.review_count} review{hotel.review_count === 1 ? '' : 's'})
                      </span>
                    )}
                  </span>
                ) : (
                  <span className="text-muted-foreground">No reviews yet</span>
                )}
              </div>
              {hotel.stars && (
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Star class</span>
                  <span className="text-amber-500">{'★'.repeat(Math.round(hotel.stars))} <span className="text-foreground">{hotel.stars}-star</span></span>
                </div>
              )}
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Price</span>
                <span className="flex items-center gap-1 font-medium">
                  <IndianRupee className="size-3.5" /> {hotel.price_per_night_inr.toLocaleString('en-IN')}/night
                  {hotel.price_is_estimated && <span className="text-xs font-normal text-muted-foreground">(est.)</span>}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Coordinates</span>
                <span>{latitude.toFixed(4)}, {longitude.toFixed(4)}</span>
              </div>
              {hotel.hotel_type.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {hotel.hotel_type.map((t) => <Badge key={t} variant="outline" className="capitalize">{t}</Badge>)}
                </div>
              )}
              {hotel.amenities.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {hotel.amenities.map((a) => <Badge key={a} variant="secondary">{a}</Badge>)}
                </div>
              )}
              {hotel.price_is_estimated && (
                <p className="text-xs text-muted-foreground">
                  OpenStreetMap has no pricing data — this nightly price is an estimate for the city, not a live quote.
                </p>
              )}
              <div className="flex flex-col gap-2 pt-2">
                <Button asChild>
                  <a href={directionsUrl} target="_blank" rel="noreferrer"><Navigation2 className="mr-1 size-4" /> Get directions</a>
                </Button>
                <Button asChild variant="outline">
                  <a href={osmUrl} target="_blank" rel="noreferrer"><ExternalLink className="mr-1 size-4" /> View on OpenStreetMap</a>
                </Button>
                {hotel.booking_url && (
                  <Button asChild variant="outline">
                    <a href={hotel.booking_url} target="_blank" rel="noreferrer"><ExternalLink className="mr-1 size-4" /> Book</a>
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
