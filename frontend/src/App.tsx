import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import PublicOnlyRoute from './components/PublicOnlyRoute'
import { LoadingMessage } from './components/StatusMessage'
import { AuthProvider } from './context/AuthContext'
import { SavedJobsProvider } from './context/SavedJobsContext'

// Each page is its own chunk, so the first load only downloads the page being visited.
const AnalysisDetailPage = lazy(() => import('./pages/AnalysisDetailPage'))
const AnalyzePage = lazy(() => import('./pages/AnalyzePage'))
const HistoryPage = lazy(() => import('./pages/HistoryPage'))
const JobDetailPage = lazy(() => import('./pages/JobDetailPage'))
const JobsPage = lazy(() => import('./pages/JobsPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const SavedPage = lazy(() => import('./pages/SavedPage'))
const SignupPage = lazy(() => import('./pages/SignupPage'))
const UploadPage = lazy(() => import('./pages/UploadPage'))

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        {/* Covers login/signup; pages inside Layout have their own boundary so the header stays put. */}
        <Suspense fallback={<LoadingMessage />}>
          <Routes>
            <Route element={<PublicOnlyRoute />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />
            </Route>

            <Route element={<ProtectedRoute />}>
              <Route
                element={
                  <SavedJobsProvider>
                    <Layout />
                  </SavedJobsProvider>
                }
              >
                <Route path="/upload" element={<UploadPage />} />
                <Route path="/analyze" element={<AnalyzePage />} />
                <Route path="/analyses/:id" element={<AnalysisDetailPage />} />
                <Route path="/jobs" element={<JobsPage />} />
                <Route path="/jobs/:id" element={<JobDetailPage />} />
                <Route path="/saved" element={<SavedPage />} />
                <Route path="/history" element={<HistoryPage />} />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/upload" replace />} />
          </Routes>
        </Suspense>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
