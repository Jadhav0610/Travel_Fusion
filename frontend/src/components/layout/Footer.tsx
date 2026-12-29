import { Link } from 'react-router-dom'
import { Compass } from 'lucide-react'

export function Footer() {
  return (
    <footer className="border-t border-border bg-secondary/30">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 lg:grid-cols-4 lg:px-8">
        <div>
          <div className="flex items-center gap-2 font-bold text-lg">
            <Compass className="size-5 text-primary" />
            Travel Fusion
          </div>
          <p className="mt-2 text-sm text-muted-foreground">
            AI-powered travel planning — landmark recognition, smart itineraries, and personalized recommendations.
          </p>
        </div>

        <div>
          <h3 className="mb-3 text-sm font-semibold">Explore</h3>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link to="/landmarks" className="hover:text-foreground">Landmarks</Link></li>
            <li><Link to="/tourism" className="hover:text-foreground">Recommendations</Link></li>
            <li><Link to="/hotels" className="hover:text-foreground">Hotels</Link></li>
          </ul>
        </div>

        <div>
          <h3 className="mb-3 text-sm font-semibold">Plan</h3>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link to="/trips" className="hover:text-foreground">Trip Planner</Link></li>
            <li><Link to="/budget" className="hover:text-foreground">Budget Planner</Link></li>
            <li><Link to="/navigation" className="hover:text-foreground">Maps</Link></li>
          </ul>
        </div>

        <div>
          <h3 className="mb-3 text-sm font-semibold">Account</h3>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link to="/login" className="hover:text-foreground">Log in</Link></li>
            <li><Link to="/register" className="hover:text-foreground">Sign up</Link></li>
          </ul>
        </div>
      </div>

      <div className="border-t border-border py-4 text-center text-xs text-muted-foreground">
        © {new Date().getFullYear()} Travel Fusion. Built for educational purposes.
      </div>
    </footer>
  )
}
