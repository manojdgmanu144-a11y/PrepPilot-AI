import { createBrowserRouter } from 'react-router-dom'
import AppLayout from './components/layout/AppLayout.jsx'
import LandingPage from './pages/LandingPage.jsx'
import DashboardPage from './pages/dashboard/DashboardPage.jsx'
import ProfileSetupPage from './pages/auth/ProfileSetupPage.jsx'
import ResumeUploadPage from './pages/resume/ResumeUploadPage.jsx'
import InterviewPrepPage from './pages/preparation/InterviewPrepPage.jsx'
import KnowledgeBasePage from './pages/analysis/KnowledgeBasePage.jsx'
import MockInterviewPage from './pages/interview/MockInterviewPage.jsx'
import ResultsPage from './pages/interview/ResultsPage.jsx'
import SkillGapPage from './pages/analysis/SkillGapPage.jsx'
import RoadmapPage from './pages/roadmap/RoadmapPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '/setup',
    element: <ProfileSetupPage />,
  },
  {
    element: <AppLayout />,
    children: [
      { path: '/dashboard',          element: <DashboardPage /> },
      { path: '/resume',             element: <ResumeUploadPage /> },
      { path: '/preparation',        element: <InterviewPrepPage /> },
      { path: '/knowledge',          element: <KnowledgeBasePage /> },
      { path: '/interview',          element: <MockInterviewPage /> },
      { path: '/results/:sessionId', element: <ResultsPage /> },
      { path: '/skills',             element: <SkillGapPage /> },
      { path: '/roadmap',            element: <RoadmapPage /> },
    ],
  },
  {
    path: '*',
    element: <NotFoundPage />,
  },
])
