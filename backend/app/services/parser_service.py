"""解析服務（對應 SDD §4.2）：檔案 → Markdown（microsoft/markitdown）。

converter 可注入，方便測試在沒有 markitdown 的環境以 fake 驗證流程。
"""
from app import models
from app.repositories import repo


class ParseError(Exception):
    """markitdown 轉換失敗或格式不支援。"""


class ParserService:
    """檔案 → Markdown 轉換服務。"""

    def __init__(self, converter=None) -> None:  # noqa: ANN001
        if converter is None:
            from markitdown import MarkItDown  # 延遲匯入：未安裝時仍可匯入本模組

            converter = MarkItDown()
        self._md = converter

    def convert(self, storage_path: str) -> str:
        """把指定檔案轉為 Markdown 文字。"""
        try:
            result = self._md.convert(str(storage_path))
            return result.text_content
        except Exception as e:  # noqa: BLE001  統一包成 ParseError
            raise ParseError(str(e)) from e

    def convert_and_persist(self, file_id: str, session) -> models.BlockFile:  # noqa: ANN001
        """轉換並回寫 BlockFile 與所屬區塊狀態。

        成功 → parse_status=success、markdown_content 寫入、區塊 status=ready。
        失敗 → parse_status=failed、parse_error 記錄、區塊 status=error，並丟出 ParseError。
        """
        f = session.get(models.BlockFile, file_id)
        if f is None:
            raise ParseError(f"BlockFile 不存在：{file_id}")
        try:
            markdown = self.convert(f.storage_path)
        except ParseError as e:
            repo.update_file_parse(
                session, file_id, markdown_content=None, parse_status="failed", parse_error=str(e)
            )
            repo.update_block(session, f.block_id, status="error")
            raise
        repo.update_file_parse(
            session, file_id, markdown_content=markdown, parse_status="success", parse_error=None
        )
        repo.update_block(session, f.block_id, status="ready")
        return session.get(models.BlockFile, file_id)
