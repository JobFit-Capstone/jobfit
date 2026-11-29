import { useState, type FormEvent } from 'react'
import { Search, X } from 'lucide-react'

interface SearchBarProps {
  onSearch: (query: string) => void
  disabled?: boolean
}

export default function SearchBar({ onSearch, disabled = false }: SearchBarProps) {
  const [query, setQuery] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onSearch(query.trim())
  }

  return (
    <form onSubmit={handleSubmit} role="search" className="w-full max-w-2xl">
      <label htmlFor="job-search" className="sr-only">Search jobs</label>
      <div className="flex items-center gap-2 rounded-lg border border-gray-300 bg-white p-2 shadow-sm focus-within:border-gray-500">
        <Search className="ml-1 size-5 shrink-0 text-gray-400" aria-hidden="true" />
        <input
          id="job-search"
          className="min-w-0 flex-1 bg-transparent text-sm text-gray-900 outline-none placeholder:text-gray-400"
          type="search"
          placeholder="Job title, company, or keyword"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          minLength={2}
          maxLength={100}
          disabled={disabled}
        />
        {query && (
          <button
            type="button"
            onClick={() => setQuery('')}
            aria-label="Clear search"
            className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700"
          >
            <X className="size-4" aria-hidden="true" />
          </button>
        )}
        <button
          type="submit"
          disabled={disabled || query.trim().length < 2}
          className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Search
        </button>
      </div>
    </form>
  )
}
