"""範例素材路由（對應 SDD §5.2）。"""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_session
from app.repositories import repo
from app.routers.files import get_parser, ingest_file
from app.services.parser_service import ParserService

# backend/samples
SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"

router = APIRouter(prefix="/api", tags=["samples"])


@router.get("/samples", response_model=list[schemas.SampleOut])
def list_samples():
    if not SAMPLES_DIR.exists():
        return []
    return [
        schemas.SampleOut(id=p.name, filename=p.name)
        for p in sorted(SAMPLES_DIR.iterdir())
        if p.is_file()
    ]


@router.post("/blocks/{block_id}/samples/{sample_id}", response_model=schemas.FileUploadResponse)
def load_sample(
    block_id: str,
    sample_id: str,
    session: Session = Depends(get_session),
    parser: ParserService = Depends(get_parser),
):
    block = repo.get_block(session, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="找不到此區塊")
    # 防路徑穿越：只接受 SAMPLES_DIR 底下的單一檔名
    src = (SAMPLES_DIR / sample_id).resolve()
    if src.parent != SAMPLES_DIR.resolve() or not src.is_file():
        raise HTTPException(status_code=404, detail="找不到範例檔")
    repo.update_block(session, block_id, status="parsing")
    ingest_file(session, block_id, src.read_bytes(), src.name, parser)
    block = repo.get_block(session, block_id)
    return schemas.FileUploadResponse(
        block_id=block_id,
        files=[schemas.BlockFileOut.model_validate(f) for f in repo.get_block_files(session, block_id)],
        block_status=block.status,
    )
