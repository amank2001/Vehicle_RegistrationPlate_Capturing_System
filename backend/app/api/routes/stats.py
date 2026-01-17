from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.vehicle import VehicleLog, VehicleSession
from app.schemas.vehicle import DashboardStats

router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db)
):
    """
    Get dashboard statistics
    
    Returns:
    - Total vehicles detected today
    - Active sessions (vehicles currently inside)
    - Total entries today
    - Total exits today
    - Average parking duration
    """
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    total_vehicles_today = db.query(
        func.count(func.distinct(VehicleLog.license_plate))
    ).filter(
        VehicleLog.timestamp >= today_start
    ).scalar() or 0
    
    active_sessions = db.query(
        func.count(VehicleSession.id)
    ).filter(
        VehicleSession.status == 'ACTIVE'
    ).scalar() or 0
    
    total_entries_today = db.query(
        func.count(VehicleLog.id)
    ).filter(
        and_(
            VehicleLog.timestamp >= today_start,
            VehicleLog.event_type == 'ENTRY'
        )
    ).scalar() or 0
    
    total_exits_today = db.query(
        func.count(VehicleLog.id)
    ).filter(
        and_(
            VehicleLog.timestamp >= today_start,
            VehicleLog.event_type == 'EXIT'
        )
    ).scalar() or 0
    
    avg_duration = db.query(
        func.avg(VehicleSession.duration_minutes)
    ).filter(
        and_(
            VehicleSession.entry_time >= today_start,
            VehicleSession.status == 'COMPLETED'
        )
    ).scalar()
    
    return DashboardStats(
        total_vehicles_today=total_vehicles_today,
        active_sessions=active_sessions,
        total_entries_today=total_entries_today,
        total_exits_today=total_exits_today,
        average_duration_minutes=float(avg_duration) if avg_duration else None
    )


@router.get("/hourly")
def get_hourly_stats(
    db: Session = Depends(get_db)
):
    """Get hourly statistics for today"""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Query logs grouped by hour
    hourly_data = db.query(
        func.date_trunc('hour', VehicleLog.timestamp).label('hour'),
        VehicleLog.event_type,
        func.count(VehicleLog.id).label('count')
    ).filter(
        VehicleLog.timestamp >= today_start
    ).group_by(
        func.date_trunc('hour', VehicleLog.timestamp),
        VehicleLog.event_type
    ).all()
    
    result = {}
    for hour, event_type, count in hourly_data:
        hour_str = hour.strftime('%H:00')
        if hour_str not in result:
            result[hour_str] = {'entries': 0, 'exits': 0}
        
        if event_type == 'ENTRY':
            result[hour_str]['entries'] = count
        else:
            result[hour_str]['exits'] = count
    
    return result