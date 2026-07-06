// Zustand store：管理儀表板與區塊摘要（區塊細節由 Block 元件各自載入，維持區塊獨立）
import { create } from 'zustand'

import { api } from '../api/client'
import type { Block, BlockStatus, Dashboard, LayoutItem } from '../types'

// 記住目前儀表板 id，讓重新整理後沿用同一個（保留區塊與對話）
const DASHBOARD_ID_KEY = 'exec-dashboard-id'
const THEME_KEY = 'exec-dashboard-theme'

type Theme = 'dark' | 'light'

function initialTheme(): Theme {
  return localStorage.getItem(THEME_KEY) === 'light' ? 'light' : 'dark'
}

interface DashboardState {
  dashboard: Dashboard | null
  blocks: Block[]
  loading: boolean
  error: string | null
  present: boolean
  theme: Theme

  togglePresent: () => void
  toggleTheme: () => void
  init: () => Promise<void>
  addBlock: () => Promise<void>
  removeBlock: (id: string) => Promise<void>
  renameBlock: (id: string, title: string) => Promise<void>
  setBlockStatus: (id: string, status: BlockStatus) => void
  saveLayout: (layout: LayoutItem[]) => Promise<void>
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
  dashboard: null,
  blocks: [],
  loading: false,
  error: null,
  present: false,
  theme: initialTheme(),

  togglePresent() {
    set((s) => ({ present: !s.present }))
  },

  toggleTheme() {
    set((s) => {
      const theme: Theme = s.theme === 'dark' ? 'light' : 'dark'
      localStorage.setItem(THEME_KEY, theme)
      return { theme }
    })
  },

  async init() {
    if (get().dashboard) return
    set({ loading: true, error: null })
    try {
      // 重整後沿用同一個儀表板：先讀 localStorage 存的 id，載得回就用它，
      // 否則才建新的並記住 id。各區塊會各自重新載入檔案/對話/圖表。
      const savedId = localStorage.getItem(DASHBOARD_ID_KEY)
      let d = null
      if (savedId) {
        try {
          d = await api.getDashboard(savedId)
        } catch {
          d = null // 舊 id 失效（例如 DB 重建）→ 改建新的
        }
      }
      if (!d) {
        d = await api.createDashboard('主管儀表板')
        localStorage.setItem(DASHBOARD_ID_KEY, d.id)
      }
      set({ dashboard: d, blocks: d.blocks, loading: false })
    } catch (e) {
      set({ error: (e as Error).message, loading: false })
    }
  },

  async addBlock() {
    const d = get().dashboard
    if (!d) return
    const block = await api.createBlock(d.id, '未命名區塊')
    set((s) => ({ blocks: [...s.blocks, block] }))
  },

  async removeBlock(id) {
    await api.deleteBlock(id)
    set((s) => ({ blocks: s.blocks.filter((b) => b.id !== id) }))
  },

  async renameBlock(id, title) {
    const updated = await api.updateBlock(id, { title })
    set((s) => ({ blocks: s.blocks.map((b) => (b.id === id ? updated : b)) }))
  },

  setBlockStatus(id, status) {
    set((s) => ({ blocks: s.blocks.map((b) => (b.id === id ? { ...b, status } : b)) }))
  },

  async saveLayout(layout) {
    const d = get().dashboard
    if (!d) return
    await api.updateLayout(d.id, JSON.stringify(layout))
  },
}))
