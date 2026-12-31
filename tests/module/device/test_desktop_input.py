from types import SimpleNamespace
from unittest.mock import patch

import pytest

from module.base.cBezier import human_track
from module.device.device import Device
from module.device.method.windows_impl import Window
from tasks.Script.config_antiban import AntiBan


@pytest.mark.parametrize('start,end', [((10, 10), (10, 10)), ((10, 10), (10, 11)), ((10, 10), (10, 200))])
def test_degenerate_swipe_still_reaches_endpoint(start, end):
    points = human_track(start, end)
    assert points
    assert tuple(points[-1]) == end
    # The quadratic control point can move by 14% of the distance.
    # Its weight on the curve never exceeds one half.
    assert all(abs(x - start[0]) <= 0.07 * (end[1] - start[1]) + 0.5 for x, _ in points)
    assert [y for _, y in points] == sorted(y for _, y in points)


@pytest.mark.parametrize('start,end', [((0, 0), (0, 719)), ((0, 719), (1279, 719))])
def test_edge_swipes_stay_in_bounds_and_land_on_target(start, end):
    with patch('module.base.cBezier.random.random', return_value=0.1), \
            patch('module.base.cBezier.random.uniform', side_effect=[0.14, 10]):
        points = human_track(start, end, interval=1, bounds=(1280, 720))
    assert len(points) == 80
    assert all(0 <= x < 1280 and 0 <= y < 720 for x, y in points)
    assert tuple(points[-1]) == end


def test_idle_wait_is_opt_in_and_skips_recovery_and_settlement():
    device = Device.__new__(Device)
    policy = AntiBan()
    device.config = SimpleNamespace(script=SimpleNamespace(anti_ban=policy),
                                    task=SimpleNamespace(command='Exploration'),
                                    model=SimpleNamespace(running_task=''))
    assert not device._humanize_mouse_timing_enabled()
    device._next_humanize_idle_at = 0
    with patch('module.device.device.time.sleep') as pause:
        device._humanize_idle_tick('Click')
        policy.humanize_idle_enable = True
        device.config.model.running_task = 'Restart'
        device._humanize_idle_tick('Click')
        device.config.model.running_task = 'Exploration'
        for button in ('GB_FALSE', 'GB_WIN', 'GB_REWARD', 'PREPARE'):
            device._humanize_idle_tick(button)
        pause.assert_not_called()
        device._humanize_idle_tick('Click')
        device._humanize_idle_tick('Click')
        pause.assert_called_once()
        assert 5 <= pause.call_args.args[0] <= 15


@pytest.mark.parametrize('size,expected', [((1280, 720), (640, 360)), ((1024, 576), (512, 288))])
def test_desktop_click_coordinates_follow_virtual_client_size(size, expected):
    window = SimpleNamespace(screenshot_size=(1280, 720), desktop_client_size_virtual=lambda: size)
    assert Window.desktop_message_coord(window, 640, 360) == expected
