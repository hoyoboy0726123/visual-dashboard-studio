// REST API client（對應後端 §5.2 端點；/api 由 vite 代理到 8000）
import type {
  Block,
  BlockDetail,
  BlockStatus,
  Dashboard,
  FileUploadResponse,
  SampleItem,
  SettingsInfo,
  SettingsTestResult,
} from '../types'

const BASE = '/api'

async function toJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail ?? detail
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

const JSON_HEADERS = { 'Content-Type': 'application/json' }

export const api = {
  createDashboard: (name = '主管儀表板'): Promise<Dashboard> =>
    fetch(`${BASE}/dashboards`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify({ name }),
    }).then(toJson<Dashboard>),

  getDashboard: (id: string): Promise<Dashboard> =>
    fetch(`${BASE}/dashboards/${id}`).then(toJson<Dashboard>),

  updateLayout: (id: string, layoutJson: string): Promise<Dashboard> =>
    fetch(`${BASE}/dashboards/${id}/layout`, {
      method: 'PUT',
      headers: JSON_HEADERS,
      body: JSON.stringify({ layout_json: layoutJson }),
    }).then(toJson<Dashboard>),

  createBlock: (dashboardId: string, title = '未命名區塊'): Promise<Block> =>
    fetch(`${BASE}/blocks`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify({ dashboard_id: dashboardId, title }),
    }).then(toJson<Block>),

  getBlock: (id: string): Promise<BlockDetail> =>
    fetch(`${BASE}/blocks/${id}`).then(toJson<BlockDetail>),

  updateBlock: (
    id: string,
    patch: { title?: string; position_json?: string; status?: BlockStatus },
  ): Promise<Block> =>
    fetch(`${BASE}/blocks/${id}`, {
      method: 'PATCH',
      headers: JSON_HEADERS,
      body: JSON.stringify(patch),
    }).then(toJson<Block>),

  deleteBlock: (id: string): Promise<{ status: string }> =>
    fetch(`${BASE}/blocks/${id}`, { method: 'DELETE' }).then(toJson<{ status: string }>),

  uploadFiles: (blockId: string, files: File[]): Promise<FileUploadResponse> => {
    const fd = new FormData()
    files.forEach((f) => fd.append('files', f))
    return fetch(`${BASE}/blocks/${blockId}/files`, { method: 'POST', body: fd }).then(
      toJson<FileUploadResponse>,
    )
  },

  listSamples: (): Promise<SampleItem[]> => fetch(`${BASE}/samples`).then(toJson<SampleItem[]>),

  getSettings: (): Promise<SettingsInfo> => fetch(`${BASE}/settings`).then(toJson<SettingsInfo>),

  updateSettings: (payload: { google_api_key?: string; llm_model?: string }): Promise<SettingsInfo> =>
    fetch(`${BASE}/settings`, {
      method: 'PUT',
      headers: JSON_HEADERS,
      body: JSON.stringify(payload),
    }).then(toJson<SettingsInfo>),

  testSettings: (payload: { google_api_key?: string; llm_model?: string }): Promise<SettingsTestResult> =>
    fetch(`${BASE}/settings/test`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(payload),
    }).then(toJson<SettingsTestResult>),

  loadSample: (blockId: string, sampleId: string): Promise<FileUploadResponse> =>
    fetch(`${BASE}/blocks/${blockId}/samples/${encodeURIComponent(sampleId)}`, {
      method: 'POST',
    }).then(toJson<FileUploadResponse>),
}
