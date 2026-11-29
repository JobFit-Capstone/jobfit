import type { DocumentEdit, ResumeBlock } from '../types/editor'

export type ChangeSource = 'ai' | 'you'

export interface BlockChange {
  editId: string
  action: DocumentEdit['action']
  // Content before and after the change; null where it doesn't apply.
  before: ResumeBlock | null
  after: ResumeBlock | null
  // Move: the block the moved group followed before.
  fromAfterId: string | null
  reason: string
  source: ChangeSource
}

export interface RemovedBlock {
  block: ResumeBlock
  afterId: string | null
  change: BlockChange
}

export interface TrackedDocument {
  blocks: ResumeBlock[]
  // Every change to a block this session, oldest first, keyed by block id.
  changes: Record<string, BlockChange[]>
  // Blocks deleted by the AI, shown in place until restored or dismissed.
  removed: RemovedBlock[]
  // How many of a block's changes the user has reviewed; later ones are highlighted.
  reviewed: Record<string, number>
}

export type HighlightKind = 'added' | 'edited' | 'moved'

const SECTION_BOUNDARY = new Set(['name', 'contact', 'section'])
const ENTRY_BOUNDARY = new Set(['name', 'contact', 'section', 'entry'])

// The block at `index` and the blocks nested under it. Mirrors group_end in
// backend/libraries/resumes/document.py.
export function groupIds(blocks: ResumeBlock[], index: number): string[] {
  const kind = blocks[index].kind
  const boundary = kind === 'section' ? SECTION_BOUNDARY : kind === 'entry' ? ENTRY_BOUNDARY : null
  let end = index + 1
  if (boundary) while (end < blocks.length && !boundary.has(blocks[end].kind)) end++
  return blocks.slice(index, end).map((block) => block.id)
}

function insertAfter(blocks: ResumeBlock[], afterId: string | null, inserted: ResumeBlock[]) {
  const position = afterId === null ? 0 : blocks.findIndex((block) => block.id === afterId) + 1
  return [...blocks.slice(0, position), ...inserted, ...blocks.slice(position)]
}

export function applyEdit(blocks: ResumeBlock[], edit: DocumentEdit): ResumeBlock[] {
  switch (edit.action) {
    case 'update':
      return blocks.map((block) => (block.id === edit.block_id && edit.block ? edit.block : block))
    case 'insert':
      return edit.block ? insertAfter(blocks, edit.after_id, [edit.block]) : blocks
    case 'delete':
      return blocks.filter((block) => block.id !== edit.block_id)
    case 'move': {
      const moving = new Set(edit.moved_ids)
      const moved = blocks.filter((block) => moving.has(block.id))
      return insertAfter(blocks.filter((block) => !moving.has(block.id)), edit.after_id, moved)
    }
  }
}

export function emptyTracking(blocks: ResumeBlock[]): TrackedDocument {
  return { blocks, changes: {}, removed: [], reviewed: {} }
}

export function trackEdit(state: TrackedDocument, edit: DocumentEdit, source: ChangeSource): TrackedDocument {
  const change: BlockChange = {
    editId: edit.id,
    action: edit.action,
    before: edit.before,
    after: edit.block,
    fromAfterId: edit.from_after_id,
    reason: edit.reason,
    source,
  }
  const history = [...(state.changes[edit.block_id] ?? []), change]
  const next: TrackedDocument = {
    ...state,
    blocks: applyEdit(state.blocks, edit),
    changes: { ...state.changes, [edit.block_id]: history },
  }
  if (edit.action === 'delete' && edit.before && source === 'ai') {
    next.removed = [...state.removed, { block: edit.before, afterId: edit.after_id, change }]
  }
  // Your own changes need no review.
  if (source === 'you') next.reviewed = { ...state.reviewed, [edit.block_id]: history.length }
  return next
}

// An edit the user makes from the preview, shaped like the server's edits.
function localEdit(fields: Pick<DocumentEdit, 'action' | 'block_id' | 'reason'> & Partial<DocumentEdit>): DocumentEdit {
  return {
    id: `local-${crypto.randomUUID()}`,
    before: null, block: null, after_id: null, moved_ids: [], from_after_id: null,
    ...fields,
  }
}

function updateBlock(state: TrackedDocument, updated: ResumeBlock, reason: string): TrackedDocument {
  const current = state.blocks.find((block) => block.id === updated.id)
  if (!current) return state
  return trackEdit(state, localEdit({
    action: 'update', block_id: updated.id, before: current, block: updated, reason,
  }), 'you')
}

export function restoreVersion(state: TrackedDocument, version: ResumeBlock): TrackedDocument {
  return updateBlock(state, version, 'Restored an earlier version')
}

// A line the user rewrote by hand. It joins the block's version history.
export function editBlock(state: TrackedDocument, updated: ResumeBlock): TrackedDocument {
  const current = state.blocks.find((block) => block.id === updated.id)
  if (!current || sameContent(current, updated)) return state
  return updateBlock(state, updated, 'Edited')
}

// Undo an AI addition. Unlike AI deletions, this leaves no "removed" marker.
export function removeBlock(state: TrackedDocument, blockId: string): TrackedDocument {
  const index = state.blocks.findIndex((block) => block.id === blockId)
  if (index === -1) return state
  return trackEdit(state, localEdit({
    action: 'delete', block_id: blockId, before: state.blocks[index],
    after_id: index > 0 ? state.blocks[index - 1].id : null, reason: 'Removed the addition',
  }), 'you')
}

export function restoreRemoved(state: TrackedDocument, removed: RemovedBlock): TrackedDocument {
  const anchorExists = removed.afterId === null || state.blocks.some((block) => block.id === removed.afterId)
  const next = trackEdit(state, localEdit({
    action: 'insert', block_id: removed.block.id, block: removed.block,
    after_id: anchorExists ? removed.afterId : null, reason: 'Restored',
  }), 'you')
  return { ...next, removed: next.removed.filter((item) => item !== removed) }
}

export function dismissRemoved(state: TrackedDocument, removed: RemovedBlock): TrackedDocument {
  return { ...state, removed: state.removed.filter((item) => item !== removed) }
}

export function moveBack(state: TrackedDocument, blockId: string, fromAfterId: string | null): TrackedDocument {
  const index = state.blocks.findIndex((block) => block.id === blockId)
  if (index === -1) return state
  const movedIds = groupIds(state.blocks, index)
  const anchorExists = fromAfterId === null || state.blocks.some((block) => block.id === fromAfterId)
  if (!anchorExists || (fromAfterId !== null && movedIds.includes(fromAfterId))) return state
  return trackEdit(state, localEdit({
    action: 'move', block_id: blockId, moved_ids: movedIds,
    after_id: fromAfterId, from_after_id: index > 0 ? state.blocks[index - 1].id : null,
    reason: 'Moved back',
  }), 'you')
}

export function markReviewed(state: TrackedDocument, blockId: string): TrackedDocument {
  return { ...state, reviewed: { ...state.reviewed, [blockId]: state.changes[blockId]?.length ?? 0 } }
}

export function markAllReviewed(state: TrackedDocument): TrackedDocument {
  const reviewed = Object.fromEntries(Object.entries(state.changes).map(([id, list]) => [id, list.length]))
  return { ...state, reviewed, removed: [] }
}

export function highlightOf(state: TrackedDocument, blockId: string): HighlightKind | null {
  const changes = state.changes[blockId] ?? []
  const unreviewed = changes.slice(state.reviewed[blockId] ?? 0)
  if (unreviewed.length === 0) return null
  // An addition stays an addition even after later rewording.
  if (changes.some((change) => change.action === 'insert' && change.source === 'ai')) return 'added'
  if (unreviewed.some((change) => change.action === 'update')) return 'edited'
  return 'moved'
}

export interface BlockVersion {
  block: ResumeBlock
  label: string
  source: ChangeSource | 'original'
}

// The block's content over time, oldest first. The last entry is the current one.
export function versionsOf(state: TrackedDocument, blockId: string): BlockVersion[] {
  const versions: BlockVersion[] = []
  for (const change of state.changes[blockId] ?? []) {
    if (change.action === 'update' && change.after) {
      if (versions.length === 0 && change.before) {
        versions.push({ block: change.before, label: 'Original', source: 'original' })
      }
      versions.push({ block: change.after, label: change.reason, source: change.source })
    } else if (change.action === 'insert' && change.after) {
      versions.push({ block: change.after, label: change.reason, source: change.source })
    }
  }
  return versions
}

export function sameContent(a: ResumeBlock, b: ResumeBlock): boolean {
  return a.kind === b.kind && a.text === b.text && a.meta === b.meta
}
