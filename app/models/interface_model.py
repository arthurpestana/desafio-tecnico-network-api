from typing import Any, Dict, Optional
from pydantic import BaseModel

class InterfaceModel(BaseModel):
    device: int
    name: str
    speed: Optional[int] = None
    enabled: bool = True
    type: str
    mac_address: Optional[str] = None
    custom_fields: Optional[Dict[str, Any]] = {}
    class Config:
        from_attributes = True