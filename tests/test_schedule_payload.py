from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from module.server.schedule_payload import build_schedule_payload


@pytest.mark.parametrize('running', [True, False])
def test_schedule_preserves_queue_and_sorts_waiting_without_mutating_config(running):
    def task(name, hour):
        return SimpleNamespace(command=name, next_run=datetime(2026, 12, 21, hour))

    config = SimpleNamespace(update_scheduler=Mock(), pending_task=[task('A', 1), task('B', 2)],
                             waiting_task=[task('D', 4), task('C', 3)])
    payload = build_schedule_payload(config, running=running)
    config.update_scheduler.assert_called_once_with()
    assert payload['running'] == ({'name': 'A', 'next_run': '2026-12-21 01:00:00'} if running else {})
    assert [item['name'] for item in payload['pending']] == (['B'] if running else ['A', 'B'])
    assert [item['name'] for item in payload['waiting']] == ['C', 'D']
    assert config.waiting_task[0].command == 'D'
