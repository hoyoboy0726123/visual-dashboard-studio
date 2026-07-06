"""區塊路由（對應 SDD §5.2）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_session
from app.repositories import repo

router = APIRouter(prefix="/api/blocks", tags=["blocks"])


@router.post("", response_model=schemas.BlockOut)
def create_block(body: schemas.BlockCreate, session: Session = Depends(get_session)):
    if repo.get_dashboard(session, body.dashboard_id) is None:
        raise HTTPException(status_code=404, detail="找不到所屬儀表板")
    return repo.create_block(session, body.dashboard_id, body.title)


@router.get("/{block_id}", response_model=schemas.BlockDetailOut)
def get_block(block_id: str, session: Session = Depends(get_session)):
    b = repo.get_block(session, block_id)
    if b is None:
        raise HTTPException(status_code=404, detail="找不到此區塊")
    active = repo.get_active_chart(session, block_id)
    return schemas.BlockDetailOut(
        id=b.id,
        dashboard_id=b.dashboard_id,
        title=b.title,
        status=b.status,
        position_json=b.position_json,
        created_at=b.created_at,
        files=[schemas.BlockFileOut.model_validate(f) for f in repo.get_block_files(session, block_id)],
        messages=[schemas.ChatMessageOut.model_validate(m) for m in repo.get_messages(session, block_id)],
        active_chart=schemas.ChartSpecOut.model_validate(active) if active else None,
    )


@router.patch("/{block_id}", response_model=schemas.BlockOut)
def update_block(block_id: str, body: schemas.BlockUpdate, session: Session = Depends(get_session)):
    b = repo.update_block(
        session, block_id, title=body.title, position_json=body.position_json, status=body.status
    )
    if b is None:
        raise HTTPException(status_code=404, detail="找不到此區塊")
    return b


@router.delete("/{block_id}", response_model=schemas.StatusResponse)
def delete_block(block_id: str, session: Session = Depends(get_session)):
    if not repo.delete_block(session, block_id):
        raise HTTPException(status_code=404, detail="找不到此區塊")
    return schemas.StatusResponse(detail="已刪除")
