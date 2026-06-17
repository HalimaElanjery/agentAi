export default function Layout({ children, title, subtitle }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-medical-50">
      <header className="bg-white border-b border-slate-200 shadow-sm">
        <div className="max-w-3xl mx-auto px-4 py-4">
          <h1 className="text-xl font-bold text-medical-800">
            Système Multi-Agents Médical
          </h1>
          <p className="text-xs text-amber-700 mt-1">
            ⚠️ Outil académique — Ce système ne remplace pas une consultation médicale.
          </p>
        </div>
      </header>
      <main className="max-w-3xl mx-auto px-4 py-8">
        {title && (
          <div className="mb-6">
            <h2 className="text-2xl font-semibold text-slate-800">{title}</h2>
            {subtitle && <p className="text-slate-500 mt-1">{subtitle}</p>}
          </div>
        )}
        <div className="bg-white rounded-xl shadow-md border border-slate-100 p-6">
          {children}
        </div>
      </main>
    </div>
  )
}
