import logging
from typing import Dict, List

import httpx
from fastapi import FastAPI, Depends, HTTPException
from ipaddress import IPv4Address

from app.models.snmp_models import SNMPDevice
from app.config.netbox_client import NetBoxClient
from app.services.discover_service import sync_device_to_netbox


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="NetBox Discovery API",
    description="Desafio Técnico: Network Discovery & Documentation API",
    version="1.0.0",
)

async def get_netbox_client():
    async with NetBoxClient() as client:
        yield client

@app.post(
    "/api/v1/discover",
    summary="Descobre e sincroniza dispositivos com o NetBox",
    response_description="Relatório detalhado das ações executadas para cada dispositivo.",
)
async def discover_devices(
    payload: Dict[IPv4Address, SNMPDevice],
    client: NetBoxClient = Depends(get_netbox_client),
):
    reports: List[Dict[str, str]] = []

    for mgmt_ip, device_data in payload.items():
        try:
            report = await sync_device_to_netbox(mgmt_ip, device_data, client)
            reports.append(report)

        except httpx.HTTPStatusError as e:
            details = e.response.json() if e.response and e.response.content else {"detail": str(e)}
            logger.error(
                f"Erro NetBox {e.response.status_code} ao processar {device_data.sysName}: {details}"
            )

            reports.append({
                "name": device_data.sysName,
                "status": "failed",
                "error": f"Erro da API NetBox ({e.response.status_code})",
                "details": details,
            })

        except Exception as e:
            logger.exception(f"Erro interno ao processar {device_data.sysName}: {e}")
            reports.append({
                "name": device_data.sysName,
                "status": "failed",
                "error": f"Erro interno: {str(e)}",
            })

    return {
        "status": "processamento concluído",
        "results": reports,
    }
