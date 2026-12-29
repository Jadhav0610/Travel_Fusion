import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { MapPin, Search, Camera } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { landmarkService } from '@/services/landmarkService'

const STATES = [
  'Delhi', 'Uttar Pradesh', 'Rajasthan', 'Maharashtra', 'Madhya Pradesh', 'Odisha',
  'Telangana', 'Punjab', 'Goa', 'Karnataka', 'Tamil Nadu', 'Jammu and Kashmir',
]

export default function LandmarkListPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const initialSearch = searchParams.get('search') ?? ''
  const [searchInput, setSearchInput] = useState(initialSearch)
  const [state, setState] = useState<string | null>(null)
  const [page, setPage] = useState(1)

  const searchTerm = searchParams.get('search')

  const { data, isLoading } = useQuery({
    queryKey: searchTerm ? ['landmark-search', searchTerm] : ['landmark-list', state, page],
    queryFn: () => (searchTerm ? landmarkService.search(searchTerm) : landmarkService.list({ state: state ?? undefined, page, page_size: 12 })),
  })

  const results = searchTerm
    ? (data as Awaited<ReturnType<typeof landmarkService.search>>)?.data.data
    : (data as Awaited<ReturnType<typeof landmarkService.list>>)?.data.data
  const totalPages = !searchTerm ? (data as Awaited<ReturnType<typeof landmarkService.list>>)?.data.total_pages ?? 1 : 1

  const handleSearch = () => {
    if (searchInput.trim()) setSearchParams({ search: searchInput.trim() })
    else setSearchParams({})
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-3xl font-bold">Landmarks</h1>
          <p className="text-muted-foreground">Browse the monuments our AI can recognize from a photo</p>
        </div>
        <Button asChild>
          <Link to="/landmarks/recognize"><Camera className="mr-1 size-4" /> Identify from photo</Link>
        </Button>
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-56">
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="Search landmarks by name…"
            className="pl-10"
          />
        </div>
        <Button variant="outline" onClick={handleSearch}>Search</Button>
        {!searchTerm && (
          <select
            className="rounded-md border border-input bg-background px-3 py-2 text-sm"
            value={state ?? ''}
            onChange={(e) => {
              setState(e.target.value || null)
              setPage(1)
            }}
          >
            <option value="">All states</option>
            {STATES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {isLoading
          ? Array.from({ length: 9 }).map((_, i) => <Skeleton key={i} className="h-44" />)
          : results?.map((landmark) => (
              <Link key={landmark.id} to={`/landmarks/${landmark.id}`}>
                <Card className="h-full transition-shadow hover:shadow-md">
                  <CardContent className="p-6">
                    <h3 className="font-semibold">{landmark.name}</h3>
                    <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
                      <MapPin className="size-3.5" /> {landmark.city}, {landmark.state}
                    </p>
                    {landmark.unesco_status && <Badge variant="secondary" className="mt-3">UNESCO Site</Badge>}
                  </CardContent>
                </Card>
              </Link>
            ))}
      </div>

      {!isLoading && results?.length === 0 && (
        <p className="py-12 text-center text-muted-foreground">No landmarks found.</p>
      )}

      {!searchTerm && totalPages > 1 && (
        <div className="mt-8 flex justify-center gap-2">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </Button>
          <span className="flex items-center px-3 text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
            Next
          </Button>
        </div>
      )}
    </div>
  )
}
