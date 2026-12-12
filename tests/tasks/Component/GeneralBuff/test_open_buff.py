from types import SimpleNamespace

import pytest

from module.atom.image import RuleImage
from module.base import timer
from module.exception import GameStuckError
from tasks.Component.GeneralBuff.general_buff import GeneralBuff
from tasks.Component.SwitchAccount.assets import SwitchAccountAssets


PROFILE = SwitchAccountAssets.I_SA_USER_CENTER_PROFILE
CLOSE = GeneralBuff.I_UI_BACK_RED
BUFF = GeneralBuff.I_BUFF_1
CLOUD = GeneralBuff.I_CLOUD
AWAKE = GeneralBuff.I_AWAKE


class BuffReplay(GeneralBuff):
    def __init__(self, monkeypatch, frames):
        self.frames = iter(frames)
        self.actions = []
        self.interval_timer = {}
        self.now = 100.0
        self.device = SimpleNamespace(click=self.record, swipe=self.record)
        monkeypatch.setattr(timer, 'time', SimpleNamespace(time=lambda: self.now))
        monkeypatch.setattr(RuleImage, 'match', lambda rule, image, **kwargs: rule in image)

    def screenshot(self):
        self.now += 0.5
        self.device.image = next(self.frames, None)
        assert self.device.image is not None, 'Buff opening did not finish in time'

    def record(self, *args, control_name, **kwargs):
        self.actions.append(control_name)


@pytest.mark.parametrize('initial', [[], [(BUFF,)]])
def test_settings_before_or_after_tapping_buff(monkeypatch, initial):
    task = BuffReplay(monkeypatch, initial + [
        (PROFILE, BUFF), (PROFILE, CLOSE, BUFF), (PROFILE, CLOSE, CLOUD, AWAKE),
        (BUFF,), (BUFF,), (CLOUD,), (CLOUD, AWAKE),
    ])
    task.open_buff()
    assert task.actions == [BUFF.name] * len(initial) + [CLOSE.name, BUFF.name, task.S_BUFF_UP.name]


def test_does_not_dismiss_unrelated_popup_or_swipe_outside_panel(monkeypatch):
    task = BuffReplay(monkeypatch, [(CLOSE,), (BUFF,), (CLOUD, AWAKE)])
    task.open_buff()
    assert task.actions == [BUFF.name]


@pytest.mark.parametrize('frame', [(), (PROFILE, CLOSE), (BUFF,), (CLOUD,)])
def test_open_buff_has_a_deadline_even_when_actions_repeat(monkeypatch, frame):
    task = BuffReplay(monkeypatch, [frame] * 32)
    with pytest.raises(GameStuckError, match='[Bb]uff'):
        task.open_buff()
