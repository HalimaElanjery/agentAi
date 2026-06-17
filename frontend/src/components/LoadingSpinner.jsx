export default function LoadingSpinner({ message = 'Chargement...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12">
      <div className="animate-spin rounded-full h-10 w-10 border-4 border-medical-500 border-t-transparent" />
      <p className="mt-4 text-slate-500">{message}</p>
    </div>
  )
}
