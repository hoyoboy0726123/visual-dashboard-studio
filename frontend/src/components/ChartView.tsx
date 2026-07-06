import { useRef } from 'react'
import type { EChartsOption } from 'echarts'
import ReactECharts from 'echarts-for-react'

import { useDashboardStore } from '../store/dashboardStore'
import type { ChartType } from '../types'

interface Props {
  chartType: ChartType
  option: Record<string, unknown>
  title?: string | null
}

/** KPI 卡：約定結構 { value, label?, unit?, delta? }。 */
function KpiView({ option, title }: { option: Record<string, unknown>; title?: string | null }) {
  const value = option.value as string | number | undefined
  const label = (option.label as string) ?? title ?? ''
  const unit = (option.unit as string) ?? ''
  const delta = option.delta as number | undefined
  return (
    <div className="kpi-card">
      {label && <div className="kpi-label">{label}</div>}
      <div className="kpi-value">
        {value ?? '—'}
        {unit && <span className="kpi-unit">{unit}</span>}
      </div>
      {typeof delta === 'number' && (
        <div className={`kpi-delta ${delta >= 0 ? 'up' : 'down'}`}>
          {delta >= 0 ? '▲' : '▼'} {Math.abs(delta)}%
        </div>
      )}
    </div>
  )
}

/** 表格：約定結構 { columns: string[], rows: (string|number)[][] }。 */
function TableView({ option, title }: { option: Record<string, unknown>; title?: string | null }) {
  const columns = (option.columns as string[]) ?? []
  const rows = (option.rows as (string | number)[][]) ?? []
  return (
    <div className="table-view">
      {title && <div className="chart-title">{title}</div>}
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              {columns.map((c, i) => (
                <th key={i}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, ri) => (
              <tr key={ri}>
                {r.map((cell, ci) => (
                  <td key={ci}>{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/**
 * 正規化 ECharts option，避免與外層 HTML 標題/版面重疊：
 * - 移除內建 title（改用外層 HTML 標題，否則兩個標題會疊在一起）
 * - legend 移到底部
 * - 統一 grid 邊距並 containLabel，確保軸標籤/圖例不重疊資料
 */
function themeAxis(axis: unknown, labelColor: string, lineColor: string): unknown {
  const apply = (a: Record<string, unknown>) => {
    const axisLine = (a.axisLine as Record<string, unknown>) || {}
    const splitLine = (a.splitLine as Record<string, unknown>) || {}
    return {
      ...a,
      axisLabel: { ...((a.axisLabel as object) || {}), color: labelColor },
      axisLine: {
        ...axisLine,
        lineStyle: { ...((axisLine.lineStyle as object) || {}), color: lineColor },
      },
      splitLine: {
        ...splitLine,
        lineStyle: { ...((splitLine.lineStyle as object) || {}), color: lineColor },
      },
    }
  }
  if (Array.isArray(axis)) return axis.map((a) => apply((a as Record<string, unknown>) || {}))
  if (axis && typeof axis === 'object') return apply(axis as Record<string, unknown>)
  return axis
}

function normalizeEchartsOption(option: Record<string, unknown>, isLight: boolean): EChartsOption {
  const o: Record<string, unknown> = option && typeof option === 'object' ? { ...option } : {}
  const textColor = isLight ? '#475569' : '#cbd5e1'
  const lineColor = isLight ? '#cbd5e1' : '#334155'

  delete o.title // 用外層 HTML 標題，移除內建 title 避免重疊

  o.textStyle = { ...((o.textStyle as object) || {}), color: textColor }

  const legendBase = typeof o.legend === 'object' && !Array.isArray(o.legend) ? o.legend : {}
  if (o.legend) {
    o.legend = { ...(legendBase as object), top: undefined, bottom: 0, textStyle: { color: textColor } }
  }
  const hasLegend = Boolean(o.legend)

  if (o.xAxis) o.xAxis = themeAxis(o.xAxis, textColor, lineColor)
  if (o.yAxis) o.yAxis = themeAxis(o.yAxis, textColor, lineColor)

  // visualMap（熱力圖色階）預設在左側置中會壓到 Y 軸 → 固定移到右側垂直，並套主題文字色
  const hasVisualMap = Boolean(o.visualMap)
  if (hasVisualMap) {
    const fix = (v: Record<string, unknown>) => ({
      ...v,
      calculable: v.calculable ?? true,
      orient: 'vertical',
      right: 8,
      top: 'center',
      left: 'auto',
      bottom: 'auto',
      textStyle: { color: textColor, ...((v.textStyle as object) || {}) },
    })
    o.visualMap = Array.isArray(o.visualMap)
      ? (o.visualMap as Record<string, unknown>[]).map((v) => fix(v || {}))
      : fix(o.visualMap as Record<string, unknown>)
  }

  // 修復模型常見的 gauge 結構錯誤，確保能顯示數值/指針
  if (Array.isArray(o.series)) {
    o.series = (o.series as Record<string, unknown>[]).map((s) => {
      if (!s || s.type !== 'gauge') return s
      const g: Record<string, unknown> = { ...s }
      if ((!Array.isArray(g.data) || g.data.length === 0) && typeof g.value === 'number') {
        g.data = [{ value: g.value, name: g.name ?? '' }] // value 放錯在頂層 → 補進 data
      }
      if (typeof g.detail === 'string') g.detail = { formatter: g.detail, color: textColor }
      else g.detail = { color: textColor, ...((g.detail as object) || {}) }
      if (g.progress === 'true' || g.progress === true) g.progress = { show: true }
      delete g.detailcantidad // 移除模型幻覺欄位
      return g
    })
  }

  o.grid = {
    left: 48,
    right: hasVisualMap ? 72 : 24,
    top: 16,
    bottom: hasLegend ? 48 : 28,
    containLabel: true,
  }
  return o as EChartsOption
}

/** 依 chart_type 渲染：kpi/table 用約定結構，其餘交給 ECharts。 */
export default function ChartView({ chartType, option, title }: Props) {
  const chartRef = useRef<ReactECharts>(null)
  const isLight = useDashboardStore((s) => s.theme === 'light')

  if (chartType === 'kpi') return <KpiView option={option} title={title} />
  if (chartType === 'table') return <TableView option={option} title={title} />

  const exportPng = () => {
    const inst = chartRef.current?.getEchartsInstance()
    if (!inst) return
    const url = inst.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: isLight ? '#f8fafc' : '#0b1220',
    })
    const a = document.createElement('a')
    a.href = url
    a.download = `${title || chartType}.png`
    a.click()
  }

  return (
    <div className="chart-view">
      <div className="chart-head">
        {title && <span className="chart-title">{title}</span>}
        <button className="chip export-btn" onClick={exportPng} title="匯出 PNG">
          ⬇ PNG
        </button>
      </div>
      <ReactECharts
        ref={chartRef}
        option={normalizeEchartsOption(option, isLight)}
        style={{ height: 260, width: '100%' }}
        notMerge
        lazyUpdate
      />
    </div>
  )
}
