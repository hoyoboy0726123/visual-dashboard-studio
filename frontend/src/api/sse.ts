// 對話 SSE 串流：以 fetch + ReadableStream 解析 text/event-stream
// （EventSource 不支援 POST body，故自行解析 SSE 訊框）
import type { ChatEvent } from '../types'

export async function streamChat(
  blockId: string,
  message: string,
  onEvent: (event: ChatEvent) => void,
): Promise<void> {
  const res = await fetch(`/api/blocks/${blockId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  if (!res.ok || !res.body) {
    throw new Error(`對話請求失敗（${res.status}）`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // SSE 訊框以空行分隔
    const frames = buffer.split('\n\n')
    buffer = frames.pop() ?? ''
    for (const frame of frames) {
      const dataLine = frame.split('\n').find((l) => l.startsWith('data:'))
      if (!dataLine) continue
      try {
        onEvent(JSON.parse(dataLine.slice(5).trim()) as ChatEvent)
      } catch {
        /* 忽略無法解析的訊框 */
      }
    }
  }
}
