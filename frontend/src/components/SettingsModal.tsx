import { useEffect, useState } from 'react'

import { api } from '../api/client'
import type { SettingsInfo } from '../types'

export default function SettingsModal({ onClose }: { onClose: () => void }) {
  const [info, setInfo] = useState<SettingsInfo | null>(null)
  const [apiKey, setApiKey] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [busy, setBusy] = useState(false)
  const [testMsg, setTestMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [saveMsg, setSaveMsg] = useState<string | null>(null)

  useEffect(() => {
    api.getSettings().then(setInfo).catch(() => undefined)
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const handleTest = async () => {
    setBusy(true)
    setTestMsg(null)
    setSaveMsg(null)
    try {
      const r = await api.testSettings({ google_api_key: apiKey.trim() || undefined })
      setTestMsg({ ok: r.ok, text: r.detail })
    } catch (e) {
      setTestMsg({ ok: false, text: (e as Error).message })
    } finally {
      setBusy(false)
    }
  }

  const handleSave = async () => {
    if (!apiKey.trim()) {
      setSaveMsg('請先輸入 API 金鑰')
      return
    }
    setBusy(true)
    setSaveMsg(null)
    try {
      const updated = await api.updateSettings({ google_api_key: apiKey.trim() })
      setInfo(updated)
      setApiKey('')
      setSaveMsg('✅ 已儲存並套用（無需重啟，立即生效）')
    } catch (e) {
      setSaveMsg('儲存失敗：' + (e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="gallery-overlay" onClick={onClose}>
      <div className="settings-panel" onClick={(e) => e.stopPropagation()}>
        <div className="gallery-header">
          <div>
            <h2>API 設定</h2>
            <span className="muted">設定 Google Gemma 的 API 金鑰</span>
          </div>
          <button className="btn-ghost" onClick={onClose}>
            ✕ 關閉
          </button>
        </div>

        <div className="settings-row">
          <span className="muted">目前狀態：</span>
          {info?.google_api_key_set ? (
            <span className="status-ready settings-badge">已設定（{info.google_api_key_masked}）</span>
          ) : (
            <span className="status-error settings-badge">尚未設定</span>
          )}
          {info && <span className="muted">模型：{info.llm_model}</span>}
        </div>

        <label className="settings-label">API 金鑰</label>
        <div className="settings-key-row">
          <input
            className="settings-input"
            type={showKey ? 'text' : 'password'}
            placeholder="貼上你的 Google API 金鑰（AIza...）"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
          />
          <button className="btn-ghost" onClick={() => setShowKey((v) => !v)} type="button">
            {showKey ? '隱藏' : '顯示'}
          </button>
        </div>

        <div className="settings-actions">
          <button className="btn-ghost" onClick={() => void handleTest()} disabled={busy}>
            🔌 測試連線
          </button>
          <button className="btn-primary" onClick={() => void handleSave()} disabled={busy}>
            儲存
          </button>
          {busy && <span className="muted">處理中…</span>}
        </div>

        {testMsg && (
          <p className={testMsg.ok ? 'settings-ok' : 'error-text'}>
            {testMsg.ok ? '✅ ' : '⚠️ '}
            {testMsg.text}
          </p>
        )}
        {saveMsg && <p className={saveMsg.startsWith('✅') ? 'settings-ok' : 'error-text'}>{saveMsg}</p>}

        <div className="settings-help">
          <h3>如何取得 API 金鑰？</h3>
          <ol>
            <li>
              前往 Google AI Studio：{' '}
              <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">
                https://aistudio.google.com/apikey
              </a>
            </li>
            <li>以 Google 帳號登入。</li>
            <li>點「Create API key（建立 API 金鑰）」。</li>
            <li>複製產生的金鑰（AIza 開頭），貼到上方欄位。</li>
            <li>先按「測試連線」確認可用，再按「儲存」。</li>
          </ol>
          <p className="muted">金鑰只會存到後端本機的 .env，不會上傳或外流。</p>
        </div>
      </div>
    </div>
  )
}
