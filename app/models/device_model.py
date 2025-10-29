from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

class DeviceStatus(str, Enum):
    active = "active"
    offline = "offline"
    planned = "planned"
    failed = "failed"

class DeviceCustomFields(BaseModel):
    contact: str | None = None
    objectId: str | None = None

class DeviceModel(BaseModel):
    name: str
    device_type: int
    role: int
    site: int
    status: DeviceStatus = DeviceStatus.active
    primary_ip4: Optional[int] = None
    description: Optional[str] = None
    custom_fields: Optional[Dict[str, Any]] = {}
    class Config:
        from_attributes = True