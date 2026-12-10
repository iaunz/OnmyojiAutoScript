from unittest.mock import Mock

import pytest

from module.exception import GameStuckError
from tasks.BondlingFairyland import script_task


def replay_search(frames):
    task = Mock(spec=script_task.ScriptTask)
    screenshots = iter(frames)
    visible = set()
    clicks = []

    def screenshot():
        visible.clear()
        visible.update(next(screenshots))

    def click(button, interval):
        if button is task.I_BF_SEARSH and task.I_RALLY_LATER in visible:
            pytest.fail('Search click attempted behind the rally dialog')
        if button in visible:
            clicks.append(button)
            return True
        return False

    task.screenshot.side_effect = screenshot
    task.appear.side_effect = visible.__contains__
    task.click.side_effect = click
    task.appear_then_click.side_effect = click
    return task, clicks


def test_rally_after_last_search_click():
    frames = []
    task, clicks = replay_search(frames)
    search = task.I_BF_SEARSH
    rally = task.I_RALLY_LATER
    confirm = task.I_UI_CONFIRM_SAMLL
    frames.extend([[search]] * 5 + [[search, rally], [rally, confirm], []])
    assert script_task.ScriptTask.click_search(task)
    assert clicks == [search] * 5 + [rally, rally]


def test_search_stays_visible_after_five_clicks():
    frames = []
    task, clicks = replay_search(frames)
    frames.extend([[task.I_BF_SEARSH]] * 6)
    assert not script_task.ScriptTask.click_search(task)
    assert clicks == [task.I_BF_SEARSH] * 5


def test_stuck_rally_uses_recovery(monkeypatch):
    frames = []
    task, clicks = replay_search(frames)
    frames.extend([[task.I_RALLY_LATER]] * 2)
    monkeypatch.setattr(script_task.Timer, 'reached', Mock(side_effect=[False, True]))
    with pytest.raises(GameStuckError, match='Rally'):
        script_task.ScriptTask.click_search(task)
    assert clicks == [task.I_RALLY_LATER]
