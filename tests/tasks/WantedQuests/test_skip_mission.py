from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tasks.WantedQuests.script_task import ScriptTask


@pytest.mark.parametrize('reason', ['locked', 'unwanted', 'no_location'])
def test_skip_untracks_then_closes_detail(reason, monkeypatch):
    task = object.__new__(ScriptTask)
    task.device = SimpleNamespace(image=None)
    task.interval_timer = {}
    task.unwanted_boss_name_list = ['犬神'] if reason == 'unwanted' else []
    task.O_WQ_MONSTER_TYPE = Mock()
    task.O_WQ_MONSTER_TYPE.detect_text.return_value = '击败犬神'
    task.config = Mock()
    task.config.model.wanted_quests.wanted_quests_config.layer_limit.value = '无限制'
    for index in range(1, 5):
        setattr(task, f'O_WQ_TYPE_{index}', Mock())
    monkeypatch.setattr('tasks.WantedQuests.script_task._read_location_info', lambda *_: None)

    tracked = [task.I_TRACE_TRUE, task.I_WQ_TRACE_ONE_CHECK_OPENED]
    if reason != 'locked':
        tracked.append(task.I_GOTO_1)
    untracked = [task.I_TRACE_FALSE, task.I_WQ_TRACE_ONE_CHECK_OPENED, task.I_UI_BACK_RED]
    frames = iter([tracked, tracked, untracked, untracked, []])
    task.screenshot = lambda: setattr(task.device, 'image', next(frames))
    task.appear = lambda rule, **kwargs: rule in task.device.image
    task.device.click = Mock()
    assert task.execute_mission(None, 1, 1) is False
    assert [c.kwargs['control_name'] for c in task.device.click.call_args_list] == [
        task.I_TRACE_TRUE.name, task.I_UI_BACK_RED.name,
    ]
