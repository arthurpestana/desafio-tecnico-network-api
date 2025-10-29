import httpx
import logging
from typing import Optional, Dict, Any

from app.config import settings
from app.models.device_model import DeviceModel
from app.models.interface_model import InterfaceModel
from app.models.ipAddress_model import IpAddressModel

logger = logging.getLogger(__name__)

class NetBoxClient:

    def __init__(self):
        base = settings.NETBOX_URL.rstrip("/")
        self.base_url = f"{base}/api"
        self.headers = {
            "Authorization": f"Token {settings.NETBOX_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self.client: Optional[httpx.AsyncClient] = None


    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=15.0
        )
        return self


    async def __aexit__(self, exc_type, exc, tb):
        if self.client:
            await self.client.aclose()


    async def get_device_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        try:
            response = await self.client.get("/dcim/devices/", params={"name": name})
            response.raise_for_status()
            data = response.json()

            return data["results"][0] if data["count"] > 0 else None
        except httpx.HTTPStatusError as e:
            logger.error(f"Falha ao buscar dispositivo '{name}': {e.response.text}")
            return None


    async def create_device(self, device_data: DeviceModel) -> Dict[str, Any]:
        payload = device_data.model_dump(exclude_unset=True)

        try:
            response = await self.client.post("/dcim/devices/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao criar device '{payload.get('name')}': {e.response.text}")
            raise


    async def update_device(self, device_id: int, device_data: DeviceModel) -> Dict[str, Any]:
        payload = device_data.model_dump(exclude_unset=True)

        try:
            response = await self.client.patch(f"/dcim/devices/{device_id}/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao atualizar device ID {device_id}: {e.response.text}")
            raise


    async def get_interface_by_name(self, device_id: int, name: str) -> Optional[Dict[str, Any]]:
        try:
            response = await self.client.get("/dcim/interfaces/", params={"device_id": device_id, "name": name})
            response.raise_for_status()
            data = response.json()

            return data["results"][0] if data["count"] > 0 else None
        except httpx.HTTPStatusError as e:
            logger.warning(f"Falha ao buscar interface '{name}' no device {device_id}: {e.response.text}")
            return None


    async def create_interface(self, interface_data: InterfaceModel) -> Dict[str, Any]:
        payload = interface_data.model_dump(exclude_unset=True)

        try:
            response = await self.client.post("/dcim/interfaces/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao criar interface '{payload.get('name')}': {e.response.text}")
            raise


    async def update_interface(self, interface_id: int, interface_data: InterfaceModel) -> Dict[str, Any]:
        payload = interface_data.model_dump(exclude_unset=True)

        try:
            response = await self.client.patch(f"/dcim/interfaces/{interface_id}/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao atualizar interface ID {interface_id}: {e.response.text}")
            raise


    async def get_ip_address(self, address_cidr: str) -> Optional[Dict[str, Any]]:
        try:
            response = await self.client.get("/ipam/ip-addresses/", params={"address": address_cidr})
            response.raise_for_status()
            data = response.json()

            return data["results"][0] if data["count"] > 0 else None
        except httpx.HTTPStatusError as e:
            logger.warning(f"Falha ao buscar IP '{address_cidr}': {e.response.text}")
            return None


    async def create_ip_address(self, ip_data: IpAddressModel) -> Dict[str, Any]:
        payload = ip_data.model_dump(exclude_unset=True)

        try:
            response = await self.client.post("/ipam/ip-addresses/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao criar IP '{payload.get('address')}': {e.response.text}")
            raise


    async def update_ip_address(self, ip_id: int, ip_data: IpAddressModel) -> Dict[str, Any]:
        payload = ip_data.model_dump(exclude_unset=True, exclude={"address"})

        try:
            response = await self.client.patch(f"/ipam/ip-addresses/{ip_id}/", json=payload)
            response.raise_for_status()

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Erro ao atualizar IP ID {ip_id}: {e.response.text}")
            raise
