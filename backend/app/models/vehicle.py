from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Vehicle(Base):
    """Vehicle master table - stores unique vehicles"""
    __tablename__ = "vehicles"
    
    id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String(20), unique=True, nullable=False, index=True)
    first_seen = Column(DateTime(timezone=True), server_default=func.now())
    last_seen = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    logs = relationship("VehicleLog", back_populates="vehicle", cascade="all, delete-orphan")
    sessions = relationship("VehicleSession", back_populates="vehicle", cascade="all, delete-orphan")


class VehicleLog(Base):
    """Entry/Exit event logs"""
    __tablename__ = "vehicle_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String(20), ForeignKey("vehicles.license_plate"), nullable=False)
    event_type = Column(String(10), nullable=False)  # 'ENTRY' or 'EXIT'
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    image_path = Column(String(255), nullable=True)
    confidence = Column(Float, nullable=True)
    camera_id = Column(String(50), nullable=True)
    
    vehicle = relationship("Vehicle", back_populates="logs")
    
    __table_args__ = (
        Index('idx_logs_plate_timestamp', 'license_plate', 'timestamp'),
    )


class VehicleSession(Base):
    """Vehicle parking sessions - tracks entry-exit pairs"""
    __tablename__ = "vehicle_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String(20), ForeignKey("vehicles.license_plate"), nullable=False)
    entry_time = Column(DateTime(timezone=True), nullable=False)
    exit_time = Column(DateTime(timezone=True), nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    status = Column(String(20), default='ACTIVE', index=True)  # 'ACTIVE' or 'COMPLETED'
    
    vehicle = relationship("Vehicle", back_populates="sessions")
    
    __table_args__ = (
        Index('idx_sessions_status_entry', 'status', 'entry_time'),
        Index('idx_sessions_plate_status', 'license_plate', 'status'),
    )