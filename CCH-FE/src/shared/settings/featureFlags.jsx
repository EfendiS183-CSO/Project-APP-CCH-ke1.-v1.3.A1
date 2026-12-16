/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  DEFAULT_FEATURE_FLAGS,
  ENVIRONMENT_PRESETS,
  FEATURE_FLAGS_STORAGE_KEY,
  readStoredFlags,
} from './featureFlagsStore.js'

const FeatureFlagsContext = createContext({
  flags: DEFAULT_FEATURE_FLAGS,
  setFlag: () => {},
  applyPreset: () => {},
  resetFlags: () => {},
})

export function FeatureFlagsProvider({ children }) {
  const [flags, setFlags] = useState(readStoredFlags)

  const persist = useCallback((next) => {
    try {
      window.localStorage.setItem(FEATURE_FLAGS_STORAGE_KEY, JSON.stringify(next))
    } catch {
      // Ignore storage quota errors
    }
  }, [])

  const setFlag = useCallback(
    (key, value) => {
      setFlags((prev) => {
        const next = { ...prev, [key]: value }
        persist(next)
        return next
      })
    },
    [persist],
  )

  const applyPreset = useCallback(
    (envKey) => {
      const preset = ENVIRONMENT_PRESETS[envKey]
      if (!preset) return
      setFlags((prev) => {
        const next = { ...preset, apiEngine: prev.apiEngine || 'v1' }
        persist(next)
        return next
      })
    },
    [persist],
  )

  const resetFlags = useCallback(() => {
    persist(DEFAULT_FEATURE_FLAGS)
    setFlags(DEFAULT_FEATURE_FLAGS)
  }, [persist])

  // Sync changes across open browser tabs automatically
  useEffect(() => {
    const onStorage = (event) => {
      if (event.key === FEATURE_FLAGS_STORAGE_KEY) {
        setFlags(readStoredFlags())
      }
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

  const value = useMemo(
    () => ({ flags, setFlag, applyPreset, resetFlags }),
    [flags, setFlag, applyPreset, resetFlags],
  )

  return <FeatureFlagsContext.Provider value={value}>{children}</FeatureFlagsContext.Provider>
}

export function useFeatureFlags() {
  return useContext(FeatureFlagsContext)
}
