import logging
from typing import Dict, Any, Optional
from ipaddress import IPv4Address

from app.config.netbox_client import NetBoxClient
from app.models.snmp_models import SNMPDevice
from app.models.ipAddress_model import IpAddressModel
import app.mappers as mappers

logger = logging.getLogger(__name__)


async def sync_device_to_netbox(
    mgmt_ip: IPv4Address,
    snmp_device: SNMPDevice,
    client: NetBoxClient
) -> Dict[str, Any]:

    report = {"name": snmp_device.sysName, "status": "pending", "actions": []}

    try:

        site_id, role_id, device_type_id = mappers.get_device_ids(snmp_device)
        if not all([site_id, role_id, device_type_id]):
            msg = "Falha no mapeamento: Site, Role ou DeviceType não encontrados."
            logger.error(f"[{snmp_device.sysName}] {msg}")
            return {"name": snmp_device.sysName, "status": "failed", "error": msg, "actions": []}


        mgmt_ip_id: Optional[int] = None
        mgmt_iface = next(
            (iface for iface in snmp_device.interfaces if iface.ipAddress == str(mgmt_ip)),
            None
        )

        if mgmt_iface and mgmt_iface.ipNetmask:
            ip_payload = mappers.map_snmp_to_ipaddress(mgmt_iface, interface_id=0)
            if ip_payload:
                ip_payload.assigned_object_id = None
                existing_ip = await client.get_ip_address(ip_payload.address)

                if existing_ip:
                    mgmt_ip_id = existing_ip["id"]
                    report["actions"].append(f"IP de Gerência {ip_payload.address} encontrado (ID: {mgmt_ip_id}).")
                else:
                    new_ip = await client.create_ip_address(ip_payload)
                    mgmt_ip_id = new_ip["id"]
                    report["actions"].append(f"IP de Gerência {ip_payload.address} criado (ID: {mgmt_ip_id}).")


        device_payload = mappers.map_snmp_to_device(
            snmp_device, site_id, role_id, device_type_id, mgmt_ip_id
        )

        existing_device = await client.get_device_by_name(device_payload.name)
        if existing_device:
            device_id = existing_device["id"]
            update_payload = device_payload.model_copy(
                update={"description": device_payload.description, "primary_ip4": mgmt_ip_id}
            )
            await client.update_device(device_id, update_payload)
            report["actions"].append(f"Dispositivo existente atualizado (ID: {device_id}).")
        else:
            new_device = await client.create_device(device_payload)
            device_id = new_device["id"]
            report["actions"].append(f"Novo dispositivo criado (ID: {device_id}).")


        for snmp_iface in snmp_device.interfaces:
            if_payload = mappers.map_snmp_to_interface(snmp_iface, device_id)

            existing_iface = await client.get_interface_by_name(device_id, if_payload.name)
            iface_id = None
            if existing_iface:
                iface_id = existing_iface["id"]
                await client.update_interface(iface_id, if_payload)
                report["actions"].append(f"Interface {if_payload.name} atualizada.")
            else:
                new_iface = await client.create_interface(if_payload)
                iface_id = new_iface["id"]
                report["actions"].append(f"Interface {if_payload.name} criada.")

            ip_payload = mappers.map_snmp_to_ipaddress(snmp_iface, iface_id)
            if not ip_payload:
                continue

            existing_ip = await client.get_ip_address(ip_payload.address)
            if existing_ip:
                await client.update_ip_address(existing_ip["id"], ip_payload)
                report["actions"].append(
                    f"IP {ip_payload.address} atualizado e vinculado à interface {if_payload.name}."
                )
            else:
                await client.create_ip_address(ip_payload)
                report["actions"].append(
                    f"IP {ip_payload.address} criado e vinculado à interface {if_payload.name}."
                )

        report["status"] = "success"
        logger.info(f"[{snmp_device.sysName}] Sincronização concluída com sucesso.")
        return report

    except Exception as e:
        logger.exception(f"Erro inesperado ao sincronizar {snmp_device.sysName}: {e}")
        report["status"] = "failed"
        report["error"] = str(e)
        return report
