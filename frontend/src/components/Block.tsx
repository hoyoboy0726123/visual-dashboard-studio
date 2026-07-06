import { useCallback, useEffect, useState } from 'react'

import { api } from '../api/client'
import { useDashboardStore } from '../store/dashboardStore'
import type { BlockDetail, ChartType, FileUploadResponse, SampleItem } from '../types'
import ChartView from './ChartView'
import ChatPanel from './ChatPanel'
import FileDropzone from './FileDropzone'

interface ActiveChart {
  chart_type: ChartType
  option: Record<string, unknown>
  title?: string | null
}

/**
 * 單一區塊（SDD §4.7 狀態機）：empty → parsing → ready →（對話）→ done。
 * 每個區塊獨立載入自己的 detail（files/messages/active_chart），與其他區塊無關。
 * 對話與圖表（ChatPanel / ChartView）於 TASK-011 置入。
 */
export default function Block({ blockId, present = false }: { blockId: string; present?: boolean }) {
  const block = useDashboardStore((s) => s.blocks.find((b) => b.id === blockId))
  const renameBlock = useDashboardStore((s) => s.renameBlock)
  const removeBlock = useDashboardStore((s) => s.removeBlock)
  const setBlockStatus = useDashboardStore((s) => s.setBlockStatus)

  const [detail, setDetail] = useState<BlockDetail | null>(null)
  const [samples, setSamples] = useState<SampleItem[]>([])
  const [chart, setChart] = useState<ActiveChart | null>(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  const reload = useCallback(async () => {
    const d = await api.getBlock(blockId)
    setDetail(d)
    if (d.active_chart) {
      try {
        setChart({
          chart_type: d.active_chart.chart_type,
          option: JSON.parse(d.active_chart.option_json) as Record<string, unknown>,
          title: d.active_chart.title,
        })
      } catch {
        setChart(null) // option_json 損壞 → 不顯示圖表，避免整塊崩潰
      }
    }
  }, [blockId])

  useEffect(() => {
    void reload()
    api.listSamples().then(setSamples).catch(() => undefined)
  }, [reload])

  const ingest = async (fn: () => Promise<FileUploadResponse>) => {
    setBusy(true)
    setErr(null)
    setBlockStatus(blockId, 'parsing')
    try {
      const res = await fn()
      setBlockStatus(blockId, res.block_status)
      await reload()
    } catch (e) {
      setErr((e as Error).message)
      setBlockStatus(blockId, 'error')
    } finally {
      setBusy(false)
    }
  }

  if (!block) return null
  const hasFiles = (detail?.files.length ?? 0) > 0

  // 展示模式：只呈現標題與圖表，隱藏所有編輯控制項
  if (present) {
    return (
      <div className="block-card present">
        <div className="block-header static">
          <span className="block-title" title={block.title}>
            {block.title}
          </span>
        </div>
        <div className="block-body">
          {chart ? (
            <ChartView chartType={chart.chart_type} option={chart.option} title={chart.title} />
          ) : (
            <p className="block-hint">（此區塊尚未生成圖表）</p>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="block-card">
      <div className="block-header">
        <span className="block-title" title={block.title}>
          {block.title}
        </span>
        <span className={`block-status status-${block.status}`}>{block.status}</span>
        <div className="block-actions">
          <button
            onClick={() => {
              const name = window.prompt('區塊標題', block.title)
              if (name) void renameBlock(blockId, name)
            }}
            title="重新命名"
          >
            ✏️
          </button>
          <button onClick={() => void removeBlock(blockId)} title="刪除區塊">
            🗑️
          </button>
        </div>
      </div>

      <div className="block-body">
        {err && <p className="error-text">{err}</p>}

        {!hasFiles ? (
          <>
            <FileDropzone onFiles={(files) => void ingest(() => api.uploadFiles(blockId, files))} disabled={busy} />
            {samples.length > 0 && (
              <div className="samples">
                <span className="muted">或載入範例：</span>
                {samples.map((s) => (
                  <button
                    key={s.id}
                    className="chip"
                    disabled={busy}
                    onClick={() => void ingest(() => api.loadSample(blockId, s.id))}
                  >
                    {s.filename}
                  </button>
                ))}
              </div>
            )}
          </>
        ) : (
          <div className="block-content">
            <div className="file-chips">
              {detail?.files.map((f) => (
                <span key={f.id} className={`chip parse-${f.parse_status}`} title={f.parse_error ?? ''}>
                  {f.parse_status === 'success' ? '✓' : f.parse_status === 'failed' ? '✕' : '…'} {f.filename}
                </span>
              ))}
            </div>

            {chart ? (
              <ChartView chartType={chart.chart_type} option={chart.option} title={chart.title} />
            ) : (
              <p className="block-hint">與下方 AI 對話、確認需求後即可生成圖表；生成後也可隨時再對話修改。</p>
            )}

            <ChatPanel
              blockId={blockId}
              initialMessages={detail?.messages ?? []}
              onChart={(ev) => {
                setChart({ chart_type: ev.chart_type, option: ev.option, title: ev.title })
                setBlockStatus(blockId, 'done')
              }}
              onStatus={(s) => setBlockStatus(blockId, s)}
            />
          </div>
        )}

        {busy && <p className="muted">處理中…</p>}
      </div>
    </div>
  )
}
