"""Test the interaction with the Glances API."""

from typing import Any

import pytest
from pytest_httpx import HTTPXMock

from glances_api import Glances, _format_uptime
from glances_api.exceptions import GlancesApiNoDataAvailable

PLUGINS_LIST_RESPONSE = [
    "alert",
    "amps",
    "cloud",
    "connections",
    "core",
    "cpu",
    "diskio",
    "docker",
    "folders",
    "fs",
]

RESPONSE: dict[str, Any] = {
    "cpu": {
        "total": 10.6,
        "user": 7.6,
        "system": 2.1,
        "idle": 88.8,
        "nice": 0.0,
        "iowait": 0.6,
    },
    "percpu": [
        {
            "key": "cpu_number",
            "cpu_number": 0,
            "total": 22.1,
            "user": 7.6,
            "system": 12.4,
            "idle": 77.9,
            "nice": 0.0,
            "iowait": 0.2,
            "irq": 0.0,
            "softirq": 1.8,
            "steal": 0.0,
            "guest": 0.0,
            "guest_nice": 0.0,
        },
        {
            "key": "cpu_number",
            "cpu_number": 1,
            "total": 17.2,
            "user": 8.7,
            "system": 7.8,
            "idle": 82.8,
            "nice": 0.0,
            "iowait": 0.4,
            "irq": 0.0,
            "softirq": 0.3,
            "steal": 0.0,
            "guest": 0.0,
            "guest_nice": 0.0,
        },
    ],
    "diskio": [
        {
            "time_since_update": 1,
            "disk_name": "nvme0n1",
            "read_count": 12,
            "write_count": 466,
            "read_bytes": 184320,
            "write_bytes": 23863296,
            "key": "disk_name",
        },
        {
            "time_since_update": 142.23511338233948,
            "disk_name": "sda",
            "read_count": 34,
            "write_count": 254,
            "read_bytes": 548864,
            "write_bytes": 3691520,
            "key": "disk_name",
        },
    ],
    "containers": {
        "version": {},
        "version_podman": {},
        "containers": [
            {
                "key": "name",
                "name": "container1",
                "Status": "running",
                "cpu": {"total": 50.94973493230174},
                "cpu_percent": 50.94973493230174,
                "memory": {
                    "usage": 1120321536,
                    "limit": 3976318976,
                    "rss": 480641024,
                    "cache": 580915200,
                    "max_usage": 1309597696,
                },
                "memory_usage": 539406336,
            },
            {
                "key": "name",
                "name": "container2",
                "Status": "running",
                "cpu": {"total": 26.23567931034483},
                "cpu_percent": 26.23567931034483,
                "memory": {
                    "usage": 85139456,
                    "limit": 3976318976,
                    "rss": 33677312,
                    "cache": 35012608,
                    "max_usage": 87650304,
                },
                "memory_usage": 50126848,
            },
        ],
    },
    "fs": [
        {
            "device_name": "/dev/sda8",
            "fs_type": "ext4",
            "mnt_point": "/ssl",
            "size": 511320748032,
            "used": 32910458880,
            "free": 457917374464,
            "percent": 6.7,
            "key": "mnt_point",
        },
        {
            "device_name": "/dev/sda8",
            "fs_type": "ext4",
            "mnt_point": "/media",
            "size": 511320748032,
            "used": 32910458880,
            "free": 457917374464,
            "percent": 6.7,
            "key": "mnt_point",
        },
    ],
    "gpu": [
        {
            "key": "gpu_id",
            "gpu_id": 0,
            "name": "NVIDIA GeForce RTX 4080",
            "mem": 13.333489176233513,
            "proc": 12,
            "temperature": 38,
            "fan_speed": 30,
        },
        {
            "key": "gpu_id",
            "gpu_id": 1,
            "name": "NVIDIA GeForce RTX 3080",
            "mem": 8.41064453125,
            "proc": 26,
            "temperature": 51,
            "fan_speed": 0,
        },
    ],
    "mem": {
        "total": 3976318976,
        "available": 2878337024,
        "percent": 27.6,
        "used": 1097981952,
        "free": 2878337024,
        "active": 567971840,
        "inactive": 1679704064,
        "buffers": 149807104,
        "cached": 1334816768,
        "shared": 1499136,
    },
    "network": [
        {
            "cumulative_cx": 19027046,
            "cumulative_rx": 9513523,
            "cumulative_tx": 9513523,
            "cx": 23770,
            "interface_name": "lo",
            "is_up": True,
            "key": "interface_name",
            "rx": 11885,
            "speed": 0,
            "time_since_update": 1.55433297157288,
            "tx": 11885,
        },
        {
            "cumulative_cx": 0,
            "cumulative_rx": 0,
            "cumulative_tx": 0,
            "cx": 0,
            "interface_name": "bond0",
            "is_up": False,
            "key": "interface_name",
            "rx": 0,
            "speed": 68718428160,
            "time_since_update": 1.55433297157288,
            "tx": 0,
        },
        {
            "cumulative_cx": 0,
            "cumulative_rx": 0,
            "cumulative_tx": 0,
            "cx": 0,
            "interface_name": "dummy0",
            "is_up": False,
            "key": "interface_name",
            "rx": 0,
            "speed": 0,
            "time_since_update": 1.55433297157288,
            "tx": 0,
        },
        {
            "cumulative_cx": 704585,
            "cumulative_rx": 518329,
            "cumulative_tx": 186256,
            "cx": 15463,
            "interface_name": "eth0",
            "is_up": True,
            "key": "interface_name",
            "rx": 6144,
            "speed": 10485760000,
            "time_since_update": 1.55433297157288,
            "tx": 9319,
        },
        {
            "cumulative_cx": 0,
            "cumulative_rx": 0,
            "cumulative_tx": 0,
            "cx": 0,
            "interface_name": "tunl0",
            "is_up": False,
            "key": "interface_name",
            "rx": 0,
            "speed": 0,
            "time_since_update": 1.55433297157288,
            "tx": 0,
        },
        {
            "cumulative_cx": 0,
            "cumulative_rx": 0,
            "cumulative_tx": 0,
            "cx": 0,
            "interface_name": "sit0",
            "is_up": False,
            "key": "interface_name",
            "rx": 0,
            "speed": 0,
            "time_since_update": 1.55433297157288,
            "tx": 0,
        },
    ],
    "sensors": [
        {
            "label": "cpu_thermal 1",
            "value": 59,
            "warning": None,
            "critical": None,
            "unit": "C",
            "type": "temperature_core",
            "key": "label",
        }
    ],
    "system": {
        "os_name": "Linux",
        "hostname": "fedora-35",
        "platform": "64bit",
        "linux_distro": "Fedora Linux 35",
        "os_version": "5.15.6-200.fc35.x86_64",
        "hr_name": "Fedora Linux 35 64bit",
    },
    "uptime": "3 days, 10:25:20",
}

HA_SENSOR_DATA: dict[str, Any] = {
    "fs": {
        "/ssl": {"disk_use": 30.7, "disk_use_percent": 6.7, "disk_free": 426.5, "disk_size": 476.2},
        "/media": {"disk_use": 30.7, "disk_use_percent": 6.7, "disk_free": 426.5, "disk_size": 476.2},
    },
    "sensors": {"cpu_thermal 1": {"temperature_core": 59}},
    "mem": {
        "memory_use_percent": 27.6,
        "memory_use": 1047.1,
        "memory_free": 2745.0,
    },
    "network": {
        "lo": {"is_up": True, "rx": 7646, "tx": 7646, "speed": 0.0},
        "bond0": {"is_up": False, "rx": 0.0, "tx": 0.0, "speed": 64.0},
        "dummy0": {"is_up": False, "rx": 0.0, "tx": 0.0, "speed": 0.0},
        "eth0": {"is_up": True, "rx": 3953, "tx": 5995, "speed": 9.8},
        "tunl0": {"is_up": False, "rx": 0.0, "tx": 0.0, "speed": 0.0},
        "sit0": {"is_up": False, "rx": 0.0, "tx": 0.0, "speed": 0.0},
    },
    "docker": {"docker_active": 2, "docker_cpu_use": 77.2, "docker_memory_use": 1149.6},
    "uptime": "3 days, 10:25:20",
    "percpu": {"0": {"cpu_use_percent": 22.1}, "1": {"cpu_use_percent": 17.2}},
    "diskio": {
        "nvme0n1": {"read": 184320, "write": 23863296},
        "sda": {"read": 3859, "write": 25954},
    },
    "gpu": {
        "NVIDIA GeForce RTX 4080 (GPU 0)": {
            "mem": 13.333489176233513,
            "proc": 12,
            "temperature": 38,
            "fan_speed": 30,
        },
        "NVIDIA GeForce RTX 3080 (GPU 1)": {
            "mem": 8.41064453125,
            "proc": 26,
            "temperature": 51,
            "fan_speed": 0,
        },
    },
    "containers": {
        "container1": {
            "container_cpu_use": 50.9,
            "container_memory_use": 1068.4,
        },
        "container2": {
            "container_cpu_use": 26.2,
            "container_memory_use": 81.2,
        },
    },
    "containerslist": '["{\\"n\\": \\"container1\\", \\"c\\": 50.9, \\"m\\": 1068.4, \\"u\\": \\"None\\", \\"s\\": null, \\"i\\": \\"\\", \\"e\\": null}", "{\\"n\\": \\"container2\\", \\"c\\": 26.2, \\"m\\": 81.2, \\"u\\": \\"None\\", \\"s\\": null, \\"i\\": \\"\\", \\"e\\": null}"]',
}

RESPONSE_V4: dict[str, Any] = {
    "containers": [
        {
            "key": "name",
            "name": "container1",
            "id": "1234",
            "status": "running",
            "created": "2024-06-07T09:21:57.688106748Z",
            "command": "./command",
            "image": ["image1/latest"],
            "io": {},
            "memory": {},
            "network": {},
            "cpu": {"total": 0.37484029484029485},
            "cpu_percent": 0.37484029484029485,
            "memory_usage": None,
            "uptime": "28 secs",
            "engine": "docker",
        },
        {
            "key": "name",
            "name": "container2",
            "id": "5678",
            "status": "running",
            "created": "2023-08-23T21:54:50.745112185Z",
            "command": "./command",
            "image": ["image2:latest"],
            "io": {"cumulative_ior": 36413440, "cumulative_iow": 0},
            "memory": {},
            "network": {"cumulative_rx": 12012442, "cumulative_tx": 45791653},
            "cpu": {"total": 0.0},
            "cpu_percent": 0.0,
            "memory_usage": None,
            "uptime": "3 days",
            "engine": "docker",
        },
    ],
    "network": [
        {
            "bytes_sent": 1070106,
            "bytes_recv": 163781155,
            "speed": 1048576000,
            "key": "interface_name",
            "interface_name": "eth0",
            "bytes_all": 164851261,
            "time_since_update": 25.680001497268677,
            "bytes_recv_gauge": 5939087689,
            "bytes_recv_rate_per_sec": 6377770.0,
            "bytes_sent_gauge": 82538934,
            "bytes_sent_rate_per_sec": 41670.0,
            "bytes_all_gauge": 6021626623,
            "bytes_all_rate_per_sec": 6419441.0,
        },
    ],
}

HA_SENSOR_DATA_V4: dict[str, Any] = {
    "docker": {"docker_active": 2, "docker_cpu_use": 0.4, "docker_memory_use": 0.0},
    "network": {
        "eth0": {"is_up": None, "rx": 6377770.0, "speed": 1.0, "tx": 41670.0},
    },
    "containers": {
        "container1": {
            "container_cpu_use": 0.4,
            "container_memory_use": 0.0,
        },
        "container2": {
            "container_cpu_use": 0.0,
            "container_memory_use": 0.0,
        },
    },
    "containerslist": '["{\\"n\\": \\"container1\\", \\"c\\": 0.4, \\"m\\": 0.0, \\"u\\": \\"28 secs\\", \\"s\\": \\"running\\", \\"i\\": \\"1234\\", \\"e\\": \\"docker\\"}", "{\\"n\\": \\"container2\\", \\"c\\": 0.0, \\"m\\": 0.0, \\"u\\": \\"3 days\\", \\"s\\": \\"running\\", \\"i\\": \\"5678\\", \\"e\\": \\"docker\\"}"]',
}


def _v5_list(key: str, *items: dict[str, Any]) -> dict[str, Any]:
    """Wrap items the way Glances v5 wraps list plugins."""
    return {"data": list(items), "_key": key, "_levels": {}}


# Container start times are relative to this frozen "now"
NOW = 1_796_000_000

RESPONSE_V5: dict[str, Any] = {
    "amps": _v5_list("name", {"name": "Nginx", "result": None, "count": 0}),
    "containers": _v5_list(
        "name",
        {
            "name": "container1",
            "id": "1234",
            "status": "healthy",
            "engine": "docker",
            "cpu_percent": 0.37484029484029485,
            "memory_usage": 104857600,
            "started_at": NOW - 28,
        },
        {
            "name": "container2",
            "id": "5678",
            "status": "exited",
            "engine": "docker",
            "cpu_percent": None,
            "memory_usage": None,
            "started_at": None,
        },
    ),
    "diskio": _v5_list(
        "disk_name",
        {"disk_name": "nvme0n1", "read_bytes": 12265.8, "write_bytes": 0.0},
    ),
    "fs": _v5_list(
        "mnt_point",
        {
            "mnt_point": "/ssl",
            "size": 511320748032,
            "used": 32910458880,
            "free": 457917374464,
            "percent": 6.7,
        },
    ),
    "gpu": _v5_list(
        "gpu_id",
        {
            "gpu_id": "intel0",
            "name": "Intel GPU",
            "mem": 0,
            "proc": 12,
            "temperature": None,
            "fan_speed": None,
        },
    ),
    "load": {"min1": 0.5, "min5": 0.4, "min15": 0.3, "cpucore": 4},
    "mem": {
        "percent": 27.6,
        "used": 1097981952,
        "free": 2878337024,
        "time_since_update": 2.0,
        "_levels": {},
    },
    "network": _v5_list(
        "interface_name",
        {
            "interface_name": "eth0",
            "bytes_recv": 6377770.4,
            "bytes_sent": 41670.0,
            "bytes_speed_rate_per_sec": 1250000000.0,
            "is_up": True,
        },
    ),
    "percpu": _v5_list("cpu_number", {"cpu_number": 0, "total": 22.1}),
    "quicklook": {"cpu": 10.6, "_levels": {}},
    "raid": _v5_list(
        "name",
        {"name": "md0", "type": "raid1", "status": "active", "used": 2, "available": 2},
    ),
    "sensors": _v5_list(
        "label",
        {"label": "cpu_thermal 1", "value": 59, "type": "temperature_core"},
    ),
    "uptime": {"seconds": 296720, "time_since_update": 2.0, "_levels": {}},
}

HA_SENSOR_DATA_V5: dict[str, Any] = {
    "amps": {"Nginx": {"result": "None", "resultcount": 0}},
    "containers": {
        "container1": {"container_cpu_use": 0.4, "container_memory_use": 100.0},
    },
    "containerslist": '["{\\"n\\": \\"container1\\", \\"c\\": 0.4, \\"m\\": 100.0, \\"u\\": \\"28 secs\\", \\"s\\": \\"healthy\\", \\"i\\": \\"1234\\", \\"e\\": \\"docker\\"}", "{\\"n\\": \\"container2\\", \\"c\\": 0, \\"m\\": 0.0, \\"u\\": \\"None\\", \\"s\\": \\"exited\\", \\"i\\": \\"5678\\", \\"e\\": \\"docker\\"}"]',
    "cpu": {"cpu_use_percent": 10.6},
    "diskio": {"nvme0n1": {"read": 12266, "write": 0}},
    "docker": {"docker_active": 1, "docker_cpu_use": 0.4, "docker_memory_use": 100.0},
    "fs": {
        "/ssl": {
            "disk_use": 30.7,
            "disk_use_percent": 6.7,
            "disk_free": 426.5,
            "disk_size": 476.2,
        },
    },
    "gpu": {
        "Intel GPU (GPU intel0)": {
            "mem": 0,
            "proc": 12,
            "temperature": None,
            "fan_speed": None,
        },
    },
    "load": {"processor_load": 0.3, "processor_load_1m": 0.5, "processor_load_5m": 0.4},
    "mem": {"memory_use_percent": 27.6, "memory_use": 1047.1, "memory_free": 2745.0},
    "network": {"eth0": {"is_up": True, "rx": 6377770, "tx": 41670, "speed": 9.8}},
    "percpu": {"0": {"cpu_use_percent": 22.1}},
    "raid": {
        "md0": {
            "name": "md0",
            "type": "raid1",
            "status": "active",
            "used": 2,
            "available": 2,
        },
    },
    "sensors": {"cpu_thermal 1": {"temperature_core": 59}},
    "uptime": "3 days, 10:25:20",
}


@pytest.mark.asyncio
async def test_non_existing_endpoint(httpx_mock: HTTPXMock) -> None:
    """Test a non-exisiting endpoint."""
    httpx_mock.add_response(status_code=400)

    client = Glances()
    with pytest.raises(GlancesApiNoDataAvailable):
        await client.get_data("some-data")

    assert not client.data


@pytest.mark.asyncio
async def test_plugins_list(httpx_mock: HTTPXMock) -> None:
    """Test the plugins list response."""
    httpx_mock.add_response(json=PLUGINS_LIST_RESPONSE)

    client = Glances()
    await client.get_data("pluginslist")

    assert len(client.plugins) == 10


@pytest.mark.asyncio
@pytest.mark.httpx_mock(can_send_already_matched_responses=True)
async def test_exisiting_endpoint(httpx_mock: HTTPXMock) -> None:
    """Test the a valid endpoint."""
    httpx_mock.add_response(json=RESPONSE)

    client = Glances()
    await client.get_metrics("cpu")
    assert client.values
    assert client.values["total"] == 10.6
    assert client.values["system"] == 2.1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("version", "response", "expected"),
    [(3, RESPONSE, HA_SENSOR_DATA), (4, RESPONSE_V4, HA_SENSOR_DATA_V4)],
)
async def test_ha_sensor_data(
    httpx_mock: HTTPXMock, version: int, response: dict, expected: dict
) -> None:
    """Test the return value for ha sensors."""
    httpx_mock.add_response(json=response)

    client = Glances(version=version)
    result = await client.get_ha_sensor_data()

    assert result == expected


@pytest.mark.asyncio
async def test_ha_sensor_data_sensors_with_same_label(httpx_mock: HTTPXMock) -> None:
    """Test that sensors sharing a label but not a type are all kept."""
    response = {
        **RESPONSE,
        "sensors": [
            {
                "label": "Chipset",
                "value": 78,
                "warning": None,
                "critical": None,
                "unit": "C",
                "type": "temperature_core",
                "key": "label",
            },
            {
                "label": "Chipset",
                "value": 4487,
                "warning": None,
                "critical": None,
                "unit": "R",
                "type": "fan_speed",
                "key": "label",
            },
        ],
    }

    httpx_mock.add_response(json=response)

    client = Glances(version=3)
    result = await client.get_ha_sensor_data()

    assert result["sensors"] == {
        "Chipset": {"temperature_core": 78, "fan_speed": 4487}
    }


@pytest.mark.asyncio
async def test_ha_sensor_data_diskio_first_sample(httpx_mock: HTTPXMock) -> None:
    """Test the diskio sensors on the first sample after Glances v4 starts."""
    # No previous sample yet: no "time_since_update", no rates, raw counters
    response = {
        **RESPONSE_V4,
        "diskio": [
            {
                "read_count": 442933,
                "write_count": 937984,
                "read_bytes": 15653558272,
                "write_bytes": 16872076288,
                "read_time": 64763666,
                "write_time": 171581008,
                "key": "disk_name",
                "disk_name": "nvme0n1",
            },
        ],
    }
    expected = {
        **HA_SENSOR_DATA_V4,
        "diskio": {"nvme0n1": {"read": None, "write": None}},
    }

    httpx_mock.add_response(json=response)

    client = Glances(version=4)
    result = await client.get_ha_sensor_data()

    assert result == expected


@pytest.mark.asyncio
async def test_ha_sensor_data_with_incomplete_container_information(
    httpx_mock: HTTPXMock,
) -> None:
    """Test the return value for ha sensors when some data is not exposed."""
    response = RESPONSE.copy()
    del response["containers"]["containers"][0]["memory"]["usage"]
    del response["containers"]["containers"][0]["cpu"]["total"]
    del response["containers"]["containers"][1]["memory"]["usage"]
    del response["containers"]["containers"][1]["cpu"]["total"]

    ha_sensor_data = HA_SENSOR_DATA.copy()
    ha_sensor_data["docker"]["docker_memory_use"] = 0
    ha_sensor_data["docker"]["docker_cpu_use"] = 0
    ha_sensor_data["containers"]["container1"]["container_memory_use"] = 0
    ha_sensor_data["containers"]["container1"]["container_cpu_use"] = 0
    ha_sensor_data["containers"]["container2"]["container_memory_use"] = 0
    ha_sensor_data["containers"]["container2"]["container_cpu_use"] = 0
    ha_sensor_data["containerslist"] = '["{\\"n\\": \\"container1\\", \\"c\\": 0, \\"m\\": 0.0, \\"u\\": \\"None\\", \\"s\\": null, \\"i\\": \\"\\", \\"e\\": null}", "{\\"n\\": \\"container2\\", \\"c\\": 0, \\"m\\": 0.0, \\"u\\": \\"None\\", \\"s\\": null, \\"i\\": \\"\\", \\"e\\": null}"]'

    httpx_mock.add_response(json=response)

    client = Glances()
    result = await client.get_ha_sensor_data()

    assert result == ha_sensor_data


@pytest.mark.asyncio
async def test_ha_sensor_data_v5(
    httpx_mock: HTTPXMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test the return value for ha sensors with Glances v5."""
    monkeypatch.setattr("glances_api.time.time", lambda: NOW)
    httpx_mock.add_response(url="http://localhost:61208/api/5/all", json=RESPONSE_V5)

    client = Glances(version=5)
    result = await client.get_ha_sensor_data()

    assert result == HA_SENSOR_DATA_V5


@pytest.mark.asyncio
async def test_ha_sensor_data_v5_first_sample(httpx_mock: HTTPXMock) -> None:
    """Test Glances v5 right after it starts, without rates or empty plugins."""
    response = {
        "containers": _v5_list("name"),
        "diskio": _v5_list("disk_name", {"disk_name": "nvme0n1"}),
        "network": _v5_list("interface_name", {"interface_name": "lo"}),
        "raid": _v5_list("name"),
        # A plugin which has not published anything yet
        "sensors": {},
    }
    httpx_mock.add_response(json=response)

    client = Glances(version=5)
    result = await client.get_ha_sensor_data()

    assert result == {
        "diskio": {"nvme0n1": {"read": None, "write": None}},
        "network": {"lo": {"is_up": None, "rx": None, "tx": None, "speed": 0.0}},
    }


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (0, "just now"),
        (59, "59 secs"),
        (60, "a min"),
        (600, "10 mins"),
        (3600, "an hour"),
        (10800, "3 hours"),
        (86400, "yesterday"),
        (3 * 86400, "3 days"),
        (7 * 86400, "a week"),
        (21 * 86400, "3 weeks"),
        (31 * 86400, "a month"),
        (90 * 86400, "3 months"),
        (365 * 86400, "an year"),
        (800 * 86400, "2 years"),
    ],
)
def test_format_uptime(
    monkeypatch: pytest.MonkeyPatch, age: int, expected: str
) -> None:
    """Test the container uptime formatting."""
    monkeypatch.setattr("glances_api.time.time", lambda: NOW)

    assert _format_uptime(NOW - age) == expected
