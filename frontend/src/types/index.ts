// 與後端 schemas（SDD §5.2）對應的 TypeScript 型別

export type BlockStatus = 'empty' | 'parsing' | 'ready' | 'charting' | 'done' | 'error'

export type ChartType =
  | 'bar' | 'line' | 'pie' | 'area' | 'scatter' | 'radar'
  | 'boxplot' | 'heatmap' | 'treemap' | 'kpi' | 'gauge' | 'table'

export interface BlockFile {
  id: string
  block_id: string
  filename: string
  filetype: string
  size_bytes: number
  parse_status: 'pending' | 'success' | 'failed'
  parse_error?: string | null
  created_at: string
}

export interface ChatMessage {
  id: string
  block_id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  created_at: string
}

export interface ChartSpec {
  id: string
  block_id: string
  version: number
  chart_type: ChartType
  option_json: string
  title?: string | null
  is_active: number
  created_at: string
}

export interface Block {
  id: string
  dashboard_id: string
  title: string
  status: BlockStatus
  position_json: string
  created_at: string
}

export interface BlockDetail extends Block {
  files: BlockFile[]
  messages: ChatMessage[]
  active_chart: ChartSpec | null
}

export interface Dashboard {
  id: string
  name: string
  layout_json: string
  created_at: string
  updated_at: string
  blocks: Block[]
}

export interface SampleItem {
  id: string
  filename: string
}

export interface SettingsInfo {
  google_api_key_set: boolean
  google_api_key_masked: string
  llm_model: string
}

export interface SettingsTestResult {
  ok: boolean
  detail: string
}

export interface FileUploadResponse {
  block_id: string
  files: BlockFile[]
  block_status: BlockStatus
}

// 對話 SSE 事件（對應 chat.py 事件）
export type ChatEvent =
  | { type: 'text'; delta: string }
  | {
      type: 'chart'
      chart_type: ChartType
      version: number
      title?: string | null
      option: Record<string, unknown>
    }
  | { type: 'error'; detail: string }
  | { type: 'done'; block_status: BlockStatus }

// react-grid-layout 版面項目
export interface LayoutItem {
  i: string
  x: number
  y: number
  w: number
  h: number
}
