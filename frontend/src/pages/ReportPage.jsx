import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import jsPDF from 'jspdf'
import Layout from '../components/Layout'
import LoadingSpinner from '../components/LoadingSpinner'
import { getConsultation, getReport, resumeConsultation } from '../services/api'

export default function ReportPage() {
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const threadId = sessionStorage.getItem('threadId')

  useEffect(() => {
    if (!threadId) {
      navigate('/')
      return
    }
    loadReport()
  }, [threadId, navigate])

  const loadReport = async () => {
    try {
      const statusRes = await getConsultation(threadId)
      const status = statusRes.data

      if (status.awaiting === 'patient_answer') {
        navigate('/questions')
        return
      }
      if (status.awaiting === 'physician_review') {
        navigate('/physician-review')
        return
      }

      if (!status.final_report && status.awaiting !== 'completed') {
        setGenerating(true)
        if (status.awaiting === 'physician_review' || status.diagnostic_summary) {
          navigate('/physician-review')
          return
        }
      }

      try {
        const { data } = await getReport(threadId)
        setReport(data)
      } catch {
        if (status.final_report) {
          setReport({
            patient_case: status.patient_case,
            patient_answers: status.patient_answers,
            diagnostic_summary: status.diagnostic_summary,
            interim_care: status.interim_care,
            physician_treatment: status.physician_treatment,
            physician_conduct: status.physician_conduct,
            final_report: status.final_report,
            legal_notice: 'Ce système ne remplace pas une consultation médicale.',
          })
        } else {
          setError('Le rapport final n\'est pas encore disponible.')
        }
      }
    } catch (err) {
      setError('Impossible de charger le rapport.')
    } finally {
      setLoading(false)
      setGenerating(false)
    }
  }

  const handleDownloadPDF = () => {
    if (!report) return
    const doc = new jsPDF()
    const lineHeight = 7
    let y = 15
    const margin = 15
    const pageWidth = doc.internal.pageSize.getWidth() - margin * 2

    const addSection = (title, content) => {
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(11)
      if (y > 270) { doc.addPage(); y = 15 }
      doc.text(title, margin, y)
      y += lineHeight
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(9)
      const lines = doc.splitTextToSize(content || 'N/A', pageWidth)
      lines.forEach((line) => {
        if (y > 280) { doc.addPage(); y = 15 }
        doc.text(line, margin, y)
        y += lineHeight - 1
      })
      y += 4
    }

    doc.setFontSize(14)
    doc.setFont('helvetica', 'bold')
    doc.text('Rapport de Consultation Médicale', margin, y)
    y += 12

    addSection('INFORMATIONS PATIENT', report.patient_case)

    const answersText = (report.patient_answers || [])
      .map((a, i) => `${i + 1}. ${a.question}\n   Réponse : ${a.answer}`)
      .join('\n\n')
    addSection('RÉPONSES PATIENT', answersText)
    addSection('SYNTHÈSE CLINIQUE PRÉLIMINAIRE', report.diagnostic_summary)
    addSection('RECOMMANDATION INTERMÉDIAIRE', report.interim_care)
    addSection('REVUE DU MÉDECIN', `Traitement : ${report.physician_treatment}\nConduite : ${report.physician_conduct}`)
    addSection('RAPPORT FINAL', report.final_report)
    addSection('MENTION LÉGALE', report.legal_notice || 'Ce système ne remplace pas une consultation médicale.')

    doc.save(`rapport-consultation-${threadId.slice(0, 8)}.pdf`)
  }

  const handleNewConsultation = () => {
    sessionStorage.clear()
    navigate('/')
  }

  if (loading || generating) {
    return (
      <Layout title="Rapport final">
        <LoadingSpinner message="Génération du rapport final..." />
      </Layout>
    )
  }

  if (error || !report) {
    return (
      <Layout title="Rapport final">
        <p className="text-red-600">{error || 'Rapport non disponible.'}</p>
        <button
          onClick={handleNewConsultation}
          className="mt-4 text-medical-600 hover:underline"
        >
          Nouvelle consultation
        </button>
      </Layout>
    )
  }

  return (
    <Layout title="Rapport final" subtitle="Consultation terminée — rapport structuré">
      <div className="space-y-5 text-sm">
        <Section title="Informations patient" content={report.patient_case} />

        <section>
          <h3 className="font-semibold text-slate-700 mb-2">Réponses patient</h3>
          <div className="space-y-3">
            {(report.patient_answers || []).map((a, i) => (
              <div key={i} className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                <p className="font-medium text-slate-700">{i + 1}. {a.question}</p>
                <p className="text-slate-600 mt-1">{a.answer}</p>
              </div>
            ))}
          </div>
        </section>

        <Section title="Synthèse clinique préliminaire" content={report.diagnostic_summary} />
        <Section title="Recommandation intermédiaire" content={report.interim_care} />
        <Section
          title="Revue du médecin"
          content={`Traitement proposé : ${report.physician_treatment}\nConduite à tenir : ${report.physician_conduct}`}
        />
        <Section title="Rapport final" content={report.final_report} />

        <div className="bg-amber-50 border border-amber-300 rounded-lg p-4 text-amber-800 font-medium text-center">
          {report.legal_notice || 'Ce système ne remplace pas une consultation médicale.'}
        </div>

        <div className="flex gap-3 pt-2">
          <button
            onClick={handleDownloadPDF}
            className="flex-1 bg-medical-600 hover:bg-medical-700 text-white font-medium py-3 px-6 rounded-lg transition-colors"
          >
            Télécharger PDF
          </button>
          <button
            onClick={handleNewConsultation}
            className="flex-1 bg-slate-600 hover:bg-slate-700 text-white font-medium py-3 px-6 rounded-lg transition-colors"
          >
            Nouvelle consultation
          </button>
        </div>
      </div>
    </Layout>
  )
}

function Section({ title, content }) {
  return (
    <section>
      <h3 className="font-semibold text-slate-700 mb-2">{title}</h3>
      <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 text-slate-600 whitespace-pre-wrap">
        {content || 'N/A'}
      </div>
    </section>
  )
}
