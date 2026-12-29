export interface GeoPoint {
  latitude: number
  longitude: number
}

export interface User {
  id: string
  name: string
  email: string
  phone_number: string | null
  profile_picture_url: string | null
  role: string
  is_email_verified: boolean
  travel_preferences: Record<string, unknown>
  created_at: string
}

export interface NearbyPlace {
  name: string
  type: string
  distance_km: number | null
  rating: number | null
}

export interface FAQItem {
  question: string
  answer: string
}

export interface Landmark {
  id: string
  class_label: string
  name: string
  aliases: string[]
  state: string
  city: string
  location: GeoPoint
  nearest_railway_station: string | null
  nearest_airport: string | null
  nearest_bus_stop: string | null
  description: string
  history: string
  construction_year: string | null
  architect: string | null
  dynasty: string | null
  architectural_style: string | null
  unesco_status: boolean
  builder: string | null
  opening_time: string | null
  closing_time: string | null
  entry_fee_inr: { indian?: number; foreigner?: number } | null
  photography_rules: string | null
  best_season: string | null
  average_visit_duration_hours: number | null
  nearby_hotels: NearbyPlace[]
  nearby_restaurants: NearbyPlace[]
  nearby_cafes: NearbyPlace[]
  nearby_attractions: NearbyPlace[]
  interesting_facts: string[]
  suggested_itinerary: string[]
  travel_tips: string[]
  photography_tips: string[]
  safety_tips: string[]
  emergency_contacts: Record<string, string>
  gallery_image_urls: string[]
  video_urls: string[]
  external_references: string[]
  faqs: FAQItem[]
  popularity_score: number
}

export interface LandmarkSummary {
  id: string
  class_label: string
  name: string
  state: string
  city: string
  unesco_status: boolean
  popularity_score: number
  thumbnail_url: string | null
}

export interface MealPlan {
  breakfast: string | null
  lunch: string | null
  dinner: string | null
}

export interface DayPlan {
  day_number: number
  title: string
  morning_activities: string[]
  afternoon_activities: string[]
  evening_activities: string[]
  meals: MealPlan
  night_stay: string | null
  estimated_cost_inr: number
}

export interface Trip {
  id: string
  user_id: string
  title: string
  destination: string
  origin: string | null
  start_date: string | null
  end_date: string | null
  duration_days: number
  group_size: number
  travel_type: string
  budget_inr: number
  preferences: string[]
  food_preference: string | null
  transportation_preference: string | null
  hotel_preference: string | null
  day_plans: DayPlan[]
  packing_checklist: string[]
  travel_tips: string[]
  safety_tips: string[]
  alternative_plans: string[]
  estimated_total_cost_inr: number
  status: string
  generated_by_ai: boolean
  raw_prompt: string | null
  created_at: string
}

export interface Budget {
  id: string
  user_id: string
  trip_id: string | null
  destination: string
  days: number
  travelers: number
  total_budget_inr: number
  hotel_cost_inr: number
  food_cost_inr: number
  transport_cost_inr: number
  entry_tickets_cost_inr: number
  shopping_cost_inr: number
  miscellaneous_cost_inr: number
  estimated_total_cost_inr: number
  remaining_budget_inr: number
  suggestions: string[]
  created_at: string
}

export interface Hotel {
  id: string
  name: string
  city: string
  state: string
  location: GeoPoint
  price_per_night_inr: number
  rating: number
  review_count: number
  stars: number | null
  hotel_type: string[]
  amenities: string[]
  image_urls: string[]
  distance_from_center_km: number | null
  is_available: boolean
  booking_url: string | null
  address: string | null
  osm_url: string | null
  source: string
  price_is_estimated: boolean
}

export interface TouristPlace {
  id: string
  name: string
  state: string
  city: string
  location: GeoPoint | null
  category: string
  description: string | null
  popularity: number
  best_time_to_visit: string | null
  image_urls: string[]
  kind: string | null
  source: string
  osm_url: string | null
  wikipedia_url: string | null
  website: string | null
}

export interface Review {
  id: string
  user_id: string
  target_type: string
  target_id: string
  rating: number
  title: string | null
  comment: string
  image_urls: string[]
  liked_by_user_ids: string[]
  reported_by_user_ids: string[]
  is_hidden: boolean
  created_at: string
}

export interface Notification {
  id: string
  user_id: string
  type: string
  title: string
  message: string
  is_read: boolean
  related_entity_id: string | null
  created_at: string
}

export interface Favorite {
  id: string
  user_id: string
  target_type: string
  target_id: string
  created_at: string
}

export interface WeatherData {
  current: {
    temperature_c: number
    feels_like_c: number
    humidity_percent: number
    wind_speed_mps: number
    condition: string
    condition_description: string
    sunrise: string
    sunset: string
    travel_suggestion: string
    alerts: string[]
  }
  hourly_forecast: Array<{ datetime: string; temperature_c: number; condition: string; rain_probability_percent: number }>
  weekly_forecast: Array<{ date: string; avg_temperature_c: number; min_c: number; max_c: number }>
  cached: boolean
}

export interface TopKPrediction {
  class_label: string
  confidence: number
}

export interface PredictionResult {
  prediction: {
    id: string
    image_url: string
    predicted_class_label: string
    predicted_landmark_name: string
    confidence: number
    top_k_predictions: TopKPrediction[]
    inference_time_ms: number
    model_version: string
  }
  landmark: Landmark | null
  confident: boolean
  message: string | null
}

export interface PredictionSummary {
  id: string
  image_url: string
  predicted_class_label: string
  predicted_landmark_name: string
  confidence: number
  landmark_id: string | null
  created_at: string
}

export interface ChatSource {
  source: string
  ref: string
  score: number
}

export interface ChatResponse {
  session_id: string
  reply: string
  provider: string
  sources: ChatSource[]
}

export interface ChatSessionSummary {
  id: string
  title: string | null
  message_count: number
  updated_at: string
}
