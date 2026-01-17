from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.models.vehicle import VehicleSession as VehicleSessionModel
from app.schemas.vehicle import VehicleSession, VehicleSessionCreate, VehicleSessionUpdate

router = APIRouter()


@router.get("/", response_model=List[VehicleSession])
def get_sessions(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = Query(None, pattern="^(ACTIVE|COMPLETED)$"),
    license_plate: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get vehicle sessions with filters
    
    - **skip**: Number of records to skip
    - **limit**: Maximum number of records
    - **status**: Filter by ACTIVE or COMPLETED
    - **license_plate**: Filter by license plate
    """
    query = db.query(VehicleSessionModel)
    
    if status:
        query = query.filter(VehicleSessionModel.status == status)
    
    if license_plate:
        query = query.filter(VehicleSessionModel.license_plate == license_plate)
    
    sessions = query.order_by(desc(VehicleSessionModel.entry_time)).offset(skip).limit(limit).all()
    return sessions


@router.get("/active", response_model=List[VehicleSession])
def get_active_sessions(
    db: Session = Depends(get_db)
):
    """Get all currently active sessions (vehicles inside)"""
    sessions = db.query(VehicleSessionModel).filter(
        VehicleSessionModel.status == 'ACTIVE'
    ).order_by(desc(VehicleSessionModel.entry_time)).all()
    return sessions


@router.get("/{session_id}", response_model=VehicleSession)
def get_session(
    session_id: int,
    db: Session = Depends(get_db)
):
    """Get specific session by ID"""
    session = db.query(VehicleSessionModel).filter(
        VehicleSessionModel.id == session_id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return session


@router.post("/", response_model=VehicleSession)
def create_session(
    session: VehicleSessionCreate,
    db: Session = Depends(get_db)
):
    """Create new session (usually done automatically on vehicle entry)"""
    db_session = VehicleSessionModel(**session.model_dump())
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session


@router.patch("/{session_id}", response_model=VehicleSession)
def update_session(
    session_id: int,
    session_update: VehicleSessionUpdate,
    db: Session = Depends(get_db)
):
    """Update session (usually to mark exit time)"""
    db_session = db.query(VehicleSessionModel).filter(
        VehicleSessionModel.id == session_id
    ).first()
    
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    update_data = session_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_session, key, value)
    
    if db_session.exit_time and db_session.entry_time:
        duration = db_session.exit_time - db_session.entry_time
        db_session.duration_minutes = int(duration.total_seconds() / 60)
        db_session.status = 'COMPLETED'
    
    db.commit()
    db.refresh(db_session)
    return db_session