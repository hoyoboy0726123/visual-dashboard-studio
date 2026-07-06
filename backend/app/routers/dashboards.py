"""儀表板路由（對應 SDD §5.2）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_session
from app.repositories import repo

router = APIRouter(prefix="/api/dashboards", tags=["dashboards"])


@router.post("", response_model=schemas.DashboardOut)
def create_dashboard(body: schemas.DashboardCreate, session: Session = Depends(get_session)):
    return repo.create_dashboard(session, body.name)


@router.get("/{dashboard_id}", response_model=schemas.DashboardOut)
def get_dashboard(dashboard_id: str, session: Session = Depends(get_session)):
    d = repo.get_dashboard(session, dashboard_id)
    if d is None:
        raise HTTPException(status_code=404, detail="找不到此儀表板")
    return d


@router.put("/{dashboard_id}/layout", response_model=schemas.DashboardOut)
def update_layout(
    dashboard_id: str, body: schemas.LayoutUpdate, session: Session = Depends(get_session)
):
    d = repo.update_layout(session, dashboard_id, body.layout_json)
    if d is None:
        raise HTTPException(status_code=404, detail="找不到此儀表板")
    return d
