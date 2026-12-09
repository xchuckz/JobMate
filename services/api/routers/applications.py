import csv
import io
import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import Application, ApplicationEvent, User
from ..schemas import ApplicationCreate, ApplicationUpdate, ApplicationResponse
from .auth import get_current_user

router = APIRouter(prefix="/applications", tags=["Application Tracker"])


@router.get("", response_model=List[ApplicationResponse])
def list_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = db.query(Application).filter(Application.user_id == user.id).order_by(Application.created_at.desc()).all()
    return [ApplicationResponse.model_validate(a) for a in apps]


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    req: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = Application(
        user_id=user.id,
        company=req.company,
        role=req.role,
        jd_id=req.jd_id,
        resume_id=req.resume_id,
        status=req.status or "wishlist",
        applied_on=req.applied_on,
        followup_on=req.followup_on,
        notes=req.notes,
    )
    db.add(app)
    db.commit()
    db.refresh(app)

    # Record initial event
    event = ApplicationEvent(application_id=app.id, from_status=None, to_status=app.status)
    db.add(event)
    db.commit()

    return ApplicationResponse.model_validate(app)


@router.get("/{app_id}", response_model=ApplicationResponse)
def get_application(app_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return ApplicationResponse.model_validate(app)


@router.patch("/{app_id}", response_model=ApplicationResponse)
def update_application(
    app_id: str,
    req: ApplicationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    old_status = app.status
    if req.company is not None:
        app.company = req.company
    if req.role is not None:
        app.role = req.role
    if req.applied_on is not None:
        app.applied_on = req.applied_on
    if req.followup_on is not None:
        app.followup_on = req.followup_on
    if req.notes is not None:
        app.notes = req.notes
    if req.status is not None and req.status != old_status:
        app.status = req.status
        # FR-TRK-2: Record status transition event
        event = ApplicationEvent(application_id=app.id, from_status=old_status, to_status=req.status)
        db.add(event)

    db.commit()
    db.refresh(app)
    return ApplicationResponse.model_validate(app)


@router.patch("/{app_id}/status", response_model=ApplicationResponse)
def update_application_status(
    app_id: str,
    new_status: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Kanban drag-and-drop status update (FR-TRK-2)."""
    app = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    old_status = app.status
    if old_status != new_status:
        app.status = new_status
        event = ApplicationEvent(application_id=app.id, from_status=old_status, to_status=new_status)
        db.add(event)
        db.commit()
        db.refresh(app)

    return ApplicationResponse.model_validate(app)


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(app_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id, Application.user_id == user.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    db.delete(app)
    db.commit()
    return None


@router.get("/export/csv")
def export_applications_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-TRK-5: CSV export of applications."""
    apps = db.query(Application).filter(Application.user_id == user.id).order_by(Application.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Company",
            "Role",
            "Status",
            "Applied On",
            "Follow-up On",
            "Notes",
            "Created At",
        ]
    )

    for a in apps:
        writer.writerow(
            [
                a.id,
                a.company,
                a.role,
                a.status,
                a.applied_on.isoformat() if a.applied_on else "",
                a.followup_on.isoformat() if a.followup_on else "",
                a.notes or "",
                a.created_at.isoformat() if a.created_at else "",
            ]
        )

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=applications_{datetime.date.today()}.csv"},
    )
