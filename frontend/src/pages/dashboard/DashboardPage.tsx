import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Plus, MapPin, Wallet, Bell, Sparkles, Compass, Hotel as HotelIcon, TrendingUp, ArrowRight,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/contexts/AuthContext'
import { tripService } from '@/services/tripService'
import { budgetService } from '@/services/budgetService'
import { notificationService } from '@/services/notificationService'
import { tourismService } from '@/services/tourismService'

export default function DashboardPage() {
  const { user } = useAuth()

  const { data: tripsData, isLoading: tripsLoading } = useQuery({ queryKey: ['trips'], queryFn: () => tripService.listMine() })
  const { data: budgetsData } = useQuery({ queryKey: ['budgets'], queryFn: () => budgetService.listMine() })
  const { data: notificationsData } = useQuery({ queryKey: ['notifications'], queryFn: () => notificationService.list() })
  const { data: recsData, isLoading: recsLoading } = useQuery({ queryKey: ['tourism-recs'], queryFn: () => tourismService.recommendations() })

  const trips = tripsData?.data.data ?? []
  const latestBudget = budgetsData?.data.data[0]
  const notifications = notificationsData?.data.data.notifications.slice(0, 4) ?? []
  const unreadCount = notificationsData?.data.data.unread_count ?? 0

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-3xl font-bold">Welcome back, {user?.name?.split(' ')[0]}</h1>
          <p className="text-muted-foreground">Here's what's happening with your travel plans</p>
        </div>
        <div className="flex gap-2">
          <Button asChild>
            <Link to="/trips/plan"><Plus className="mr-1 size-4" /> Plan a trip</Link>
          </Button>
          <Button variant="outline" asChild>
            <Link to="/landmarks/recognize"><Sparkles className="mr-1 size-4" /> Identify landmark</Link>
          </Button>
        </div>
      </div>

      <div className="mb-8 grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Recent trips */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recent Trips</CardTitle>
            <Link to="/trips" className="flex items-center gap-1 text-sm text-primary hover:underline">
              View all <ArrowRight className="size-3.5" />
            </Link>
          </CardHeader>
          <CardContent>
            {tripsLoading && <Skeleton className="h-24" />}
            {!tripsLoading && trips.length === 0 && (
              <div className="flex flex-col items-center gap-2 py-10 text-center text-muted-foreground">
                <Compass className="size-8" />
                <p>No trips yet — let's plan one.</p>
              </div>
            )}
            <div className="space-y-3">
              {trips.slice(0, 4).map((trip) => (
                <Link key={trip.id} to={`/trips/${trip.id}`} className="flex items-center justify-between rounded-md border border-border p-3 hover:bg-secondary/50">
                  <div>
                    <p className="font-medium">{trip.title}</p>
                    <p className="flex items-center gap-1 text-xs text-muted-foreground">
                      <MapPin className="size-3" /> {trip.destination} · {trip.duration_days} days
                    </p>
                  </div>
                  <Badge variant="outline" className="capitalize">{trip.status}</Badge>
                </Link>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Notifications */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Bell className="size-4" /> Notifications
            </CardTitle>
            {unreadCount > 0 && <Badge variant="accent">{unreadCount} new</Badge>}
          </CardHeader>
          <CardContent className="space-y-2">
            {notifications.length === 0 && <p className="text-sm text-muted-foreground">You're all caught up.</p>}
            {notifications.map((n) => (
              <div key={n.id} className={`rounded-md border p-2.5 text-sm ${n.is_read ? 'border-border' : 'border-primary/40 bg-primary/5'}`}>
                <p className="font-medium">{n.title}</p>
                <p className="text-xs text-muted-foreground">{n.message}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Budget summary */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wallet className="size-4" /> Budget Summary
            </CardTitle>
          </CardHeader>
          <CardContent>
            {latestBudget ? (
              <div className="space-y-2 text-sm">
                <p className="font-medium">{latestBudget.destination}</p>
                <div className="flex justify-between text-muted-foreground">
                  <span>Estimated cost</span>
                  <span>₹{latestBudget.estimated_total_cost_inr.toLocaleString('en-IN')}</span>
                </div>
                <div className="flex justify-between text-muted-foreground">
                  <span>Remaining</span>
                  <span className={latestBudget.remaining_budget_inr < 0 ? 'text-destructive' : 'text-primary'}>
                    ₹{latestBudget.remaining_budget_inr.toLocaleString('en-IN')}
                  </span>
                </div>
                <Button variant="outline" size="sm" className="mt-2 w-full" asChild>
                  <Link to="/budget">Open Budget Planner</Link>
                </Button>
              </div>
            ) : (
              <div className="py-4 text-center text-sm text-muted-foreground">
                No budgets yet.
                <Button variant="link" asChild className="block">
                  <Link to="/budget">Estimate your first trip cost</Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Trending attractions */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="size-4" /> Recommended for You
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {recsLoading && <Skeleton className="h-24" />}
            {recsData?.data.data.slice(0, 4).map((place) => (
              <div key={place.id} className="flex items-center justify-between text-sm">
                <span>{place.name}</span>
                <Badge variant="outline" className="capitalize">{place.category}</Badge>
              </div>
            ))}
            {!recsLoading && (recsData?.data.data.length ?? 0) === 0 && (
              <p className="text-sm text-muted-foreground">Search around to get personalized picks.</p>
            )}
          </CardContent>
        </Card>

        {/* Quick links */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Links</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-2">
            <Button variant="secondary" size="sm" asChild><Link to="/hotels"><HotelIcon className="mr-1 size-3.5" /> Hotels</Link></Button>
            <Button variant="secondary" size="sm" asChild><Link to="/navigation"><MapPin className="mr-1 size-3.5" /> Maps</Link></Button>
            <Button variant="secondary" size="sm" asChild><Link to="/assistant"><Sparkles className="mr-1 size-3.5" /> Assistant</Link></Button>
            <Button variant="secondary" size="sm" asChild><Link to="/landmarks"><Compass className="mr-1 size-3.5" /> Landmarks</Link></Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
