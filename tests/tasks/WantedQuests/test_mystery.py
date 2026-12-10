from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from tasks.WantedQuests.script_task import ScriptTask


@pytest.mark.parametrize('remaining, expected', [
    ([], (-2, -2, -2)),
    (['犬神', '1/3'], (1, 1, 3)),
])
def test_mystery_quest_does_not_trigger_earlier_ocr_fallback(remaining, expected):
    task = Mock()
    task.O_WQ_TEXT_ALL.roi = (0, 0, 200, 300)
    box = np.array([[0, 0], [40, 0], [40, 20], [0, 20]])
    lines = ['悬赏封印', '杂字', '？？？', '0/3', *remaining]
    task.O_WQ_TEXT_ALL.detect_and_ocr.return_value = [
        SimpleNamespace(ocr_text=line, box=box) for line in lines
    ]
    assert ScriptTask.find_wq(task, None)[:3] == expected
