import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { Layout, RequireAuth } from './components/layout'
import { Loading } from './components/ui'
import HomePage from './pages/HomePage'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import ProblemsPage from './pages/ProblemsPage'
import SubmissionsPage from './pages/SubmissionsPage'
import SubmissionDetailPage from './pages/SubmissionDetailPage'
import ContestsPage from './pages/ContestsPage'
import ContestPage from './pages/ContestPage'
import ContestFormPage from './pages/ContestFormPage'
import RankingsPage from './pages/RankingsPage'
import ProfilePage from './pages/ProfilePage'
import SettingsPage from './pages/SettingsPage'
import NotificationsPage from './pages/NotificationsPage'
import HelpPage from './pages/HelpPage'
import NotFoundPage from './pages/NotFoundPage'

// The editor workspace pulls in Monaco, so it is loaded on demand.
const LazyProblemPage = lazy(() => import('./pages/ProblemPage'))
const ProblemPage = () => <Suspense fallback={<Loading label="Muharrir yuklanmoqda..." />}><LazyProblemPage /></Suspense>

export default function App() {
  return (
    <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="login" element={<LoginPage />} />
          <Route path="register" element={<RegisterPage />} />
          <Route path="problems" element={<ProblemsPage />} />
          <Route path="problems/:code" element={<ProblemPage />} />
          <Route path="submissions" element={<SubmissionsPage />} />
          <Route path="submissions/:id" element={<SubmissionDetailPage />} />
          <Route path="contests" element={<ContestsPage />} />
          <Route path="contests/new" element={<RequireAuth staff><ContestFormPage /></RequireAuth>} />
          <Route path="contests/:id/edit" element={<RequireAuth staff><ContestFormPage /></RequireAuth>} />
          <Route path="contests/:id" element={<ContestPage />} />
          <Route path="contests/:id/:tab" element={<ContestPage />} />
          <Route path="contests/:id/problem/:label" element={<ProblemPage />} />
          <Route path="rankings" element={<RankingsPage />} />
          <Route path="users/:username" element={<ProfilePage />} />
          <Route path="settings" element={<RequireAuth><SettingsPage /></RequireAuth>} />
          <Route path="notifications" element={<RequireAuth><NotificationsPage /></RequireAuth>} />
          <Route path="help" element={<HelpPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
    </Routes>
  )
}
