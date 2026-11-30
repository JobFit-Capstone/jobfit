export const SLOW_SERVER_MESSAGE = 'Waking up the server, this can take a minute…'

interface ErrorMessageProps {
  message: string
  onRetry?: () => void
}

export function ErrorMessage({ message, onRetry }: ErrorMessageProps) {
  return (
    <div role="alert" className="rounded-[20px] border border-red-200 bg-red-50 px-5 py-4 text-red-800">
      <p>{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 inline-flex min-h-10 items-center rounded-full border-[1.5px] border-red-300 bg-white px-4 text-sm font-bold hover:bg-red-100"
        >
          Try again
        </button>
      )}
    </div>
  )
}
