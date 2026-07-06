import { useEffect } from 'react'

import type { ChartType } from '../types'
import ChartView from './ChartView'

interface Sample {
  type: ChartType
  title: string
  desc: string
  option: Record<string, unknown>
}

// 以示範情境（營收 / 市佔 / 測試）為主題的範例資料，展示每一種支援的圖表類型
const SAMPLES: Sample[] = [
  {
    type: 'bar',
    title: '各產品線 12 月營收',
    desc: '長條圖 — 類別數值比較',
    option: {
      xAxis: { type: 'category', data: ['產品線A', '產品線B', '產品線C'] },
      yAxis: { type: 'value' },
      series: [{ type: 'bar', name: '營收', data: [2400, 1500, 920] }],
    },
  },
  {
    type: 'line',
    title: '上半年總營收趨勢',
    desc: '折線圖 — 時間趨勢',
    option: {
      xAxis: { type: 'category', data: ['1月', '2月', '3月', '4月', '5月', '6月'] },
      yAxis: { type: 'value' },
      series: [{ type: 'line', smooth: true, name: '總營收', data: [2400, 2630, 2920, 2930, 3240, 3440] }],
    },
  },
  {
    type: 'pie',
    title: '2026 市佔分布',
    desc: '圓餅圖 — 占比組成',
    option: {
      legend: {},
      series: [
        {
          type: 'pie',
          radius: '60%',
          data: [
            { name: '本公司', value: 28 },
            { name: '競品甲', value: 24 },
            { name: '競品乙', value: 19 },
            { name: '競品丙', value: 15 },
            { name: '其他', value: 14 },
          ],
        },
      ],
    },
  },
  {
    type: 'area',
    title: '累計營收',
    desc: '面積圖 — 累積量趨勢',
    option: {
      xAxis: { type: 'category', data: ['Q1', 'Q2', 'Q3', 'Q4'] },
      yAxis: { type: 'value' },
      series: [{ type: 'line', areaStyle: {}, name: '累計營收', data: [6800, 8200, 9600, 11800] }],
    },
  },
  {
    type: 'scatter',
    title: '單價 vs 銷量',
    desc: '散佈圖 — 兩變數關係',
    option: {
      xAxis: { type: 'value', name: '單價' },
      yAxis: { type: 'value', name: '銷量' },
      series: [{ type: 'scatter', symbolSize: 14, data: [[120, 80], [150, 60], [90, 140], [200, 45], [75, 180]] }],
    },
  },
  {
    type: 'radar',
    title: '產品能力評分',
    desc: '雷達圖 — 多維度評比',
    option: {
      radar: {
        indicator: [
          { name: '效能', max: 100 },
          { name: '外觀', max: 100 },
          { name: '成本', max: 100 },
          { name: '耐用', max: 100 },
          { name: '交期', max: 100 },
        ],
      },
      series: [{ type: 'radar', data: [{ value: [85, 90, 70, 80, 75], name: '產品線A' }] }],
    },
  },
  {
    type: 'boxplot',
    title: '各批測試數據分布',
    desc: '盒鬚圖 — 分布與離群',
    option: {
      xAxis: { type: 'category', data: ['批次A', '批次B', '批次C'] },
      yAxis: { type: 'value' },
      series: [{ type: 'boxplot', data: [[60, 80, 100, 120, 140], [50, 70, 90, 110, 130], [70, 85, 100, 115, 135]] }],
    },
  },
  {
    type: 'heatmap',
    title: '週 x 時段 活動熱力',
    desc: '熱力圖 — 密度分布',
    option: {
      xAxis: { type: 'category', data: ['一', '二', '三', '四', '五'] },
      yAxis: { type: 'category', data: ['上午', '下午', '晚上'] },
      visualMap: { min: 0, max: 100, calculable: true },
      series: [
        {
          type: 'heatmap',
          data: [
            [0, 0, 30], [1, 0, 50], [2, 0, 80], [3, 0, 60], [4, 0, 90],
            [0, 1, 40], [1, 1, 70], [2, 1, 100], [3, 1, 55], [4, 1, 85],
            [0, 2, 20], [1, 2, 45], [2, 2, 65], [3, 2, 75], [4, 2, 95],
          ],
        },
      ],
    },
  },
  {
    type: 'treemap',
    title: '市佔矩形樹圖',
    desc: '矩形樹圖 — 面積比例',
    option: {
      series: [
        {
          type: 'treemap',
          data: [
            { name: '本公司', value: 28 },
            { name: '競品甲', value: 24 },
            { name: '競品乙', value: 19 },
            { name: '競品丙', value: 15 },
            { name: '其他', value: 14 },
          ],
        },
      ],
    },
  },
  {
    type: 'gauge',
    title: '2026 年複合成長率',
    desc: '儀表盤 — 單一指標強度',
    option: {
      series: [{ type: 'gauge', min: 0, max: 100, data: [{ value: 12, name: 'CAGR' }], detail: { formatter: '{value}%' } }],
    },
  },
  {
    type: 'kpi',
    title: '2026 市場規模',
    desc: 'KPI 卡 — 單一大數字',
    option: { value: '320', label: '2026 市場規模', unit: '億', delta: 12 },
  },
  {
    type: 'table',
    title: '市場概況',
    desc: '互動表格 — 精確數值對照',
    option: {
      columns: ['項目', '數值'],
      rows: [
        ['市場規模', '320 億'],
        ['年複合成長率', '12%'],
        ['本公司市佔', '28%'],
        ['主要競品', '競品甲 24%'],
      ],
    },
  },
]

export default function ChartGallery({ onClose }: { onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="gallery-overlay" onClick={onClose}>
      <div className="gallery-panel" onClick={(e) => e.stopPropagation()}>
        <div className="gallery-header">
          <div>
            <h2>圖表類型展示</h2>
            <span className="muted">系統支援的 {SAMPLES.length} 種圖表（範例資料）</span>
          </div>
          <button className="btn-ghost" onClick={onClose}>
            ✕ 關閉
          </button>
        </div>
        <div className="gallery-grid">
          {SAMPLES.map((s) => (
            <div className="gallery-card" key={s.type}>
              <div className="gallery-card-head">
                <span className="gallery-type">{s.type}</span>
                <span className="muted">{s.desc}</span>
              </div>
              <ChartView chartType={s.type} option={s.option} title={s.title} />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
