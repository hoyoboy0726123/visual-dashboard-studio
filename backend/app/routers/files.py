"""檔案上傳與解析路由（對應 SDD §5.2 `POST /api/blocks/{id}/files`）。

上傳同步觸發 markitdown 解析（convert_and_persist）。
`get_parser` 以依賴注入方式提供 ParserService，測試可覆寫為 fake converter。
`ingest_file` 供本檔與 samples 路由共用。
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_session
from app.repositories import repo
from app.services import upload_service
from app.services.parser_service import ParseError, ParserService

router = APIRouter(prefix="/api/blocks", tags=["files"])


def get_parser() -> ParserService:
    """預設使用真實 markitdown；測試以 dependency_overrides 覆寫。"""
    return ParserService()


def ingest_file(
    session: Session,
    block_id: str,
    content: bytes,
    filename: str,
    parser: ParserService,
) -> models.BlockFile:
    """驗證落地 → 建 BlockFile → 解析回寫。解析失敗不拋出（狀態已記錄於 BlockFile）。"""
    try:
        rec = upload_service.save_upload(content, filename)
    except (upload_service.UnsupportedFileType, upload_service.FileTooLarge) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    f = repo.add_file(
        session,
        block_id,
        filename=rec["filename"],
        filetype=rec["filetype"],
        storage_path=rec["storage_path"],
        size_bytes=rec["size_bytes"],
    )
    try:
        parser.convert_and_persist(f.id, session)
    except ParseError:
        pass  # parse_status/parse_error 已寫入，區塊狀態轉 error
    return f


@router.post("/{block_id}/files", response_model=schemas.FileUploadResponse)
async def upload_files(
    block_id: str,
    files: list[UploadFile],
    session: Session = Depends(get_session),
    parser: ParserService = Depends(get_parser),
):
    block = repo.get_block(session, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="找不到此區塊")
    repo.update_block(session, block_id, status="parsing")
    for uf in files:
        content = await uf.read()
        ingest_file(session, block_id, content, uf.filename or "unnamed", parser)
    block = repo.get_block(session, block_id)
    return schemas.FileUploadResponse(
        block_id=block_id,
        files=[schemas.BlockFileOut.model_validate(f) for f in repo.get_block_files(session, block_id)],
        block_status=block.status,
    )
