from types import SimpleNamespace

import pytest

from module.base import timer
from tasks.OtherWorldTwilight.script_task import ScriptTask


@pytest.mark.parametrize('result,closes,expected', [
    ('I_SCA_SIX_STAR_BIG', True, True),
    ('I_UI_REWARD', True, True),
    ('I_OWT_EXCHANGE_NOT_ENOUGH', True, False),
    ('I_UI_REWARD', False, False),
])
def test_exchange_waits_for_dismissal_without_buying_twice(monkeypatch, result, closes, expected):
    task = object.__new__(ScriptTask)
    frame = 0
    clicks = []

    def screenshot():
        nonlocal frame
        frame += 1
        assert frame < 20

    def appear(rule):
        if frame == 0:
            return rule is task.I_OWT_SOUL_EXCHANGE
        return rule is getattr(task, result) and (frame <= 2 or not closes)

    monkeypatch.setattr(timer, 'time', SimpleNamespace(time=lambda: 100 + frame))
    task.appear = appear
    task.click = lambda rule, interval: clicks.append(rule)
    task.screenshot = screenshot
    assert task.exchange_soul_once() is expected
    assert clicks[0] is task.I_OWT_SOUL_EXCHANGE
    assert clicks[1:] and all(rule is task.C_SCA_SOULS_GET for rule in clicks[1:])
