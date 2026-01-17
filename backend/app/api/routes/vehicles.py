from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.vehicle import Vehicle as VehicleModel
from app.schemas.vehicle import Vehicle, VehicleCreate, VehicleWithLogs, VehicleWithSessions

router = APIRouter()


@router.get("/", response_model=List[Vehicle])
def get_vehicles(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all vehicles with pagination"""
    vehicles = db.query(VehicleModel).offset(skip).limit(limit).all()
    return vehicles


@router.get("/{license_plate}", response_model=VehicleWithLogs)
def get_vehicle(
    license_plate: str,
    db: Session = Depends(get_db)
):
    """Get vehicle by license plate with logs"""
    vehicle = db.query(VehicleModel).filter(
        VehicleModel.license_plate == license_plate
    ).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    
    return vehicle


@router.get("/{license_plate}/sessions", response_model=VehicleWithSessions)
def get_vehicle_sessions(
    license_plate: str,
    db: Session = Depends(get_db)
):
    """Get vehicle with all sessions"""
    vehicle = db.query(VehicleModel).filter(
        VehicleModel.license_plate == license_plate
    ).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    
    return vehicle


@router.post("/", response_model=Vehicle)
def create_vehicle(
    vehicle: VehicleCreate,
    db: Session = Depends(get_db)
):
    """Create new vehicle (usually done automatically by ALPR)"""
    existing = db.query(VehicleModel).filter(
        VehicleModel.license_plate == vehicle.license_plate
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Vehicle already exists")
    
    db_vehicle = VehicleModel(**vehicle.model_dump())
    db.add(db_vehicle)
    db.commit()
    db.refresh(db_vehicle)
    return db_vehicle


@router.delete("/{license_plate}")
def delete_vehicle(
    license_plate: str,
    db: Session = Depends(get_db)
):
    """Delete vehicle and all associated data"""
    vehicle = db.query(VehicleModel).filter(
        VehicleModel.license_plate == license_plate
    ).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    
    db.delete(vehicle)
    db.commit()
    return {"message": "Vehicle deleted successfully"}