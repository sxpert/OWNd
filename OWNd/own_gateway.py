from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from .discovery import find_gateways_as_dataclass, get_gateway_as_dataclass, get_port, GatewayInfo

DEFAULT_PASSWORD = "12345"

class UnableToDiscoverGateways(Exception):
    pass

class GatewayNotFound(Exception):
    pass


class OWNGateway:

    # gateway type and address
    _log_id: str

    address: str | None
    _password: str | None

    def __init__(self: OWNGateway, discovery_info: GatewayInfo | dict[str, Any]) -> None:
        # Attributes potentially provided by user

        if isinstance(discovery_info, dict):
            discovery_info = GatewayInfo.from_dict(discovery_info)

        self.address = discovery_info.address
        if discovery_info.password:
            self._password = discovery_info.password
        else:
            self._password = None
        
        # Attributes retrieved from SSDP discovery
        self.ssdp_location = discovery_info.ssdp_location
        self.ssdp_st       = discovery_info.ssdp_st
        
        # Attributes retrieved from UPnP device description
        self.device_type = discovery_info.deviceType
        self.friendly_name = discovery_info.friendlyName
        if discovery_info.manufacturer:
            self.manufacturer = discovery_info.manufacturer
        else:
            self.manufacturer = "BTicino S.p.A."
            
        if discovery_info.manufacturerURL:
            self.manufacturer_url = discovery_info.manufacturerURL
        else:
            self.manufacturer_url = "http://www.bticino.it"

        if discovery_info.modelName:
            self.model_name = discovery_info.modelName
        else:
            self.model_name = "Unknown model"

        self.model_number = discovery_info.modelNumber
        
        # self.presentationURL = (
        #     discovery_info["presentationURL"]
        #     if "presentationURL" in discovery_info
        #     else None
        # )
        self.serial_number = discovery_info.serialNumber
        
        self.udn = discovery_info.UDN
        # Attributes retrieved from SOAP service control
        self.port = discovery_info.port

        self._update_log_id()

    def _update_log_id(self) -> None:
        self._log_id = f"[{self.model_name} gateway - {self.host}]"

    @property
    def _serial(self) -> str:
        if hasattr(self, 'serial_number'):
            if not isinstance(self.serial_number, str):
                raise ValueError(f"Gateway serial number is not a string ({self.serial_number})")
            return self.serial_number
        return ''

    @property
    def unique_id(self) -> str:
        return self._serial

    @unique_id.setter
    def unique_id(self, unique_id: str) -> None:
        self.serial_number = unique_id

    @property
    def host(self) -> str:
        if self.address is None:
            raise ValueError("Gateway address not set")
        return self.address

    @host.setter
    def host(self, host: str) -> None:
        self.address = host

    @property
    def firmware(self) -> str:
        if hasattr(self, 'model_number'):
            if not isinstance(self.model_number, str):
                raise ValueError(f"Gateway model number is not a string ({self.model_number})")
            return self.model_number
        return ''

    @firmware.setter
    def firmware(self, firmware: str) -> None:
        self.model_number = firmware

    @property
    def serial(self) -> str:
        return self._serial

    @serial.setter
    def serial(self, serial: str) -> None:
        self.serial_number = serial

    @property
    def password(self) -> str | None:
        return self._password

    @password.setter
    def password(self, password: str) -> None:
        self._password = password

    @property
    def log_id(self) -> str:
        return self._log_id

    @log_id.setter
    def log_id(self, id: str) -> None:
        self._log_id = id

    @classmethod
    async def get_first_available_gateway(cls, password: str | None = None):
        local_gateways = await find_gateways_as_dataclass()
        if not local_gateways:
            raise UnableToDiscoverGateways()
        local_gateways[0].password = password
        return cls(local_gateways[0])

    @classmethod
    async def find_from_address(cls, address: str | None) -> OWNGateway | None:
        if address is None:
            return None
        gi = await get_gateway_as_dataclass(address)
        if gi is None:
            return None
        return cls(gi)

    def apply_user_fields(self, info: GatewayInfo) -> None:
        if info.password is not None:
            self.password = info.password
        if info.serialNumber is not None:
            self.serial_number = info.serialNumber
        # add UDN / friendlyName / etc. only if they're user-supplyable in your API
        
        if info.UDN is not None:
            self.udn = info.UDN

        # defaults from from_dict — intended to apply here
        if info.manufacturer is not None:
            self.manufacturer = info.manufacturer
        if info.manufacturerURL is not None:
            self.manufacturer_url = info.manufacturerURL
            
        _u_log_id = False
        if info.modelName is not None:
            self.model_name = info.modelName
            _u_log_id = True
        if info.modelNumber is not None:
            self.model_number = info.modelNumber
            _u_log_id = True
        if _u_log_id:
            self._update_log_id()
            
        if info.friendlyName is not None:
            self.friendly_name = info.friendlyName
        if info.deviceType is not None:
            self.device_type = info.deviceType

    @classmethod
    async def build_from_discovery_info(cls: type[OWNGateway], discovery_info: GatewayInfo | dict[str, Any]) -> OWNGateway:

        if isinstance(discovery_info, dict):
            discovery_info = GatewayInfo.from_dict(discovery_info)
        
        if discovery_info.address is None and discovery_info.ssdp_location is not None:
            _address = urlparse(discovery_info.ssdp_location).hostname
            if _address is None:
                raise ValueError(f"Invalid hostname in ssdp_location '{discovery_info.ssdp_location}'")
            if isinstance(_address, bytes):
                _address = _address.decode()
            discovery_info.address = _address

        if discovery_info.port is None:
            if discovery_info.ssdp_location is not None:
                discovery_info.port = await get_port(discovery_info.ssdp_location)
            elif discovery_info.address is not None:
                gw = await cls.find_from_address(discovery_info.address)
                if gw is None:
                    raise GatewayNotFound(discovery_info.address)
                gw.apply_user_fields(discovery_info)
                return gw
            else:
                gw = await cls.get_first_available_gateway(password=discovery_info.password)
                gw.apply_user_fields(discovery_info)
                return gw

        return cls(discovery_info)
