import { Routes, Route } from 'react-router-dom'
import { MainLayout } from '@/layouts/MainLayout'
import { ProtectedRoute } from '@/routes/ProtectedRoute'

import LandingPage from '@/pages/LandingPage'
import LoginPage from '@/pages/auth/LoginPage'
import RegisterPage from '@/pages/auth/RegisterPage'
import VerifyOtpPage from '@/pages/auth/VerifyOtpPage'
import ForgotPasswordPage from '@/pages/auth/ForgotPasswordPage'
import ResetPasswordPage from '@/pages/auth/ResetPasswordPage'

import DashboardPage from '@/pages/dashboard/DashboardPage'
import ProfilePage from '@/pages/profile/ProfilePage'

import LandmarkListPage from '@/pages/landmarks/LandmarkListPage'
import LandmarkDetailPage from '@/pages/landmarks/LandmarkDetailPage'
import LandmarkRecognizePage from '@/pages/landmarks/LandmarkRecognizePage'

import TripListPage from '@/pages/trips/TripListPage'
import TripPlannerPage from '@/pages/trips/TripPlannerPage'
import TripDetailPage from '@/pages/trips/TripDetailPage'

import BudgetPlannerPage from '@/pages/budget/BudgetPlannerPage'

import HotelListPage from '@/pages/hotels/HotelListPage'
import HotelDetailPage from '@/pages/hotels/HotelDetailPage'
import TourismListPage from '@/pages/tourism/TourismListPage'
import NavigationPage from '@/pages/navigation/NavigationPage'
import ExplorePlacesPage from '@/pages/explore/ExplorePlacesPage'
import AssistantPage from '@/pages/assistant/AssistantPage'

import NotFoundPage from '@/pages/NotFoundPage'

function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify-otp" element={<VerifyOtpPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />

        <Route path="/landmarks" element={<LandmarkListPage />} />
        <Route path="/landmarks/recognize" element={<LandmarkRecognizePage />} />
        <Route path="/landmarks/:id" element={<LandmarkDetailPage />} />

        <Route path="/hotels" element={<HotelListPage />} />
        <Route path="/hotels/:id" element={<HotelDetailPage />} />
        <Route path="/tourism" element={<TourismListPage />} />
        <Route path="/navigation" element={<NavigationPage />} />
        <Route path="/explore" element={<ExplorePlacesPage />} />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/trips"
          element={
            <ProtectedRoute>
              <TripListPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/trips/plan"
          element={
            <ProtectedRoute>
              <TripPlannerPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/trips/:id"
          element={
            <ProtectedRoute>
              <TripDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/budget"
          element={
            <ProtectedRoute>
              <BudgetPlannerPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/assistant"
          element={
            <ProtectedRoute>
              <AssistantPage />
            </ProtectedRoute>
          }
        />

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
