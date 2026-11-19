// Types for the AI resume editor. Keep in sync with backend/dtos/resume_editor_dtos.py.

export type BlockKind = 'name' | 'contact' | 'section' | 'entry' | 'subentry' | 'bullet' | 'text'

export interface ResumeBlock {
  id: string
  kind: BlockKind
  text: string
  // Right-aligned detail on entry and subentry lines, such as dates.
  meta: string
}

export interface ResumeDocument {
  blocks: ResumeBlock[]
}

export interface EditorDocumentResponse {
  resume_id: string
  filename: string | null
  source: 'pdf' | 'text'
  source_page_count: number | null
  document: ResumeDocument
  ai_enabled: boolean
}

export interface DocumentEdit {
  id: string
  action: 'update' | 'insert' | 'delete' | 'move'
  block_id: string
  before: ResumeBlock | null
  block: ResumeBlock | null
  // Insert/move: placed after this block (null = top). Delete: the previous neighbour.
  after_id: string | null
  moved_ids: string[]
  from_after_id: string | null
  reason: string
}

export type EditorEvent =
  | { type: 'text'; text: string }
  | { type: 'edit'; edit: DocumentEdit }
  | { type: 'save'; filename: string | null }
  | { type: 'error'; message: string }
  | { type: 'done'; document: ResumeDocument; reply: string }

export interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
}

export interface EditorChatRequest {
  document: ResumeDocument
  message: string
  history: ChatTurn[]
  job_ids: string[]
  single_page: boolean
}
