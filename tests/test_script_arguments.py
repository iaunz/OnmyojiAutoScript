import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from module.config.config_model import ConfigModel


@pytest.mark.parametrize('kind, raw, expected', [
    ('boolean', ' False ', False),
    ('boolean', '1', True),
    ('time_delta', '12 03:04:05', timedelta(days=12, hours=3, minutes=4, seconds=5)),
    ('time_delta', '0 00:00:00', timedelta()),
])
def test_script_argument_conversion(monkeypatch, kind, raw, expected):
    from module.server import script_router

    config = Mock()
    monkeypatch.setattr(script_router.mm, 'config_cache', lambda name: config)
    asyncio.run(script_router.script_task('demo', 'Task', 'group', 'arg', kind, raw))
    config.model.script_set_arg.assert_called_once_with('Task', 'group', 'arg', expected)


@pytest.mark.parametrize('kind, raw', [
    ('boolean', 'off'),
    ('boolean', '2'),
    ('time_delta', '00 24:00:00'),
    ('time_delta', '01 10:60:00'),
    ('time_delta', '01 10:00:60'),
    ('time_delta', '01 10:00:00extra'),
])
def test_invalid_argument_rejected_before_write(monkeypatch, kind, raw):
    from module.server import script_router

    cache = Mock()
    monkeypatch.setattr(script_router.mm, 'config_cache', cache)
    with pytest.raises(HTTPException) as error:
        asyncio.run(script_router.script_task('demo', 'Task', 'group', 'arg', kind, raw))
    assert error.value.status_code == 400
    cache.assert_not_called()


def test_task_schema_resolves_wrapped_and_inline_enums():
    choices = ['a', 'b']
    reference = {'$ref': '#/$defs/Mode'}
    task = Mock()
    task.model_json_schema.return_value = {
        'properties': {'group': {'allOf': [{'$ref': '#/$defs/Group'}]}},
        '$defs': {
            'Mode': {'type': 'string', 'enum': choices},
            'Group': {'properties': {
                'direct': {**reference, 'default': 'a'},
                'wrapped': {'allOf': [reference], 'default': 'a'},
                'inline': {'type': 'string', 'enum': choices, 'default': 'a'},
            }},
        },
    }
    task.model_dump.return_value = {'group': {'inline': 'b'}}
    items = ConfigModel.script_task(SimpleNamespace(example=task), 'Example')['group']
    assert [item['value'] for item in items] == ['a', 'a', 'b']
    assert all(item['type'] == 'enum' and item['enumEnum'] == choices for item in items)
