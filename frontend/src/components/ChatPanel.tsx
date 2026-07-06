import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { streamChat } from '../api/sse'
import type { BlockStatus, ChatEvent, ChatMessage } from '../types'

function Markdown({ text }: { text: string }) {
  return (
    <div className="md">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
    </div>
  )
}

type ChartEvent = Extract<ChatEvent, { type: 'chart' }>

interface Props {
  blockId: string
  initialMessages: ChatMessage[]
  onChart: (event: ChartEvent) => void
  onStatus: (status: BlockStatus) => void
}

interface Bubble {
  role: 'user' | 'assistant'
  content: string
}

/**
 * 區塊內對話面板：以 SSE 串流與該區塊 Agent 對話。
 * 文字增量即時顯示；收到 chart 事件回呼 onChart；done 事件更新狀態。
 */
export default function ChatPanel({ blockId, initialMessages, onChart, onStatus }: Props) {
  const [bubbles, setBubbles] = useState<Bubble[]>(
    initialMessages
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .map((m) => ({ role: m.role as 'user' | 'assistant', content: m.content })),
  )
  const [input, setInput] = useState('')
  const [partial, setPartial] = useState('')
  const [streaming, setStreaming] = useState(false)

  const send = async () => {
    const text = input.trim()
    if (!text || streaming) return
    setInput('')
    setBubbles((b) => [...b, { role: 'user', content: text }])
    setStreaming(true)
    setPartial('')
    onStatus('charting')

    let acc = ''
    try {
      await streamChat(blockId, text, (ev: ChatEvent) => {
        if (ev.type === 'text') {
          acc += ev.delta
          setPartial(acc)
        } else if (ev.type === 'chart') {
          onChart(ev)
        } else if (ev.type === 'error') {
          acc += `\n⚠️ ${ev.detail}`
          setPartial(acc)
        } else if (ev.type === 'done') {
          onStatus(ev.block_status)
        }
      })
    } catch (e) {
      acc += `\n⚠️ 連線錯誤：${(e as Error).message}`
    }

    setBubbles((b) => [...b, { role: 'assistant', content: acc || '（無回應）' }])
    setPartial('')
    setStreaming(false)
  }

  return (
    <div className="chat-panel">
      <div className="chat-log">
        {bubbles.map((b, i) => (
          <div key={i} className={`bubble ${b.role}`}>
            {b.role === 'assistant' ? <Markdown text={b.content} /> : b.content}
          </div>
        ))}
        {streaming && (
          <div className="bubble assistant streaming">
            <Markdown text={partial || '思考中…'} />
          </div>
        )}
      </div>
      <div className="chat-input">
        <input
          value={input}
          placeholder="向這個區塊的 AI 提問，例如「幫我看月營收趨勢」"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') void send()
          }}
          disabled={streaming}
        />
        <button className="btn-primary" onClick={() => void send()} disabled={streaming || !input.trim()}>
          送出
        </button>
      </div>
    </div>
  )
}
