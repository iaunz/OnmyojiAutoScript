import asyncio
from datetime import datetime, time, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch

import pytest

from module.config.config import Config
from module.server.script_process import ScriptProcess, ScriptState
from tasks.Component.config_scheduler import Scheduler


@pytest.fixture
def router(monkeypatch):
    from module.server import script_router

    manager = Mock(script_process={})
    manager.all_script_files.return_value = ['demo']
    monkeypatch.setattr(script_router, 'mm', manager)
    return script_router


def test_http_controls_await_process(router, monkeypatch):
    process = SimpleNamespace(start=AsyncMock(), stop=AsyncMock())
    monkeypatch.setattr(router, 'ScriptProcess', Mock(return_value=process))
    asyncio.run(router.script_start('demo'))
    asyncio.run(router.script_stop('demo'))
    process.start.assert_awaited_once_with()
    process.stop.assert_awaited_once_with()


@pytest.mark.parametrize('action', ['rename', 'delete'])
def test_config_change_stops_running_script_before_removal(router, action):
    process = SimpleNamespace(state=ScriptState.RUNNING, stop=AsyncMock())
    router.mm.script_process['demo'] = process
    request = router.config_rename('demo', 'new') if action == 'rename' else router.config_delete('demo')
    assert asyncio.run(request)
    process.stop.assert_awaited_once_with()
    assert 'demo' not in router.mm.script_process


def test_repeated_start_stops_previous_process_before_launch():
    events = Mock()
    process = ScriptProcess.__new__(ScriptProcess)
    process.config_name = 'demo'
    process.state_queue = process.log_pipe_in = Mock()
    process.broadcast_state = AsyncMock()
    process._process = events.previous
    events.previous.is_alive.side_effect = [True, True, False]
    with patch('module.server.script_process.multiprocessing.Process', return_value=events.new):
        asyncio.run(process.start())
    assert events.mock_calls.index(call.previous.join(timeout=0.7)) < events.mock_calls.index(call.new.start())
    assert process.state == ScriptState.RUNNING
    assert process.broadcast_state.await_args_list == [
        call({'state': ScriptState.INACTIVE}), call({'state': ScriptState.RUNNING})]


@pytest.mark.parametrize('state', [None, ScriptState.RUNNING, ScriptState.WARNING, ScriptState.UPDATING])
def test_explicit_schedule_ignores_success_interval_and_server_reset(router, state):
    target = datetime.now().replace(microsecond=0) + timedelta(days=3)
    scheduler = Scheduler(success_interval=timedelta(minutes=1), server_update=time(9, 5))
    config = Config.__new__(Config)
    config.model = SimpleNamespace(gold_youkai=SimpleNamespace(scheduler=scheduler))
    config.reload, config.save, config.update_scheduler = Mock(), Mock(), Mock()
    config.pending_task = [SimpleNamespace(command='Mail', next_run=target)]
    config.waiting_task = []
    router.mm.config_cache.return_value = config
    if state is not None:
        process = SimpleNamespace(state=state, broadcast_state=AsyncMock())
        router.mm.script_process['demo'] = process
    assert asyncio.run(router.sync_next_run('demo', 'GoldYoukai', str(target)))
    assert scheduler.next_run == target
    config.save.assert_called_once_with()
    if state is None:
        config.update_scheduler.assert_not_called()
    else:
        process.broadcast_state.assert_awaited_once()
        payload = process.broadcast_state.await_args.args[0]['schedule']
        assert bool(payload['running']) == (state == ScriptState.RUNNING)


def test_default_schedule_keeps_server_rules_and_ignores_unknown_script(router):
    assert not asyncio.run(router.sync_next_run('missing', 'Mail', ''))
    router.mm.config_cache.assert_not_called()
    assert asyncio.run(router.sync_next_run('demo', 'Mail', ''))
    router.mm.config_cache.return_value.task_delay.assert_called_once_with(task='Mail', success=True)
