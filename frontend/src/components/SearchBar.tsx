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
    <form onSubmit={handleSubmit} role="search" className="w-full sm:w-[440px]">
      <label htmlFor="job-search" className="sr-only">Search jobs</label>
      <div className="flex h-[52px] items-center gap-2 rounded-full border border-line bg-white pr-1.5 pl-4 focus-within:border-navy focus-within:ring-2 focus-within:ring-navy/15">
        <Search className="size-[18px] shrink-0 text-muted" aria-hidden="true" />
        <input
          id="job-search"
          className="min-w-0 flex-1 bg-transparent text-[15px] text-navy outline-none placeholder:text-muted"
          type="search"
          placeholder="Search roles, companies, skills"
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
            className="rounded-full p-1.5 text-muted hover:bg-gray-100 hover:text-navy"
          >
            <X className="size-4" aria-hidden="true" />
          </button>
        )}
        <button
          type="submit"
          disabled={disabled || query.trim().length < 2}
          className="inline-flex h-10 items-center rounded-full bg-navy px-5 text-sm font-bold text-white hover:bg-navy-deep disabled:cursor-not-allowed disabled:opacity-50"
        >
          Search
        </button>
      </div>
    </form>
  )
}
