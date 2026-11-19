// Share concurrent reads only. Settled results are removed so retries and later
// visits still fetch fresh data.
export function createSingleFlight() {
  const pending = new Map<string, Promise<unknown>>()

  return function singleFlight<T>(key: string, load: () => Promise<T>): Promise<T> {
    const existing = pending.get(key)
    if (existing) return existing as Promise<T>

    const promise = Promise.resolve().then(load).finally(() => {
      pending.delete(key)
    })
    pending.set(key, promise)
    return promise
  }
}
