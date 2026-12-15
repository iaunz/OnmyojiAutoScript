from unittest.mock import MagicMock, Mock

from module.device import connection


def test_list_devices_starts_refused_server_and_rebuilds_client(monkeypatch):
    device = object.__new__(connection.Connection)
    device.adb_binary = 'adb'
    device.adb_client = Mock()
    device.adb_client._connect.side_effect = ConnectionRefusedError
    device.adb = Mock()
    fresh = MagicMock()
    fresh._connect.return_value.__enter__.return_value.read_string_block.return_value = ''
    monkeypatch.setattr('module.device.connection_attr.AdbClient', Mock(return_value=fresh))
    monkeypatch.setattr(connection, 'retry_sleep', Mock())
    start = Mock()
    monkeypatch.setattr(connection.subprocess, 'run', start)

    device.list_device()

    start.assert_called_once()
    assert start.call_args.args[0] == ['adb', 'start-server']
    assert start.call_args.kwargs['timeout'] == 15
    fresh._connect.assert_called_once()
    assert 'adb' not in device.__dict__
