import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import LoadingSpinner from '../components/LoadingSpinner'
import ProgressBar from '../components/ProgressBar'
import { getConsultation, resumeConsultation } from '../services/api'

const TOTAL_QUESTIONS = 5

export default function QuestionsPage() {
  const [currentQuestion, setCurrentQuestion] = useState('')
  const [questionCount, setQuestionCount] = useState(0)
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const threadId = sessionStorage.getItem('threadId')

  useEffect(() => {
    if (!threadId) {
      navigate('/')
      return
    }
    loadStatus()
  }, [threadId, navigate])

  const loadStatus = async () => {
    try {
      const { data } = await getConsultation(threadId)
      if (data.awaiting === 'physician_review' || data.diagnostic_summary) {
        navigate('/physician-review')
        return
      }
      if (data.awaiting === 'completed') {
        navigate('/report')
        return
      }
      setCurrentQuestion(data.current_question || '')
      setQuestionCount(data.question_count || 0)
    } catch (err) {
      setError('Impossible de charger la consultation.')
    } finally {
      setLoading(false)
    }
  }

  const handleNext = async () => {
    if (!answer.trim()) {
      setError('Veuillez saisir une réponse.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const { data } = await resumeConsultation({
        thread_id: threadId,
        patient_answer: answer.trim(),
      })

      if (data.awaiting === 'physician_review' || data.diagnostic_summary) {
        navigate('/physician-review')
        return
      }
      if (data.awaiting === 'completed') {
        navigate('/report')
        return
      }

      setCurrentQuestion(data.current_question || '')
      setQuestionCount(data.question_count || 0)
      setAnswer('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de l\'envoi de la réponse.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <Layout title="Questions / Réponses">
        <LoadingSpinner message="Chargement de la question..." />
      </Layout>
    )
  }

  const displayIndex = Math.min(questionCount + 1, TOTAL_QUESTIONS)

  return (
    <Layout
      title="Questions / Réponses"
      subtitle="Répondez aux questions cliniques pour affiner l'évaluation."
    >
      <ProgressBar current={displayIndex} total={TOTAL_QUESTIONS} />

      <div className="space-y-4">
        <div className="bg-medical-50 border border-medical-100 rounded-lg p-4">
          <p className="text-xs font-medium text-medical-700 uppercase tracking-wide mb-1">
            Question actuelle — {displayIndex}/{TOTAL_QUESTIONS}
          </p>
          <p className="text-slate-800 text-lg">{currentQuestion || 'Chargement...'}</p>
        </div>

        <label className="block">
          <span className="text-sm font-medium text-slate-700">Votre réponse</span>
          <textarea
            className="mt-2 w-full rounded-lg border border-slate-300 px-4 py-3 focus:ring-2 focus:ring-medical-500 focus:border-medical-500 outline-none resize-none"
            rows={4}
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            placeholder="Décrivez votre réponse..."
            disabled={submitting}
          />
        </label>

        {error && (
          <p className="text-red-600 text-sm bg-red-50 px-3 py-2 rounded-lg">{error}</p>
        )}

        <button
          onClick={handleNext}
          disabled={submitting}
          className="w-full bg-medical-600 hover:bg-medical-700 disabled:opacity-50 text-white font-medium py-3 px-6 rounded-lg transition-colors"
        >
          {submitting ? 'Envoi...' : 'Suivant'}
        </button>
      </div>
    </Layout>
  )
}
