import ipaddress
import logging
from typing import Optional, Tuple, Dict, Any

from app.models.snmp_models import SNMPDevice, SNMPInterface
from app.models.device_model import DeviceModel, DeviceStatus
from app.models.interface_model import InterfaceModel
from app.models.ipAddress_model import IpAddressModel, IpAddressStatus

logger = logging.getLogger(__name__)


def get_device_ids(snmp_device: SNMPDevice) -> Tuple[Optional[int], Optional[int], Optional[int]]:

    location = snmp_device.sysLocation.lower().strip()
    name = snmp_device.sysName.lower().strip()
    descr = snmp_device.sysDescr.lower().strip()

    site_id = None
    if "data center sao paulo" in location or "escritorio sp" in location:
        site_id = 1
    elif "rio de janeiro" in location:
        site_id = 2
    elif "brasilia" in location:
        site_id = 3

    role_id = None
    if "core-router" in name:
        role_id = 1
    elif "access-switch" in name:
        role_id = 2
    elif "dist-switch" in name:
        role_id = 3
    elif "firewall" in name:
        role_id = 4
    elif "server" in name:
        role_id = 5

    device_type_id = None
    if "cisco ios xe" in descr and "catalyst" in descr:
        device_type_id = 10
    elif "junos" in descr and "ex4300" in descr:
        device_type_id = 20
    elif "arista" in descr and "7280sr" in descr:
        device_type_id = 30
    elif "huawei" in descr:
        device_type_id = 40

    logger.debug(
        f"Mapeamento SNMP -> IDs: site={site_id}, role={role_id}, type={device_type_id}"
    )

    return site_id, role_id, device_type_id


def map_snmp_to_device(
    snmp_device: SNMPDevice,
    site_id: int,
    role_id: int,
    device_type_id: int,
    mgmt_ip_id: Optional[int]
) -> DeviceModel:


    description = snmp_device.sysDescr or "Sem descrição SNMP"

    return DeviceModel(
        name=snmp_device.sysName,
        device_type=device_type_id,
        role=role_id,
        site=site_id,
        status=DeviceStatus.active,
        primary_ip4=mgmt_ip_id,
        description=description,
        custom_fields={
            "contact": snmp_device.sysContact or "Não informado",
            "objectId": snmp_device.sysObjectID,
        },
    )


def map_snmp_to_interface(snmp_iface: SNMPInterface, device_id: int) -> InterfaceModel:
    if_type = map_interface_type(snmp_iface.ifType, snmp_iface.ifSpeed)

    speed_kbps = (
        snmp_iface.ifSpeed // 1000 if snmp_iface.ifSpeed and snmp_iface.ifSpeed > 0 else None
    )

    enabled = snmp_iface.ifAdminStatus == 1

    return InterfaceModel(
        device=device_id,
        name=snmp_iface.ifDescr or f"ifIndex-{snmp_iface.ifIndex}",
        type=if_type,
        enabled=enabled,
        mac_address=snmp_iface.ifPhysAddress,
        speed=speed_kbps,
        custom_fields={
            "ifIndex": snmp_iface.ifIndex,
            "ifType_raw": snmp_iface.ifType,
        },
    )


def map_snmp_to_ipaddress(snmp_iface: SNMPInterface, interface_id: int) -> Optional[IpAddressModel]:
    if not snmp_iface.ipAddress or not snmp_iface.ipNetmask:
        logger.warning(f"Interface {snmp_iface.ifDescr}: IP ou máscara ausentes.")
        return None

    try:
        prefix_len = ipaddress.IPv4Network(f"0.0.0.0/{snmp_iface.ipNetmask}").prefixlen
        address_cidr = f"{snmp_iface.ipAddress}/{prefix_len}"
    except ValueError as e:
        logger.error(f"Máscara de rede inválida '{snmp_iface.ipNetmask}': {e}")
        return None

    return IpAddressModel(
        address=address_cidr,
        assigned_object_type="dcim.interface",
        assigned_object_id=interface_id,
        status=IpAddressStatus.active,
        vrf=1,
        tenant=1,
    )


def map_interface_type(ifType: int, ifSpeed: int) -> str:
    if ifType == 6:
        if ifSpeed == 10_000_000:
            return "10base-t"
        if ifSpeed == 100_000_000:
            return "100base-tx"
        if ifSpeed == 1_000_000_000:
            return "1000base-t"
        if ifSpeed == 10_000_000_000:
            return "10gbase-t"
        if ifSpeed == 40_000_000_000:
            return "40gbase-r"
        return "ethernet"

    if ifType == 24:
        return "software-loopback"
    if ifType == 53:
        return "virtual"

    return "other"
