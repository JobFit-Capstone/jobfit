import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createSingleFlight } from '../src/services/inFlight.ts'

test('concurrent reads share one call, but later reads refresh', async () => {
  const read = createSingleFlight()
  let calls = 0
  const load = async () => ++calls
  const first = read('user-a/jobs', load)
  const duplicate = read('user-a/jobs', load)
  assert.equal(first, duplicate)
  assert.deepEqual(await Promise.all([first, duplicate]), [1, 1])
  assert.equal(await read('user-a/jobs', load), 2)
})

test('different users and URLs do not share reads', async () => {
  const read = createSingleFlight()
  let calls = 0
  const load = async () => ++calls
  assert.deepEqual(await Promise.all([
    read('user-a/jobs', load), read('user-b/jobs', load), read('user-a/resumes', load),
  ]), [1, 2, 3])
})

test('failed reads are removed so retry sends a fresh request', async () => {
  const read = createSingleFlight()
  const first = read('jobs', async () => { throw new Error('unavailable') })
  assert.equal(first, read('jobs', async () => 'should not run'))
  await assert.rejects(first, /unavailable/)
  assert.equal(await read('jobs', async () => 'recovered'), 'recovered')
})
