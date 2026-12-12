from unittest.mock import Mock, call

import pytest

from tasks.Component.SwitchAccount.assets import SwitchAccountAssets
from tasks.Exploration.config import Exploration
from tasks.Exploration.solo import ScriptTask


@pytest.mark.parametrize('frames,random_clicks,prepare', [
    ([ScriptTask.I_CHECK_MAIN], 0, True),
    ([ScriptTask.I_BUFF_1], 0, True),
    ([SwitchAccountAssets.I_SA_USER_CENTER_PROFILE], 0, True),
    ([None, ScriptTask.I_CHECK_MAIN], 1, True),
    ([None, None, None], 2, True),
    ([ScriptTask.I_E_SETTINGS_BUTTON], 0, False),
])
def test_exploration_startup_only_clicks_on_unknown_screens(frames, random_clicks, prepare):
    task = object.__new__(ScriptTask)
    task._config = Exploration()
    task.screenshot = Mock(side_effect=frames)
    task.appear = lambda asset, **kwargs: asset is frames[task.screenshot.call_count - 1]
    task.click = Mock(return_value=True)
    task.pre_process = Mock()
    task.run_solo = Mock()
    task.post_process = Mock()

    task.run()

    assert task.click.call_args_list == [call(task.C_SAFE_RANDOM, interval=1.5)] * random_clicks
    assert task.pre_process.call_count == int(prepare)
    task.run_solo.assert_called_once_with()
