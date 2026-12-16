export const FEATURE_FLAGS_STORAGE_KEY = 'cch_v2_feature_flags'

export const ENVIRONMENT_PRESETS = {
  development: {
    environmentMode: 'development',
    apiEngine: 'v1', // 'v1' (MariaDB) | 'v2' (PostgreSQL)
    showWaTestButton: true,
    showApifyScrapeButton: true,
    showQuickDemoPresets: true,
    showWhatsNewBadge: true,
    enableWorkspaceAiModal: false,
    requireResiCheck: true,
    enforceFollowUpSequence: true,
    showPublicPdpNotice: true,
  },
  staging: {
    environmentMode: 'staging',
    apiEngine: 'v1',
    showWaTestButton: false,
    showApifyScrapeButton: true,
    showQuickDemoPresets: false,
    showWhatsNewBadge: true,
    enableWorkspaceAiModal: false,
    requireResiCheck: true,
    enforceFollowUpSequence: true,
    showPublicPdpNotice: true,
  },
  production: {
    environmentMode: 'production',
    apiEngine: 'v1',
    showWaTestButton: false,
    showApifyScrapeButton: false,
    showQuickDemoPresets: false,
    showWhatsNewBadge: false,
    enableWorkspaceAiModal: false,
    requireResiCheck: true,
    enforceFollowUpSequence: true,
    showPublicPdpNotice: true,
  },
}

export const DEFAULT_FEATURE_FLAGS = ENVIRONMENT_PRESETS.development

export function readStoredFlags() {
  try {
    const raw = window.localStorage.getItem(FEATURE_FLAGS_STORAGE_KEY)
    if (!raw) return DEFAULT_FEATURE_FLAGS
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object') return DEFAULT_FEATURE_FLAGS
    return {
      ...DEFAULT_FEATURE_FLAGS,
      ...parsed,
    }
  } catch {
    return DEFAULT_FEATURE_FLAGS
  }
}

export function getActiveApiEngine() {
  try {
    const raw = window.localStorage.getItem(FEATURE_FLAGS_STORAGE_KEY)
    if (!raw) return 'v1'
    const parsed = JSON.parse(raw)
    return parsed?.apiEngine === 'v2' ? 'v2' : 'v1'
  } catch {
    return 'v1'
  }
}

