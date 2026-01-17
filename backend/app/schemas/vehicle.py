from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class VehicleBase(BaseModel):
    license_plate: str = Field(..., min_length=1, max_length=20)


class VehicleCreate(VehicleBase):
    pass


class Vehicle(VehicleBase):
    id: int
    first_seen: datetime
    last_seen: datetime
    
    model_config = ConfigDict(from_attributes=True)


class VehicleLogBase(BaseModel):
    license_plate: str = Field(..., min_length=1, max_length=20)
    event_type: str = Field(..., pattern="^(ENTRY|EXIT)$")
    camera_id: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class VehicleLogCreate(VehicleLogBase):
    image_path: Optional[str] = None


class VehicleLog(VehicleLogBase):
    id: int
    timestamp: datetime
    image_path: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class VehicleSessionBase(BaseModel):
    license_plate: str = Field(..., min_length=1, max_length=20)


class VehicleSessionCreate(VehicleSessionBase):
    entry_time: datetime


class VehicleSessionUpdate(BaseModel):
    exit_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(ACTIVE|COMPLETED)$")


class VehicleSession(VehicleSessionBase):
    id: int
    entry_time: datetime
    exit_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: str
    
    model_config = ConfigDict(from_attributes=True)


class VehicleWithLogs(Vehicle):
    logs: List[VehicleLog] = []


class VehicleWithSessions(Vehicle):
    sessions: List[VehicleSession] = []


# Detection Event Schema (for WebSocket)
class DetectionEvent(BaseModel):
    license_plate: str
    event_type: str  # 'ENTRY' or 'EXIT'
    timestamp: datetime
    confidence: float
    camera_id: str
    image_url: Optional[str] = None


class DashboardStats(BaseModel):
    total_vehicles_today: int
    active_sessions: int
    total_entries_today: int
    total_exits_today: int
    average_duration_minutes: Optional[float] = None


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    data: List[VehicleLog | VehicleSession]