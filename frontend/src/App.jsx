import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import NewConsultationPage from './pages/NewConsultationPage'
import QuestionsPage from './pages/QuestionsPage'
import PhysicianReviewPage from './pages/PhysicianReviewPage'
import ReportPage from './pages/ReportPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<NewConsultationPage />} />
        <Route path="/questions" element={<QuestionsPage />} />
        <Route path="/physician-review" element={<PhysicianReviewPage />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
