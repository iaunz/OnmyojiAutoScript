"""Replay friend placement with existing realm templates and no device."""
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from tasks.KekkaiUtilize.script_task import ScriptTask


RIGHT = ScriptTask.I_U_ADD_1
LEFT = ScriptTask.I_U_ADD_2


def frame(*rules):
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    for rule in rules:
        x, y, w, h = rule.roi_front
        image[y:y + h, x:x + w] = rule.image
    return image


def replay(*frames):
    task = ScriptTask.__new__(ScriptTask)
    task.first_utilize = False
    task.interval_timer = {}
    task.device = SimpleNamespace(image=None)
    task.switch_friend_list = Mock()
    task._select_optimal_resource_card = Mock(return_value=True)
    task.switch_shikigami_class = Mock()
    task.wait_until_stable = Mock()
    task.save_image = Mock()
    task.click = Mock(return_value=True)
    images = iter(frames)
    task.screenshot = Mock(side_effect=lambda: setattr(task.device, 'image', next(images)))
    return task


@pytest.mark.parametrize('before, after', [
    ((RIGHT, LEFT), (RIGHT,)),
    ((RIGHT, LEFT), (LEFT,)),
    ((RIGHT,), ()),
    ((LEFT,), ()),
])
def test_placement_stops_when_either_open_slot_fills(before, after):
    available = frame(*before)
    task = replay(frame(ScriptTask.I_U_ENTER_REALM), available, available, available, frame(*after))
    assert task.run_utilize() is True
    task.click.assert_called_once_with(task.C_SHIKIGAMI_LEFT_7, interval=1.5)
    task.save_image.assert_not_called()


def test_full_realm_does_not_start_selection():
    task = replay(frame(ScriptTask.I_U_ENTER_REALM), frame(ScriptTask.I_CHECK_FRIEND_REALM_1), frame())
    assert task.run_utilize() is True
    task.switch_shikigami_class.assert_not_called()
    task.click.assert_not_called()


def test_recheck_after_class_switch_uses_only_remaining_slot():
    both = frame(RIGHT, LEFT)
    task = replay(frame(ScriptTask.I_U_ENTER_REALM), both, both, frame(RIGHT), frame())
    assert task.run_utilize() is True
    task.click.assert_called_once_with(task.C_SHIKIGAMI_LEFT_7, interval=1.5)


def test_last_slot_taken_during_class_switch_prevents_click():
    available = frame(RIGHT)
    task = replay(frame(ScriptTask.I_U_ENTER_REALM), available, available, frame())
    assert task.run_utilize() is True
    task.switch_shikigami_class.assert_called_once()
    task.click.assert_not_called()


def test_growth_still_uses_single_marker():
    task = replay(frame(ScriptTask.I_RS_NO_ADD), frame())
    task.set_shikigami(stop_image=task.I_RS_NO_ADD)
    task.click.assert_called_once_with(task.C_SHIKIGAMI_LEFT_7, interval=1.5)
