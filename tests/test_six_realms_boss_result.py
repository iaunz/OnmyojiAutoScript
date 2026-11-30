from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from module.base import timer
from tasks.SixRealms.moon_sea.moon_sea import MoonSea


@pytest.mark.parametrize('portrait_name, after', [('I_BOSS_SHUTU', 12), ('I_BOSS_SHUTU2', 1)])
def test_settlement_accepts_either_portrait_on_the_frame_it_appears(monkeypatch, portrait_name, after):
    task = object.__new__(MoonSea)
    task.device = SimpleNamespace(stuck_record_clear=Mock(), stuck_record_add=Mock())
    task.ui_click_until_disappear = Mock()
    task.ui_click = Mock()
    frames = 0

    def screenshot():
        nonlocal frames
        frames += 1
        assert frames <= 22

    task.screenshot = screenshot
    portrait = getattr(task, portrait_name)
    task.appear = lambda rule: (rule is task.I_BOSS_SHARE and frames == 1) or (
        rule is portrait and frames == 1 + after)
    monkeypatch.setattr(timer, 'time', SimpleNamespace(time=lambda: 100.0 + frames))
    assert task.boss_battle() is True
    task.ui_click.assert_called_once_with(portrait, stop=task.I_MSTART)
