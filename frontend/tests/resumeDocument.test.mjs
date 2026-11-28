import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  editBlock, emptyTracking, groupIds, highlightOf, markReviewed, moveBack, restoreRemoved,
  restoreVersion, trackEdit, versionsOf,
} from '../src/utils/resumeDocument.ts'

const block = (id, kind, text = id) => ({ id, kind, text, meta: '' })
const edit = (values) => ({ id: 'edit-1', action: 'update', block_id: 'bullet', before: null,
  block: null, after_id: null, moved_ids: [], from_after_id: null, reason: 'Clarified evidence', ...values })

test('AI edits retain original evidence and can be restored without mutating the original', () => {
  const original = block('bullet', 'bullet', 'Built an API.')
  const initial = emptyTracking([original])
  let state = trackEdit(initial, edit({ before: original, block: { ...original, text: 'Built a Python API.' } }), 'ai')
  assert.equal(highlightOf(state, 'bullet'), 'edited')
  assert.equal(initial.blocks[0].text, 'Built an API.')
  assert.deepEqual(versionsOf(state, 'bullet').map((v) => v.block.text), ['Built an API.', 'Built a Python API.'])
  state = restoreVersion(state, original)
  assert.equal(state.blocks[0].text, original.text)
  assert.equal(highlightOf(state, 'bullet'), null)
})

test('deleted AI blocks can be restored after their anchor is removed', () => {
  const heading = block('heading', 'section')
  const bullet = block('bullet', 'bullet')
  let state = trackEdit(emptyTracking([heading, bullet]), edit({ action: 'delete', before: bullet, after_id: 'heading' }), 'ai')
  assert.equal(state.removed.length, 1)
  state = { ...state, blocks: [] }
  state = restoreRemoved(state, state.removed[0])
  assert.deepEqual(state.blocks, [bullet])
  assert.equal(state.removed.length, 0)
})

test('moving a section preserves its children and can be reversed', () => {
  const blocks = [block('projects', 'section'), block('project', 'entry'), block('bullet', 'bullet'), block('skills', 'section'), block('skill', 'text')]
  assert.deepEqual(groupIds(blocks, 0), ['projects', 'project', 'bullet'])
  let state = trackEdit(emptyTracking(blocks), edit({ action: 'move', block_id: 'projects',
    moved_ids: groupIds(blocks, 0), after_id: 'skill', from_after_id: null }), 'ai')
  assert.deepEqual(state.blocks.map((b) => b.id), ['skills', 'skill', 'projects', 'project', 'bullet'])
  state = moveBack(state, 'projects', null)
  assert.deepEqual(state.blocks.map((b) => b.id), blocks.map((b) => b.id))
})

test('a newly received edit is highlighted after earlier changes were reviewed', () => {
  const original = block('bullet', 'bullet')
  const first = { ...original, text: 'Built an API.' }
  let state = trackEdit(emptyTracking([original]), edit({ before: original, block: first }), 'ai')
  state = markReviewed(state, 'bullet')
  assert.equal(highlightOf(state, 'bullet'), null)
  state = trackEdit(state, edit({ id: 'edit-2', before: first, block: { ...first, text: 'Built a tested API.' } }), 'ai')
  assert.equal(highlightOf(state, 'bullet'), 'edited')
})

test('a hand edit joins the version history and can be reverted', () => {
  const original = block('bullet', 'bullet', 'Built an API.')
  let state = trackEdit(emptyTracking([original]),
    edit({ before: original, block: { ...original, text: 'Built a Python API.' } }), 'ai')

  state = editBlock(state, { ...original, text: 'Built a Python API for 2,000 users.' })

  assert.equal(state.blocks[0].text, 'Built a Python API for 2,000 users.')
  // Your own edit needs no review, so the line is no longer highlighted.
  assert.equal(highlightOf(state, 'bullet'), null)
  const versions = versionsOf(state, 'bullet')
  assert.deepEqual(versions.map((v) => [v.source, v.label]),
    [['original', 'Original'], ['ai', 'Clarified evidence'], ['you', 'Edited']])
  state = restoreVersion(state, { ...versions[1].block, id: 'bullet' })
  assert.equal(state.blocks[0].text, 'Built a Python API.')
})

test('an unchanged or unknown block is not recorded as an edit', () => {
  const original = block('bullet', 'bullet', 'Built an API.')
  const state = emptyTracking([original])
  assert.equal(editBlock(state, { ...original }), state)
  assert.equal(editBlock(state, block('missing', 'bullet', 'x')), state)
})
