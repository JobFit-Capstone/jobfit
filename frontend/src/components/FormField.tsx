import type { InputHTMLAttributes } from 'react'
import { fieldLabel } from './ui'

interface FormFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  id: string
  label: string
  error?: string
  hint?: string
}

export default function FormField({ id, label, error, hint, ...inputProps }: FormFieldProps) {
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  const describedBy = error ? errorId : hint ? hintId : undefined

  return (
    <div>
      <label htmlFor={id} className={`mb-1.5 block ${fieldLabel}`}>
        {label}
      </label>
      <input
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={`h-[46px] w-full rounded-xl border-[1.5px] bg-white px-3.5 text-[15px] font-medium text-navy outline-none placeholder:text-gray-400 focus:ring-2 read-only:bg-gray-50 read-only:text-muted disabled:opacity-60 ${
          error ? 'border-red-400 focus:ring-red-200' : 'border-line focus:border-navy focus:ring-navy/15'
        }`}
        {...inputProps}
      />
      {error ? (
        <p id={errorId} className="mt-1.5 text-sm text-red-700">
          {error}
        </p>
      ) : hint && (
        <p id={hintId} className="mt-1.5 text-xs text-muted">
          {hint}
        </p>
      )}
    </div>
  )
}
