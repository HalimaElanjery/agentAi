import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import LoadingSpinner from '../components/LoadingSpinner'
import { startConsultation, startSession } from '../services/api'

export default function NewConsultationPage() {
  const [patientCase, setPatientCase] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleStart = async () => {
    if (!patientCase.trim()) {
      setError('Veuillez décrire le problème du patient.')
      return
    }
    setLoading(true)
    setError('')
    try {
      await startSession()
      const { data } = await startConsultation(patientCase.trim())
      sessionStorage.setItem('patientCase', patientCase.trim())
      sessionStorage.setItem('threadId', data.thread_id)
      sessionStorage.setItem('consultationId', data.consultation_id)
      navigate('/questions')
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du démarrage de la consultation.')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <Layout title="Nouvelle consultation">
        <LoadingSpinner message="Initialisation de la consultation..." />
      </Layout>
    )
  }

  return (
    <Layout
      title="Nouvelle consultation"
      subtitle="Décrivez le problème du patient pour démarrer l'évaluation préliminaire."
    >
      <div className="space-y-4">
        <label className="block">
          <span className="text-sm font-medium text-slate-700">
            Description du problème du patient
          </span>
          <textarea
            className="mt-2 w-full rounded-lg border border-slate-300 px-4 py-3 focus:ring-2 focus:ring-medical-500 focus:border-medical-500 outline-none resize-none"
            rows={5}
            value={patientCase}
            onChange={(e) => setPatientCase(e.target.value)}
            placeholder="Ex : Toux sèche depuis 3 jours, légère fièvre, fatigue..."
          />
        </label>

        {error && (
          <p className="text-red-600 text-sm bg-red-50 px-3 py-2 rounded-lg">{error}</p>
        )}

        <button
          onClick={handleStart}
          className="w-full bg-medical-600 hover:bg-medical-700 text-white font-medium py-3 px-6 rounded-lg transition-colors"
        >
          Commencer
        </button>
      </div>
    </Layout>
  )
}
