/**
 * App Settings & Quad-Engine System Telemetry API Client
 * Connects to CCH-BE (/api/v1 or /api/v2) and CCH-AI-ENGINE (/api/ai/...)
 */
import { resolveApiPath } from '../../../shared/api/apiRequest.js'

async function requestJson(url, options = {}) {
  const res = await fetch(url, options)
  if (!res.ok) {
    let msg = `HTTP ${res.status}`
    try {
      const text = await res.text()
      if (text) msg = text
    } catch {
      // ignore
    }
    throw new Error(msg)
  }
  if (res.status === 204) return null
  return res.json()
}

export const appSettingsApi = {
  async list(token) {
    return requestJson(resolveApiPath('/api/v1/app-settings'), {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: 'application/json',
      },
    })
  },

  async update(token, optionId, payload) {
    return requestJson(resolveApiPath(`/api/v1/app-settings/${encodeURIComponent(optionId)}`), {
      method: 'PUT',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(payload),
    })
  },

  async getSystemTelemetry() {
    const safeFetch = async (url) => {
      try {
        const res = await fetch(url, { headers: { Accept: 'application/json' } })
        if (!res.ok) return { ok: false, status: res.status }
        const data = await res.json()
        return { ok: true, status: res.status, data }
      } catch (err) {
        return { ok: false, error: err?.message || 'Unreachable' }
      }
    }

    const [beHealth, pgV2Health, aiHealth, apifyStatus, waStatus, webhookHealth] = await Promise.all([
      safeFetch('/api/v1/public/stats'),
      safeFetch('/api/v2/healthz'),
      safeFetch('/api/ai/healthz'),
      safeFetch('/api/ai/api/v1/social/apify/status'),
      safeFetch('/api/ai/api/v1/social/whatsapp/status'),
      safeFetch('/api/ai/api/v1/webhooks/health'),
    ])

    return { beHealth, pgV2Health, aiHealth, apifyStatus, waStatus, webhookHealth }
  },
}

