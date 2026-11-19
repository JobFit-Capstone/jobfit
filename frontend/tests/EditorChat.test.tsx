import { act, render, renderHook, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import EditorChat from '../src/components/editor/EditorChat'
import { CLEANUP_PROMPT, useResumeEditor } from '../src/hooks/useResumeEditor'
import { streamEditorChat } from '../src/services/api'
import type { JobOut } from '../src/types/api'
import type { EditorDocumentResponse } from '../src/types/editor'

vi.mock('../src/services/api', () => ({
  renderResumePdf: vi.fn(), streamEditorChat: vi.fn().mockResolvedValue(undefined), uploadResume: vi.fn(),
}))
vi.mock('../src/services/resumeStorage', () => ({ storeResumePdf: vi.fn() }))

const target = { id: 'job-1', title: 'Full Stack Engineer', company_name: 'Figma' } as JobOut
const opened: EditorDocumentResponse = {
  resume_id: 'resume-1', filename: 'Resume.pdf', source: 'text', source_page_count: null,
  document: { blocks: [{ id: 'bullet-1', kind: 'bullet', text: 'Built Python services.', meta: '' }] },
  ai_enabled: true,
}

function props(overrides = {}) {
  return {
    messages: [], aiEnabled: true, streaming: false, saving: false, savedJobs: [target],
    targetJobs: [] as JobOut[], maxTargetJobs: 3, undoableTurnId: null,
    onSend: vi.fn(), onStop: vi.fn(), onAddJob: vi.fn(), onRemoveJob: vi.fn(),
    onUndo: vi.fn(), onFocusBlock: vi.fn(), ...overrides,
  }
}

function mount(overrides = {}) {
  const callbacks = props(overrides)
  const view = render(<MemoryRouter><EditorChat {...callbacks} /></MemoryRouter>)
  return { ...view, callbacks }
}

describe('resume editor user flow', () => {
  it('prefills an analysis suggestion without automatically sending or overwriting it', () => {
    const view = mount({ targetJobs: [target], initialPrompt: 'Add an outcome to my API bullet; ask me for the result first.' })
    expect(screen.getByRole('combobox')).toHaveValue('Add an outcome to my API bullet; ask me for the result first.')
    expect(view.callbacks.onSend).not.toHaveBeenCalled()
  })
  it('opens with tailoring and job context when launched from a posting', () => {
    mount({ targetJobs: [target] })
    const input = screen.getByRole('combobox', { name: 'Message the AI editor' }) as HTMLTextAreaElement
    expect(input.value).toMatch(/^Tailor my resume/)
    expect(input.value).toContain("don't invent skills, experience, or metrics")
    expect(screen.getByText(/Full Stack Engineer.*Figma/)).toBeInTheDocument()
  })

  it('offers cleanup without a target and can explicitly choose cleanup with a target', async () => {
    const user = userEvent.setup()
    const view = mount()
    expect(screen.getByRole('combobox')).toHaveValue(CLEANUP_PROMPT)
    view.unmount()
    const targeted = mount({ targetJobs: [target] })
    await user.click(screen.getByRole('button', { name: 'General cleanup' }))
    await user.click(screen.getByRole('button', { name: 'Send' }))
    expect(targeted.callbacks.onSend).toHaveBeenCalledWith(CLEANUP_PROMPT)
    expect(screen.getByRole('button', { name: /Stop tailoring for/ })).toBeInTheDocument()
  })

  it('does not overwrite a typed instruction on a parent rerender', async () => {
    const user = userEvent.setup()
    const view = mount({ targetJobs: [target] })
    const input = screen.getByRole('combobox')
    await user.clear(input)
    await user.type(input, 'Review my API project without editing it.')
    view.rerender(<MemoryRouter><EditorChat {...view.callbacks} messages={[]} /></MemoryRouter>)
    expect(input).toHaveValue('Review my API project without editing it.')
  })

  it('tags a saved job through the mention picker', async () => {
    const user = userEvent.setup()
    const view = mount()
    const input = screen.getByRole('combobox')
    await user.clear(input)
    await user.type(input, '@Figma')
    await user.click(await screen.findByRole('option'))
    expect(view.callbacks.onAddJob).toHaveBeenCalledWith(target)
    expect(input).toHaveValue('@Full Stack Engineer ')
  })

  it('sends the current document and selected job IDs through the editor hook', async () => {
    const { result } = renderHook(() => useResumeEditor({
      resumeId: 'resume-1', userId: 'owner-1', opened, targetJob: target, singlePage: true,
    }))
    await act(async () => { await result.current.send('Tailor to this job.') })
    expect(streamEditorChat).toHaveBeenCalledWith('resume-1', expect.objectContaining({
      message: 'Tailor to this job.', job_ids: ['job-1'], document: opened.document, single_page: true,
    }), expect.any(Function), expect.any(AbortSignal))
  })
})
