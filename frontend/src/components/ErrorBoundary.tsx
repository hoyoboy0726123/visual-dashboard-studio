import { Component, type ReactNode } from 'react'

interface Props {
  children: ReactNode
  label?: string
  onDelete?: () => void
}

interface State {
  hasError: boolean
}

/**
 * 區塊層級的錯誤邊界：單一區塊渲染出錯時只顯示該區塊失敗，
 * 不會讓整個儀表板變空白（符合區塊獨立原則）。
 */
export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: unknown) {
    console.error('區塊渲染錯誤：', error)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="block-card">
          <div className="block-header static">
            <span className="block-title">{this.props.label ?? '區塊'}（載入失敗）</span>
            {this.props.onDelete && (
              <div className="block-actions">
                <button onClick={this.props.onDelete} title="刪除此區塊">
                  🗑️
                </button>
              </div>
            )}
          </div>
          <div className="block-body">
            <p className="error-text">此區塊載入失敗，可按右上角 🗑️ 刪除後重建，或重新整理頁面。</p>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
