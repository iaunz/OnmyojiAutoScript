from unittest.mock import Mock

import pytest

from module.exception import ScriptError
from tasks.HeroTest import script_task


@pytest.mark.parametrize('regular,bonus,expected', [
    ([0, 0, 42], [0, 0], True),
    ([0, 0], [0, 1], True),
    ([0, 0, 0], [0, 0, 0], False),
])
def test_ticket_count_retries_fresh_frames(monkeypatch, regular, bonus, expected):
    task = Mock()
    frames = iter(range(len(regular)))
    task.screenshot.side_effect = lambda: setattr(task.device, 'image', next(frames))
    task.O_ART_WAR_CARD.ocr.side_effect = lambda image: (regular[image], 0, 50)
    task.O_ART_WAR_CARD_PLUS.ocr.side_effect = lambda image: bonus[image]
    monkeypatch.setattr(script_task, 'sleep', Mock())
    assert script_task.ScriptTask.check_art_war_card(task) is expected
    assert task.screenshot.call_count == len(regular)


def test_screenshot_error_is_propagated():
    task = Mock()
    task.screenshot.side_effect = ScriptError('screenshot failed')
    with pytest.raises(ScriptError, match='screenshot failed'):
        script_task.ScriptTask.check_art_war_card(task)
