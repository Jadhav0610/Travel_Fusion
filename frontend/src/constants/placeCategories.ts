import { Hotel, UtensilsCrossed, Hospital, Fuel, Landmark } from 'lucide-react'
import type { PlaceCategory } from '@/services/placeService'

export const CATEGORY_META: Record<PlaceCategory, { label: string; singular: string; color: string; Icon: typeof Hotel }> = {
  hotel: { label: 'Hotels', singular: 'Hotel', color: '#6366f1', Icon: Hotel },
  restaurant: { label: 'Restaurants', singular: 'Restaurant', color: '#f97316', Icon: UtensilsCrossed },
  hospital: { label: 'Hospitals', singular: 'Hospital', color: '#ef4444', Icon: Hospital },
  petrol_pump: { label: 'Petrol pumps', singular: 'Petrol pump', color: '#0ea5e9', Icon: Fuel },
  attraction: { label: 'Attractions', singular: 'Attraction', color: '#10b981', Icon: Landmark },
}

export function placeDisplayName(name: string | null, category: PlaceCategory) {
  return name ?? `Unnamed ${CATEGORY_META[category].singular.toLowerCase()}`
}
