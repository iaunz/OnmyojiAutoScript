from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import script
from module.device.connection import Connection
from module.exception import EmulatorNotRunningError, RequestHumanTakeover
from module.map.map_grids import SelectedGrids
from tasks.Script.config_device import Device as DeviceConfig
from tasks.Script.config_desktop import Desktop


def test_tcp_emulator_gets_a_connection_attempt_before_restart():
    conn = object.__new__(Connection)
    conn.serial = '127.0.0.1:7555'
    conn.config = SimpleNamespace(script=SimpleNamespace(device=SimpleNamespace(serial=conn.serial)))
    conn.emulator_instance = object()
    conn.list_device = lambda: SelectedGrids([])
    conn.detect_device()
    with pytest.raises(EmulatorNotRunningError):
        conn.detect_device(connect_failed=True)


def test_startup_ignores_other_devices_and_accepts_paired_serial():
    pytest.importorskip('win32gui')
    from module.device.platform2.platform_windows import PlatformWindows

    tcp = '127.0.0.1:5555'
    other = SimpleNamespace(serial='127.0.0.1:7555', status='device')
    offline = SimpleNamespace(serial=tcp, status='offline')
    paired = SimpleNamespace(serial='emulator-5554', status='device')
    device = SimpleNamespace(serial=tcp, adb=object(), adb_client=Mock())
    device.list_device = Mock(side_effect=[SelectedGrids([other, offline]), SelectedGrids([other, paired])])
    assert PlatformWindows._poll_emulator_device(device, tcp) is None
    assert device.adb_client.mock_calls == [call.disconnect(tcp), call.connect(tcp)]
    assert PlatformWindows._poll_emulator_device(device, tcp) is paired
    assert device.serial == paired.serial
    assert not hasattr(device, 'adb')


@pytest.mark.parametrize('desktop', [False, True])
def test_interrupted_preheat_wakes_only_once_before_task(monkeypatch, desktop):
    runner = object.__new__(script.Script)
    runner._emulator_down = True
    runner.config = SimpleNamespace(script=SimpleNamespace(device=DeviceConfig(), desktop=Desktop(enable=desktop)))
    events = Mock()
    runner.device = SimpleNamespace(is_desktop=desktop, emulator_start=events.start)
    monkeypatch.setattr(script, 'Device', events.rebuild)
    runner._wake_emulator_if_needed()
    runner._wake_emulator_if_needed()
    assert runner._connected_target == runner._device_target(runner.config)
    assert events.mock_calls == ([] if desktop else [call.start()]) + [call.rebuild(runner.config)]
    assert not runner._emulator_down


def test_failed_start_preserves_shutdown_state(monkeypatch):
    runner = object.__new__(script.Script)
    runner._emulator_down = True
    runner.device = SimpleNamespace(is_desktop=False, emulator_start=lambda: False)
    rebuild = Mock()
    monkeypatch.setattr(script, 'Device', rebuild)
    with pytest.raises(RequestHumanTakeover):
        runner._wake_emulator_if_needed()
    assert runner._emulator_down
    rebuild.assert_not_called()
