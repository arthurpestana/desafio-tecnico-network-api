from pydantic import BaseModel
from typing import List, Optional

class SNMPInterface(BaseModel):
    ifIndex: int
    ifDescr: str
    ifType: int
    ifSpeed: int
    ifPhysAddress: Optional[str] = None
    ifAdminStatus: int
    ifOperStatus: int
    ipAddress: Optional[str] = None
    ipNetmask: Optional[str] = None

class SNMPDevice(BaseModel):
    sysName: str
    sysDescr: str
    sysObjectID: str
    sysUpTime: str
    sysContact: str
    sysLocation: str
    interfaces: List[SNMPInterface]