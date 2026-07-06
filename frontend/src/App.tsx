import { useEffect } from 'react'

import DashboardCanvas from './components/DashboardCanvas'
import { useDashboardStore } from './store/dashboardStore'

export default function App() {
  const theme = useDashboardStore((s) => s.theme)

  // 主題套用到 <html data-theme>，CSS 變數隨之切換
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
  }, [theme])

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>視覺化儀表板工作室</h1>
          <span className="app-subtitle">Visual Dashboard Studio</span>
        </div>
      </header>
      <main className="app-main">
        <DashboardCanvas />
      </main>
    </div>
  )
}
