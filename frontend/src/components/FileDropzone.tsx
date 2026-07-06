import { useRef, useState } from 'react'

const ACCEPT = '.pdf,.xlsx,.xls,.docx,.csv,.txt'

interface Props {
  onFiles: (files: File[]) => void
  disabled?: boolean
}

/** 原生 HTML5 檔案拖放 + 點擊選檔（檔案拖放採原生 API，最穩定）。 */
export default function FileDropzone({ onFiles, disabled }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    if (disabled) return
    const files = Array.from(e.dataTransfer.files)
    if (files.length) onFiles(files)
  }

  return (
    <div
      className={`dropzone ${dragging ? 'drag' : ''} ${disabled ? 'disabled' : ''}`}
      onDragOver={(e) => {
        e.preventDefault()
        if (!disabled) setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept={ACCEPT}
        hidden
        onChange={(e) => {
          const files = Array.from(e.target.files ?? [])
          if (files.length) onFiles(files)
          e.target.value = ''
        }}
      />
      <div className="dropzone-icon">📄</div>
      <p>拖放檔案到這裡，或點擊選擇</p>
      <p className="muted">支援 PDF / Excel / Word / CSV / TXT</p>
    </div>
  )
}
