from pydantic import BaseModel
from typing import Optional
from enum import Enum

class IpAddressStatus(str, Enum):
    active = "active"
    reserved = "reserved"
    deprecated = "deprecated"
    dhcp = "dhcp"

class IpAddressModel(BaseModel):
    address: str
    assigned_object_type: str = "dcim.interface"
    assigned_object_id: Optional[int] = None
    status: IpAddressStatus = IpAddressStatus.active
    vrf: Optional[int] = None
    tenant: Optional[int] = None
    class Config:
        from_attributes = True
        use_enum_values = True