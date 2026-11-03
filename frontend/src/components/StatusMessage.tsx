export const SLOW_SERVER_MESSAGE = 'Waking up the server, this can take a minute…'

interface LoadingMessageProps {
  label?: string
  slow?: boolean
}

export function LoadingMessage({ label = 'Loading…', slow = false }: LoadingMessageProps) {
  return (
    <div role="status" className="flex flex-col items-center gap-3 py-12 text-gray-500">
      <span className="h-6 w-6 animate-spin rounded-full border-2 border-gray-300 border-t-gray-700" />
      <p>{label}</p>
      {slow && <p className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
    </div>
  )
}

interface ErrorMessageProps {
  message: string
  onRetry?: () => void
}

export function ErrorMessage({ message, onRetry }: ErrorMessageProps) {
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-800">
      <p>{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 rounded-md border border-red-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-red-100"
        >
          Try again
        </button>
      )}
    </div>
  )
}
