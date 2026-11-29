import '@testing-library/jest-dom/vitest'
import { afterEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'

afterEach(cleanup)

// jsdom has no layout engine; the editor's observer only sizes its textarea.
vi.stubGlobal('ResizeObserver', class {
  observe() {}
  disconnect() {}
})
