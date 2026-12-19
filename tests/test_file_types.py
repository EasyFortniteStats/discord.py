from __future__ import annotations

import discord
import pytest
from unittest.mock import AsyncMock, Mock
from discord import app_commands
from discord.components import FileUploadComponent


def test_file_upload_filter_round_trip() -> None:
    upload = discord.ui.FileUpload(custom_id='upload', file_types=['image', '.PDF'])
    payload = upload.to_component_dict()
    assert payload['file_types'] == ['image', '.PDF']
    restored = discord.ui.FileUpload.from_component(FileUploadComponent(payload))
    assert restored.file_types == ['image', '.PDF']
    restored.file_types = None
    assert 'file_types' not in restored.to_component_dict()


def test_file_upload_unfiltered_payload() -> None:
    assert 'file_types' not in discord.ui.FileUpload().to_component_dict()


@pytest.mark.parametrize('outer', [True, False])
def test_attachment_filter_decorator_order(outer: bool) -> None:
    async def callback(interaction: discord.Interaction, attachment: discord.Attachment) -> None:
        pass

    if outer:
        command = app_commands.file_types(attachment=['image', '.pdf'])(app_commands.command()(callback))
    else:
        command = app_commands.command()(app_commands.file_types(attachment=['image', '.pdf'])(callback))

    parameter = command.get_parameter('attachment')
    assert parameter is not None
    assert parameter.file_types == ['image', '.pdf']
    assert command._params['attachment'].to_dict()['file_types'] == ['image', '.pdf']
    parameter.file_types.append('audio')
    assert parameter.file_types == ['image', '.pdf']


def test_attachment_filter_rejects_non_attachment() -> None:
    with pytest.raises(TypeError, match='attachment'):
        @app_commands.command()
        @app_commands.file_types(value=['image'])
        async def command(interaction: discord.Interaction, value: str) -> None:
            pass


def test_subscription_status_wire_values() -> None:
    assert discord.SubscriptionStatus(0) is discord.SubscriptionStatus.active
    assert discord.SubscriptionStatus(1) is discord.SubscriptionStatus.inactive
    assert discord.SubscriptionStatus(2) is discord.SubscriptionStatus.ending


@pytest.mark.asyncio
async def test_edit_fetched_command_preserves_attachment_filters() -> None:
    data = {
        'id': '1',
        'application_id': '2',
        'type': 1,
        'name': 'submit',
        'description': 'Submit files',
        'options': [
            {'type': 11, 'name': 'document', 'description': 'Document', 'file_types': ['.pdf']},
            {'type': 11, 'name': 'extra', 'description': 'Extra attachment'},
            {'type': 3, 'name': 'name', 'description': 'Name'},
        ],
    }
    state = Mock(application_id=2)
    state.http.edit_global_command = AsyncMock(return_value=data)
    command = app_commands.AppCommand(data=data, state=state)

    await command.edit(options=command.options)

    options = state.http.edit_global_command.await_args.args[2]['options']
    assert options[0]['file_types'] == ['.pdf']
    assert 'file_types' not in options[1]
    assert 'file_types' not in options[2]
