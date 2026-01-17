from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from typing import List, Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.vehicle import VehicleLog as VehicleLogModel
from app.schemas.vehicle import VehicleLog, VehicleLogCreate

router = APIRouter()


@router.get("/", response_model=List[VehicleLog])
def get_logs(
    skip: int = 0,
    limit: int = 100,
    license_plate: Optional[str] = None,
    event_type: Optional[str] = Query(None, pattern="^(ENTRY|EXIT)$"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """
    Get vehicle logs with filters
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **license_plate**: Filter by license plate
    - **event_type**: Filter by ENTRY or EXIT
    - **start_date**: Filter from this date
    - **end_date**: Filter until this date
    """
    query = db.query(VehicleLogModel)
    
    # Apply filters
    if license_plate:
        query = query.filter(VehicleLogModel.license_plate == license_plate)
    
    if event_type:
        query = query.filter(VehicleLogModel.event_type == event_type)
    
    if start_date:
        query = query.filter(VehicleLogModel.timestamp >= start_date)
    
    if end_date:
        query = query.filter(VehicleLogModel.timestamp <= end_date)
    
    # Order by most recent first
    logs = query.order_by(desc(VehicleLogModel.timestamp)).offset(skip).limit(limit).all()
    return logs


@router.get("/recent", response_model=List[VehicleLog])
def get_recent_logs(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Get most recent logs"""
    logs = db.query(VehicleLogModel).order_by(
        desc(VehicleLogModel.timestamp)
    ).limit(limit).all()
    return logs


@router.get("/today", response_model=List[VehicleLog])
def get_today_logs(
    db: Session = Depends(get_db)
):
    """Get all logs from today"""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    logs = db.query(VehicleLogModel).filter(
        VehicleLogModel.timestamp >= today_start
    ).order_by(desc(VehicleLogModel.timestamp)).all()
    return logs


@router.get("/{log_id}", response_model=VehicleLog)
def get_log(
    log_id: int,
    db: Session = Depends(get_db)
):
    """Get specific log by ID"""
    log = db.query(VehicleLogModel).filter(VehicleLogModel.id == log_id).first()
    
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    
    return log


@router.post("/", response_model=VehicleLog)
def create_log(
    log: VehicleLogCreate,
    db: Session = Depends(get_db)
):
    """Create new vehicle log (usually done automatically by ALPR)"""
    db_log = VehicleLogModel(**log.model_dump())
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log