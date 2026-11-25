import { lazy, Suspense } from "react";
import { LoadingMessage } from "./components/StatusMessage";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import PublicOnlyRoute from "./components/PublicOnlyRoute";
import { AuthProvider } from "./context/AuthContext";

const AnalysisDetailPage = lazy(() => import("./pages/AnalysisDetailPage"));
const AnalyzePage = lazy(() => import("./pages/AnalyzePage"));
const DocumentsPage = lazy(() => import("./pages/DocumentsPage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));
const JobDetailPage = lazy(() => import("./pages/JobDetailPage"));
const JobsPage = lazy(() => import("./pages/JobsPage"));
const LandingPage = lazy(() => import("./pages/LandingPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const ResumeEditorPage = lazy(() => import("./pages/ResumeEditorPage"));
const SavedPage = lazy(() => import("./pages/SavedPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
const SignupPage = lazy(() => import("./pages/SignupPage"));
const UploadPage = lazy(() => import("./pages/UploadPage"));

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Suspense fallback={<LoadingMessage label="Loading page…" />}>
          <Routes>
            <Route element={<PublicOnlyRoute />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />
            </Route>

            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/" element={<LandingPage />} />
                <Route path="/jobs" element={<JobsPage />} />
                <Route path="/jobs/:id" element={<JobDetailPage />} />
                <Route path="/saved" element={<SavedPage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/upload" element={<UploadPage />} />
                <Route path="/documents" element={<DocumentsPage />} />
                <Route path="/documents/:id/edit" element={<ResumeEditorPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="/analyze" element={<AnalyzePage />} />
                <Route path="/analyses/:id" element={<AnalysisDetailPage />} />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
