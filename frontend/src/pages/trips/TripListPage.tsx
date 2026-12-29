import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Plus, MapPin, Calendar, Wallet } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { tripService } from '@/services/tripService'

export default function TripListPage() {
  const { data, isLoading } = useQuery({ queryKey: ['trips'], queryFn: () => tripService.listMine() })
  const trips = data?.data.data ?? []

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Your Trips</h1>
          <p className="text-muted-foreground">AI-generated itineraries you've planned</p>
        </div>
        <Button asChild>
          <Link to="/trips/plan"><Plus className="mr-1 size-4" /> Plan a trip</Link>
        </Button>
      </div>

      {isLoading && <div className="space-y-4">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-28" />)}</div>}

      {!isLoading && trips.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center gap-3 py-16 text-center">
            <MapPin className="size-10 text-muted-foreground" />
            <p className="text-muted-foreground">You haven't planned any trips yet.</p>
            <Button asChild>
              <Link to="/trips/plan">Plan your first trip</Link>
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="space-y-4">
        {trips.map((trip) => (
          <Link key={trip.id} to={`/trips/${trip.id}`}>
            <Card className="transition-shadow hover:shadow-md">
              <CardContent className="flex items-center justify-between p-6">
                <div>
                  <div className="mb-1 flex items-center gap-2">
                    <h3 className="font-semibold">{trip.title}</h3>
                    <Badge variant="outline" className="capitalize">{trip.status}</Badge>
                  </div>
                  <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                    <span className="flex items-center gap-1"><MapPin className="size-3.5" /> {trip.destination}</span>
                    <span className="flex items-center gap-1"><Calendar className="size-3.5" /> {trip.duration_days} days</span>
                    <span className="flex items-center gap-1"><Wallet className="size-3.5" /> ₹{trip.budget_inr.toLocaleString('en-IN')}</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  )
}
