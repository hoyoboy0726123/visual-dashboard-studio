import { useEffect, useState } from 'react'
import GridLayout, { WidthProvider, type Layout } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'
import 'react-resizable/css/styles.css'

import { useDashboardStore } from '../store/dashboardStore'
import type { LayoutItem } from '../types'
import Block from './Block'
import ChartGallery from './ChartGallery'
import ErrorBoundary from './ErrorBoundary'
import SettingsModal from './SettingsModal'

const Grid = WidthProvider(GridLayout)

// 第 idx 個區塊的預設格位（每塊 6 寬 x 8 高，兩欄）
function slotFor(idx: number) {
  return { x: (idx % 2) * 6, y: Math.floor(idx / 2) * 8, w: 6, h: 8 }
}

export default function DashboardCanvas() {
  const {
    dashboard,
    blocks,
    loading,
    error,
    present,
    theme,
    init,
    addBlock,
    removeBlock,
    saveLayout,
    togglePresent,
    toggleTheme,
  } = useDashboardStore()
  const [showGallery, setShowGallery] = useState(false)
  const [showSettings, setShowSettings] = useState(false)

  useEffect(() => {
    void init()
  }, [init])

  return (
    <div className={`canvas-wrap ${present ? 'present' : ''}`}>
      <div className="toolbar">
        {!present && (
          <button className="btn-primary" onClick={() => void addBlock()} disabled={!dashboard}>
            ＋ 新增區塊
          </button>
        )}
        <button className="btn-ghost" onClick={togglePresent} disabled={!dashboard}>
          {present ? '◀ 結束展示' : '▶ 展示模式'}
        </button>
        <button className="btn-ghost" onClick={toggleTheme} title="切換淺色 / 深色">
          {theme === 'dark' ? '☀️ 淺色' : '🌙 深色'}
        </button>
        {!present && (
          <button className="btn-ghost" onClick={() => setShowGallery(true)} title="檢視所有支援的圖表類型">
            🖼️ 圖表範例
          </button>
        )}
        {!present && (
          <button className="btn-ghost" onClick={() => setShowSettings(true)} title="設定 Google API 金鑰">
            ⚙️ API 設定
          </button>
        )}
        {loading && <span className="muted">載入中…</span>}
        {error && <span className="error-text">錯誤：{error}</span>}
      </div>

      {blocks.length === 0 ? (
        <div className="empty-state">
          <p>尚無區塊。點「＋ 新增區塊」開始，拖入 PDF / Excel / Word 讓 AI 幫你出圖。</p>
        </div>
      ) : (
        <Grid
          className="layout"
          cols={12}
          rowHeight={30}
          margin={[16, 16]}
          draggableHandle=".block-header"
          isDraggable={!present}
          isResizable={!present}
          onLayoutChange={(l: Layout[]) => void saveLayout(l as LayoutItem[])}
        >
          {blocks.map((b, idx) => (
            // data-grid 提供新區塊的初始格位；RGL 之後以內部 layout 記住拖曳結果
            <div key={b.id} data-grid={slotFor(idx)}>
              <ErrorBoundary label={b.title} onDelete={() => void removeBlock(b.id)}>
                <Block blockId={b.id} present={present} />
              </ErrorBoundary>
            </div>
          ))}
        </Grid>
      )}

      {showGallery && <ChartGallery onClose={() => setShowGallery(false)} />}
      {showSettings && <SettingsModal onClose={() => setShowSettings(false)} />}
    </div>
  )
}
