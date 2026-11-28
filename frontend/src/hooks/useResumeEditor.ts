import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { renderResumePdf, streamEditorChat, uploadResume } from '../services/api'
import { storeResumePdf } from '../services/resumeStorage'
import type { JobOut } from '../types/api'
import type { AgentQuestion, ChatTurn, DocumentEdit, EditorDocumentResponse, ResumeBlock } from '../types/editor'
import { emptyTracking, trackEdit, type TrackedDocument } from '../utils/resumeDocument'
import { errorMessage } from '../utils/validation'

export const CLEANUP_PROMPT =
  'Clean up my resume: fix spelling and grammar, make formatting consistent (dates, capitalization, ' +
  'punctuation), tighten wordy bullets and start them with strong action verbs, and fix layout problems ' +
  'like dates in the wrong place or sections in an unusual order. Keep every fact the same.'

const MAX_TARGET_JOBS = 3
const HISTORY_TURNS = 20
const MAX_TURN_CHARS = 8000

export interface EditSummary {
  id: string
  blockId: string
  action: DocumentEdit['action']
  reason: string
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'notice'
  content: string
  // Not sent to the AI as conversation history.
  local?: boolean
  jobs?: { id: string; label: string }[]
  edits?: EditSummary[]
  status?: 'streaming' | 'done' | 'stopped' | 'error'
  error?: string
  undone?: boolean
  tone?: 'success' | 'error'
  link?: { to: string; label: string }
  // Questions the AI asked, and the user's answers once sent ('' = skipped).
  questions?: AgentQuestion[]
  answers?: string[]
}

// "save resume", "/save", or "save resume as Acme SWE".
const SAVE_COMMAND = /^\/?save(?:\s+(?:my\s+|the\s+)?resume)?(?:\s+as\s+["“']?(.+?)["”']?)?[.!]?$/i

export function parseSaveCommand(text: string): { filename: string | null } | null {
  const match = SAVE_COMMAND.exec(text.trim())
  return match ? { filename: match[1]?.trim() || null } : null
}

// The user's answers, sent as their next message. The questions are repeated so
// the reply stands on its own in the conversation.
export function formatAnswers(questions: AgentQuestion[], answers: string[]): string {
  return ['Answers to your questions:', ...questions.map((question, index) =>
    `${index + 1}. ${question.question}\n${answers[index]?.trim() || '(skipped)'}`)].join('\n')
}

function describeQuestions(questions: AgentQuestion[]): string {
  return questions.map((question, index) => `${index + 1}. ${question.question}` +
    (question.options.length ? ` (options: ${question.options.join(' / ')})` : '')).join(' ')
}

export function jobLabel(job: JobOut): string {
  return job.company_name ? `${job.title} · ${job.company_name}` : job.title
}

export const MAX_FILENAME_LENGTH = 100

// A file name without its extension, minus characters file systems reject.
export function cleanFilename(name: string): string {
  return name.replace(/[\\/:*?"<>|]+/g, ' ').replace(/\s+/g, ' ').replace(/\.pdf$/i, '').trim()
    .slice(0, MAX_FILENAME_LENGTH)
}

function historyFrom(messages: ChatMessage[]): ChatTurn[] {
  return messages
    .filter((message) => !message.local && message.role !== 'notice' && message.status !== 'streaming')
    .map((message): ChatTurn => {
      if (message.role === 'user') return { role: 'user', content: message.content.slice(0, MAX_TURN_CHARS) }
      const edits = message.edits?.length
        ? `\n\n[Edits you made: ${message.edits.map((edit) => `${edit.reason} (${edit.blockId})`).join('; ')}]`
        : ''
      const undone = message.undone ? '\n[The user undid these edits.]' : ''
      const asked = message.questions?.length ? `\n\n[You asked the user: ${describeQuestions(message.questions)}]` : ''
      const content = `${message.content.trim()}${edits}${undone}${asked}`.trim() || '(No reply)'
      return { role: 'assistant', content: content.slice(0, MAX_TURN_CHARS) }
    })
    .slice(-HISTORY_TURNS)
}

interface Options {
  resumeId: string
  opened: EditorDocumentResponse
  targetJob?: JobOut
  singlePage: boolean
}

export function useResumeEditor({ resumeId, opened, targetJob, singlePage }: Options) {
  const [tracked, setTracked] = useState<TrackedDocument>(() => emptyTracking(opened.document.blocks))
  const [messages, setMessages] = useState<ChatMessage[]>(() => [{
    id: 'welcome',
    role: 'assistant',
    local: true,
    status: 'done',
    content: opened.ai_enabled
      ? `Your resume is loaded${opened.source === 'text' ? ' from its saved text, so some formatting may need cleanup' : ''}. ` +
        (targetJob
          ? `You can tailor it for ${jobLabel(targetJob)} with the suggestion below, `
          : 'Send the cleanup request below, or type @ to tailor it to one of your saved jobs, ') +
        'and say "save resume" when you\'re happy with it.'
      : 'AI editing isn\'t set up on this server, so the chat is unavailable. You can still preview, download, and save the resume.',
  }])
  const [targetJobs, setTargetJobs] = useState<JobOut[]>(() => targetJob ? [targetJob] : [])
  const [streaming, setStreaming] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [savedJson, setSavedJson] = useState(() => JSON.stringify(opened.document.blocks))
  const [lastEdit, setLastEdit] = useState<{ blockId: string; at: number } | null>(null)

  const trackedRef = useRef(tracked)
  const messagesRef = useRef(messages)
  useLayoutEffect(() => {
    trackedRef.current = tracked
    messagesRef.current = messages
  })
  const abortRef = useRef<AbortController | null>(null)
  const savingRef = useRef(false)
  // The document before each AI turn, keyed by the turn's message id.
  const snapshots = useRef(new Map<string, TrackedDocument>())

  const dirty = JSON.stringify(tracked.blocks) !== savedJson

  useEffect(() => {
    if (!dirty) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])

  // Stop a running request when leaving the page.
  useEffect(() => () => abortRef.current?.abort(), [])

  const patchMessage = useCallback((id: string, patch: (message: ChatMessage) => Partial<ChatMessage>) => {
    setMessages((current) => current.map((message) => (message.id === id ? { ...message, ...patch(message) } : message)))
  }, [])

  const notify = useCallback((notice: Omit<ChatMessage, 'id' | 'role' | 'local'>) => {
    setMessages((current) => [...current, { id: crypto.randomUUID(), role: 'notice', local: true, ...notice }])
  }, [])

  // Until the user names the file, it follows the original name and the tagged job.
  const [customFilename, setCustomFilename] = useState<string | null>(null)
  // Editing a copy that's already "(edited)" shouldn't produce "(edited) (edited)".
  const originalBase = cleanFilename(opened.filename ?? '').replace(/\s*\(edited\)$/i, '') || 'Resume'
  const firstJob = targetJobs[0]
  const autoFilename = cleanFilename(firstJob
    ? `${originalBase} - ${firstJob.company_name || firstJob.title}` : `${originalBase} (edited)`)
  const filename = customFilename ?? autoFilename

  // Called when the name field loses focus; an empty name goes back to automatic.
  const commitFilename = useCallback(() => {
    setCustomFilename((current) => (current === null ? null : cleanFilename(current) || null))
  }, [])

  const save = useCallback(async (requestedName?: string | null, blocks?: ResumeBlock[]) => {
    if (savingRef.current) return
    savingRef.current = true
    setSaving(true)
    setSaveError(null)
    const content = blocks ?? trackedRef.current.blocks
    // A name from "save resume as …" or the AI also becomes the field's value.
    const requested = requestedName ? cleanFilename(requestedName) : ''
    if (requested) setCustomFilename(requested)
    const name = `${requested || cleanFilename(filename) || autoFilename}.pdf`
    try {
      const pdf = await renderResumePdf(resumeId, { blocks: content }, singlePage)
      const file = new File([pdf], name, { type: 'application/pdf' })
      const uploaded = await uploadResume(file, () => {})
      setSavedJson(JSON.stringify(content))
      try {
        await storeResumePdf(uploaded.resume_id, file)
        notify({ tone: 'success', content: `Saved "${name}" to your documents.`, link: { to: '/documents', label: 'View in Documents' } })
      } catch {
        notify({ tone: 'error', content: `Saved "${name}", but its PDF couldn't be stored for preview. Download it from here to keep a copy.` })
      }
    } catch (error) {
      const message = `Couldn't save the resume: ${errorMessage(error)}`
      setSaveError(message)
      notify({ tone: 'error', content: message })
    } finally {
      savingRef.current = false
      setSaving(false)
    }
  }, [autoFilename, filename, notify, resumeId, singlePage])

  const send = useCallback(async (raw: string) => {
    const text = raw.trim()
    if (!text || abortRef.current) return

    const command = parseSaveCommand(text)
    if (command) {
      setMessages((current) => [...current, { id: crypto.randomUUID(), role: 'user', content: text, local: true }])
      await save(command.filename)
      return
    }
    if (!opened.ai_enabled) {
      notify({ tone: 'error', content: 'AI editing isn\'t available on this server. Type "save resume" to save.' })
      return
    }

    const history = historyFrom(messagesRef.current)
    const jobs = targetJobs.map((job) => ({ id: job.id, label: jobLabel(job) }))
    const turnId = crypto.randomUUID()
    snapshots.current.set(turnId, trackedRef.current)
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: 'user', content: text, jobs },
      { id: turnId, role: 'assistant', content: '', edits: [], status: 'streaming' },
    ])

    const controller = new AbortController()
    abortRef.current = controller
    setStreaming(true)
    // Filled in by stream events: the final document, and a save the AI asked for.
    const outcome: { blocks: ResumeBlock[] | null; save: { filename: string | null } | null } = {
      blocks: null, save: null,
    }
    try {
      await streamEditorChat(resumeId, {
        document: { blocks: trackedRef.current.blocks },
        message: text,
        history,
        job_ids: targetJobs.map((job) => job.id),
        single_page: singlePage,
      }, (event) => {
        switch (event.type) {
          case 'text':
            patchMessage(turnId, (message) => ({ content: message.content + event.text }))
            break
          case 'edit':
            setTracked((current) => trackEdit(current, event.edit, 'ai'))
            setLastEdit({ blockId: event.edit.block_id, at: Date.now() })
            patchMessage(turnId, (message) => ({
              edits: [...(message.edits ?? []), {
                id: event.edit.id, blockId: event.edit.block_id, action: event.edit.action, reason: event.edit.reason,
              }],
            }))
            break
          case 'error':
            patchMessage(turnId, () => ({ error: event.message }))
            break
          case 'save':
            outcome.save = { filename: event.filename }
            break
          case 'questions':
            patchMessage(turnId, () => ({ questions: event.questions }))
            break
          case 'done':
            outcome.blocks = event.document.blocks
            // The server's copy is authoritative; it matches the edits already shown.
            setTracked((current) => ({ ...current, blocks: event.document.blocks }))
            break
        }
      }, controller.signal)
      patchMessage(turnId, (message) => outcome.blocks
        ? { status: message.error ? 'error' : 'done' }
        : { status: 'error', error: message.error ?? 'The connection closed before the editor finished. Please try again.' })
    } catch (error) {
      patchMessage(turnId, () => controller.signal.aborted
        ? { status: 'stopped' }
        : { status: 'error', error: errorMessage(error) })
    } finally {
      abortRef.current = null
      setStreaming(false)
    }
    if (outcome.save && outcome.blocks) await save(outcome.save.filename, outcome.blocks)
  }, [notify, opened.ai_enabled, patchMessage, resumeId, save, singlePage, targetJobs])

  const stop = useCallback(() => abortRef.current?.abort(), [])

  // Questions stay answerable until the user sends something else.
  const lastUserIndex = messages.map((message) => message.role).lastIndexOf('user')
  const pendingQuestionsId = streaming ? null : messages.find((message, index) =>
    index > lastUserIndex && message.questions?.length && !message.answers)?.id ?? null

  const answer = useCallback(async (turnId: string, answers: string[]) => {
    const message = messagesRef.current.find((item) => item.id === turnId)
    if (!message?.questions || message.answers || abortRef.current) return
    patchMessage(turnId, () => ({ answers }))
    await send(formatAnswers(message.questions, answers))
  }, [patchMessage, send])

  // Only the latest AI turn can be undone, since later turns build on it.
  const undoableTurnId = streaming ? null
    : [...messages].reverse().find((message) => message.role === 'assistant' && !message.local)?.id ?? null

  const undoTurn = useCallback((turnId: string) => {
    const snapshot = snapshots.current.get(turnId)
    if (!snapshot || abortRef.current) return
    setTracked(snapshot)
    snapshots.current.delete(turnId)
    patchMessage(turnId, () => ({ undone: true }))
  }, [patchMessage])

  const addTargetJob = useCallback((job: JobOut) => {
    setTargetJobs((current) => current.some((item) => item.id === job.id) || current.length >= MAX_TARGET_JOBS
      ? current : [...current, job])
  }, [])
  const removeTargetJob = useCallback((jobId: string) => {
    setTargetJobs((current) => current.filter((job) => job.id !== jobId))
  }, [])

  return {
    tracked,
    setTracked,
    messages,
    send,
    stop,
    streaming,
    save,
    saving,
    saveError,
    dirty,
    // The file name shown and used for saving and downloading, without ".pdf".
    filename,
    setFilename: setCustomFilename,
    commitFilename,
    pdfName: `${cleanFilename(filename) || autoFilename}.pdf`,
    lastEdit,
    undoableTurnId,
    undoTurn,
    pendingQuestionsId,
    answer,
    targetJobs,
    addTargetJob,
    removeTargetJob,
    maxTargetJobs: MAX_TARGET_JOBS,
  }
}
