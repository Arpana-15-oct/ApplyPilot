import { useCallback, useEffect, useState } from 'react'

// Runs a promise-returning function and reports { loading, error, data }.
// Call reload() to fetch again; old data stays on screen until the new data arrives.
// `fn` must be stable (wrap it in useCallback), otherwise it would refetch on every render.
export function useAsync(fn) {
  const [state, setState] = useState({ loading: true, error: null, data: null })
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let cancelled = false
    fn()
      .then((data) => {
        if (!cancelled) setState({ loading: false, error: null, data })
      })
      .catch((error) => {
        if (!cancelled) setState({ loading: false, error, data: null })
      })
    return () => {
      cancelled = true
    }
  }, [fn, tick])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  return { ...state, reload }
}
