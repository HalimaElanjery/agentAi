import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import LoadingSpinner from '../components/LoadingSpinner'
import { getConsultation, resumeConsultation } from '../services/api'

export default function PhysicianReviewPage() {
  const [summary, setSummary] = useState('')
  const [interimCare, setInterimCare] = useState('')
  const [treatment, setTreatment] = useState('')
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
      if (data.awaiting === 'completed' || data.final_report) {
        navigate('/report')
        return
      }
      if (data.awaiting === 'patient_answer') {
        navigate('/questions')
        return
      }
      setSummary(data.diagnostic_summary || '')
      setInterimCare(data.interim_care || '')
    } catch (err) {
      setError('Impossible de charger la revue médecin.')
    } finally {
      setLoading(false)
    }
  }

  const handleValidate = async () => {
    if (!treatment.trim()) {
      setError('Veuillez saisir le traitement proposé.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const { data } = await resumeConsultation({
        thread_id: threadId,
        physician_treatment: treatment.trim(),
        physician_conduct: treatment.trim(),
      })

      if (data.awaiting === 'completed' || data.final_report) {
        navigate('/report')
      } else {
        await loadStatus()
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de la validation.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <Layout title="Revue médecin">
        <LoadingSpinner message="Chargement de la synthèse..." />
      </Layout>
    )
  }

  return (
    <Layout
      title="Revue médecin"
      subtitle="Validation humaine obligatoire avant génération du rapport final."
    >
      <div className="space-y-5">
        <section>
          <h3 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-2">
            Synthèse clinique préliminaire
          </h3>
          <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 text-slate-700 whitespace-pre-wrap">
            {summary || 'Non disponible'}
          </div>
        </section>

        <section>
          <h3 className="text-sm font-semibold text-slate-600 uppercase tracking-wide mb-2">
            Recommandation intermédiaire
          </h3>
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 text-slate-700 whitespace-pre-wrap">
            {interimCare || 'Non disponible'}
          </div>
        </section>

        <label className="block">
          <span className="text-sm font-medium text-slate-700">Traitement proposé</span>
          <textarea
            className="mt-2 w-full rounded-lg border border-slate-300 px-4 py-3 focus:ring-2 focus:ring-medical-500 focus:border-medical-500 outline-none resize-none"
            rows={4}
            value={treatment}
            onChange={(e) => setTreatment(e.target.value)}
            placeholder="Saisir le traitement proposé et la conduite à tenir..."
            disabled={submitting}
          />
        </label>

        {error && (
          <p className="text-red-600 text-sm bg-red-50 px-3 py-2 rounded-lg">{error}</p>
        )}

        <button
          onClick={handleValidate}
          disabled={submitting}
          className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-medium py-3 px-6 rounded-lg transition-colors"
        >
          {submitting ? 'Validation...' : 'Valider'}
        </button>
      </div>
    </Layout>
  )
}
