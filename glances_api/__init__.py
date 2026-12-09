"""Client to interact with the Glances API."""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import timedelta
from typing import Any

import httpx

from . import exceptions

_LOGGER = logging.getLogger(__name__)


def _unwrap_v5(data: dict[str, Any]) -> dict[str, Any]:
    """Return a Glances v5 payload with its list plugins unwrapped.

    Glances v5 wraps every list plugin in an envelope such as
    {"data": [...], "_key": "...", "_levels": {...}}.
    """
    return {
        plugin: value["data"]
        if isinstance(value, dict) and isinstance(value.get("data"), list)
        else value
        for plugin, value in data.items()
    }


def _format_uptime(started_at: float | None) -> str | None:
    """Format a container start timestamp like Glances v4 formatted its uptime."""
    if started_at is None:
        return None
    seconds = max(int(time.time() - started_at), 0)
    if seconds < 10:
        return "just now"
    if seconds < 60:
        return f"{seconds} secs"
    if seconds < 120:
        return "a min"
    if seconds < 3600:
        return f"{seconds // 60} mins"
    if seconds < 7200:
        return "an hour"
    if seconds < 86400:
        return f"{seconds // 3600} hours"
    days = seconds // 86400
    if days < 2:
        return "yesterday"
    for limit, length, singular, plural in (
        (7, 1, "a day", "days"),
        (31, 7, "a week", "weeks"),
        (365, 30, "a month", "months"),
    ):
        if days < limit:
            count = days // length
            return singular if count == 1 else f"{count} {plural}"
    years = days // 365
    return "an year" if years == 1 else f"{years} years"


class Glances:
    """A class for handling the data retrieval."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 61208,
        version: int = 3,
        ssl: bool = False,
        verify_ssl: bool = True,
        username: str | None = None,
        password: str | None = None,
        httpx_client: httpx.AsyncClient | None = None,
    ):
        """Initialize the connection."""
        if version == 2:
            _LOGGER.warning(
                "Glances api older than v3 will not be supported in the next release."
            )

        schema = "https" if ssl else "http"
        self.url = f"{schema}://{host}:{port}/api/{version}"
        self.data: dict[str, Any] = {}
        self.plugins: list[str] = []
        self.values: dict[str, Any] | None = None
        self.username = username
        self.password = password
        self.verify_ssl = verify_ssl
        self.httpx_client = httpx_client
        self.version = version

    async def get_data(self, endpoint: str) -> None:
        """Retrieve the data."""
        url = f"{self.url}/{endpoint}"

        httpx_client = (
            self.httpx_client
            if self.httpx_client
            else httpx.AsyncClient(verify=self.verify_ssl)
        )

        try:
            async with httpx_client as client:
                if self.password is None:
                    response = await client.get(url)
                elif self.username is not None:
                    response = await client.get(
                        url, auth=(self.username, self.password)
                    )
                else:
                    raise ValueError("username and password must be provided.")
        except (httpx.ConnectError, httpx.TimeoutException) as err:
            raise exceptions.GlancesApiConnectionError(
                f"Connection to {url} failed"
            ) from err

        if response.status_code == httpx.codes.UNAUTHORIZED:
            raise exceptions.GlancesApiAuthorizationError(
                "Please check your credentials"
            )

        if response.status_code != httpx.codes.OK:
            raise exceptions.GlancesApiNoDataAvailable(
                f"endpoint: '{endpoint}' is not valid"
            )
        try:
            _LOGGER.debug(response.json())
            if endpoint == "all":
                self.data = response.json()
            elif endpoint == "pluginslist":
                self.plugins = response.json()
        except TypeError as err:
            _LOGGER.error("Can not load data from Glances")
            raise exceptions.GlancesApiConnectionError(
                "Unable to get the data from Glances"
            ) from err

    async def get_metrics(self, element: str) -> None:
        """Get all the metrics for a monitored element."""
        await self.get_data("all")
        await self.get_data("pluginslist")

        if element in self.plugins:
            self.values = self.data[element]
        else:
            raise exceptions.GlancesApiError("Element data not available")

    async def get_ha_sensor_data(self) -> dict[str, Any]:
        """Create a dictionary with data for Home Assistant sensors."""
        await self.get_data("all")

        data_all = _unwrap_v5(self.data) if self.version >= 5 else self.data

        sensor_data: dict[str, Any] = {}

        if disks := data_all.get("fs"):
            sensor_data["fs"] = {}
            for disk in disks:
                disk_free = disk.get("free") or (disk["size"] - disk["used"])
                sensor_data["fs"][disk["mnt_point"]] = {
                    "disk_use": round(disk["used"] / 1024**3, 1),
                    "disk_use_percent": disk["percent"],
                    "disk_size": round(disk["size"] / 1024**3, 1),
                    "disk_free": round(disk_free / 1024**3, 1),
                }
        if data := data_all.get("sensors"):
            sensor_data["sensors"] = {}
            for sensor in data:
                sensor_data["sensors"].setdefault(sensor["label"], {})[
                    sensor["type"]
                ] = sensor["value"]
        if data := data_all.get("mem"):
            sensor_data["mem"] = {
                "memory_use_percent": data["percent"],
                "memory_use": round(data["used"] / 1024**2, 1),
                "memory_free": round(data["free"] / 1024**2, 1),
            }
        if data := data_all.get("memswap"):
            sensor_data["memswap"] = {
                "swap_use_percent": data["percent"],
                "swap_use": round(data["used"] / 1024**3, 1),
                "swap_free": round(data["free"] / 1024**3, 1),
            }
        if data := data_all.get("load"):
            sensor_data["load"] = {
                "processor_load": data.get("min15"),
                "processor_load_1m": data.get("min1"),
                "processor_load_5m": data.get("min5"),
            }
        if data := data_all.get("processcount"):
            sensor_data["processcount"] = {
                "process_running": data["running"],
                "process_total": data["total"],
                "process_thread": data["thread"],
                "process_sleeping": data["sleeping"],
            }
        if data := data_all.get("quicklook"):
            sensor_data["cpu"] = {"cpu_use_percent": data["cpu"]}
        if data := data_all.get("percpu"):
            sensor_data["percpu"] = {}
            for cpu in data:
                sensor_data["percpu"][str(cpu["cpu_number"])] = {
                    "cpu_use_percent": cpu["total"]
                }
        if networks := data_all.get("network"):
            sensor_data["network"] = {}
            for network in networks:
                rx = tx = None
                if self.version <= 3:
                    time_since_update = network["time_since_update"]
                    if (rx_bytes := network.get("rx")) is not None:
                        rx = round(rx_bytes / time_since_update)
                    if (tx_bytes := network.get("tx")) is not None:
                        tx = round(tx_bytes / time_since_update)
                elif self.version == 4:
                    # New network sensors in Glances v4
                    rx = network.get("bytes_recv_rate_per_sec")
                    tx = network.get("bytes_sent_rate_per_sec")
                else:
                    # Glances v5 reports rates in the base fields, they are
                    # missing on the first sample after the server starts
                    if (rx_rate := network.get("bytes_recv")) is not None:
                        rx = round(rx_rate)
                    if (tx_rate := network.get("bytes_sent")) is not None:
                        tx = round(tx_rate)
                if self.version <= 4:
                    speed = network["speed"] / 1024**3
                else:
                    # v5 reports bytes/s, earlier versions Mbit/s * 1024**2
                    mbits = (network.get("bytes_speed_rate_per_sec") or 0) * 8 / 10**6
                    speed = mbits / 1024
                sensor_data["network"][network["interface_name"]] = {
                    "is_up": network.get("is_up"),
                    "rx": rx,
                    "tx": tx,
                    "speed": round(speed, 1),
                }
        containers_data = None
        if self.version <= 3:
            # Glances v3 and earlier provide a dict, with containers inside a list in this dict
            # Key is "dockers" in 3.3 and before, and "containers" in 3.4
            data = data_all.get("dockers") or data_all.get("containers")
            containers_data = data.get("containers") if data else None
        elif self.version == 4:
            # Glances v4 provides a list of containers
            containers_data = data_all.get("containers")
        else:
            # Glances v5 flattens the CPU, memory and uptime information,
            # convert it to the v4 structure
            containers_data = [
                {
                    **container,
                    "cpu": {"total": container.get("cpu_percent") or 0},
                    "memory": {"usage": container.get("memory_usage") or 0},
                    "uptime": _format_uptime(container.get("started_at")),
                }
                for container in data_all.get("containers") or []
            ]
        if containers_data:
            sensor_data["containers"] = {}
            active_containers = [
                container
                for container in containers_data
                # "status" since Glance v4, "Status" in v3 and earlier
                # "healthy" status added to Glances 4.5 (see issue #50)
                if container.get("status") == "running"
                or container.get("Status") == "running"
                or container.get("status") == "healthy"
                or container.get("Status") == "healthy"
            ]
            sensor_data["docker"] = {"docker_active": len(active_containers)}
            cpu_use = 0.0
            for container in active_containers:
                cpu_use += container["cpu"].get("total", 0)
            sensor_data["docker"]["docker_cpu_use"] = round(cpu_use, 1)
            mem_use = 0.0
            for container in active_containers:
                mem_use += container["memory"].get("usage", 0)
            sensor_data["docker"]["docker_memory_use"] = round(mem_use / 1024**2, 1)
            for container in active_containers:
                sensor_data["containers"][container["name"]] = {
                    "container_cpu_use": round(container["cpu"].get("total", 0), 1),
                    "container_memory_use": round(
                        container["memory"].get("usage", 0) / 1024**2, 1
                    ),
                }
            container_list = []
            for container in containers_data:
                container_dict = {}
                if container.get("uptime") is None:
                    uptime_txt = "None"
                else:
                    uptime_txt = container.get("uptime")
                container_dict = {
                    "n" : container["name"],
                    "c": round(container["cpu"].get("total", 0), 1),
                    "m": round(container["memory"].get("usage", 0) / 1024**2, 1),
                    "u": uptime_txt,
                    "s": container.get("status"),
                    "i": (container.get("id") or "")[:8],
                    "e": container.get("engine"),
                }
                container_list.append(json.dumps(container_dict))
            sensor_data["containerslist"] = json.dumps(container_list)
            
        if data := data_all.get("raid"):
            if self.version >= 5:
                # v5 provides a list of arrays instead of a dict keyed by name
                data = {array["name"]: array for array in data}
            sensor_data["raid"] = data
        if data := data_all.get("uptime"):
            if self.version >= 5:
                # v5 provides seconds instead of a formatted duration
                data = str(timedelta(seconds=int(data["seconds"])))
            sensor_data["uptime"] = data
        if data := data_all.get("gpu"):
            sensor_data["gpu"] = {}
            for sensor in data:
                sensor_data["gpu"][f"{sensor['name']} (GPU {sensor['gpu_id']})"] = {
                    "temperature": sensor.get("temperature", 0),
                    "mem": sensor.get("mem", 0),
                    "proc": sensor.get("proc", 0),
                    "fan_speed": sensor.get("fan_speed", 0),
                }
        if data := data_all.get("diskio"):
            sensor_data["diskio"] = {}
            for disk in data:
                read = write = None
                if self.version >= 5:
                    # v5 already reports rates, missing on the first sample
                    if (read_rate := disk.get("read_bytes")) is not None:
                        read = round(read_rate)
                    if (write_rate := disk.get("write_bytes")) is not None:
                        write = round(write_rate)
                # Glances v4 omits "time_since_update" on the first sample after
                # the server starts, as there is no previous sample to compare to
                elif time_since_update := disk.get("time_since_update"):
                    read = round(disk["read_bytes"] / time_since_update)
                    write = round(disk["write_bytes"] / time_since_update)
                sensor_data["diskio"][disk["disk_name"]] = {
                    "read": read,
                    "write": write,
                }
        if data := data_all.get("amps"):
            sensor_data["amps"] = {}
            for amps in data:
                if amps["result"] is None:
                    rescount = 0
                    restext = "None"
                else:
                    rescount = re.findall(r"^\d+",amps["result"])[0]
                    restext = amps["result"]
                sensor_data["amps"][amps["name"]] = {
                    "result":restext,
                    # "count": amps["count"],
                    # "countmin": amps["countmin"],
                    # "countmax": amps["countmax"],
                    # "regex": amps["regex"],
                    "resultcount": rescount
                }
        
        return sensor_data
