from types import SimpleNamespace
from unittest.mock import Mock, patch

from tasks.GoldYoukai.config import GoldYoukai
from tasks.GoldYoukai.script_task import ScriptTask


def test_timeout_and_teammate_battles_use_the_task_settings():
    task = ScriptTask.__new__(ScriptTask)
    settings = GoldYoukai()
    settings.general_battle.preset_enable = True
    task.config = SimpleNamespace(gold_youkai=settings)
    for method in ('goto_page', 'check_zones', 'create_room', 'ensure_public', 'create_ensure',
                   'screenshot', 'is_in_room', 'click_fire', 'run_general_battle', 'gold_exit'):
        setattr(task, method, Mock())
    task.appear = Mock(return_value=False)
    with patch('tasks.GoldYoukai.script_task.Timer') as timer:
        timer.return_value.reached.side_effect = [True, False]
        task.run()
    task.appear.assert_called_once_with(task.I_ADD_5_1)
    assert task.run_general_battle.call_count == 2
    for battle in task.run_general_battle.call_args_list:
        assert battle.kwargs['config'] is settings.general_battle
    assert not GoldYoukai().general_battle.preset_enable
