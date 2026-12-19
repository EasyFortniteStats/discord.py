"""
The MIT License (MIT)

Copyright (c) 2015-present Rapptz

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import discord
from discord.components import _component_factory
from discord.ui.view import ViewStore


def make_menu() -> discord.ui.OverflowMenu:
    action = discord.ui.MenuActionItem(
        label='Edit', custom_id='edit', id=12, style=discord.MenuActionItemStyle.danger, emoji='✏️'
    )
    link = discord.ui.MenuActionItem(label='Help', url='https://example.com/help')
    return discord.ui.OverflowMenu(
        discord.ui.OverflowMenuGroup(action, label='Actions'),
        discord.ui.OverflowMenuGroup(link),
    )


@pytest.mark.parametrize('accessory', [False, True])
def test_nested_message_components_roundtrip(accessory: bool) -> None:
    menu = make_menu()
    layout = (
        discord.ui.Section('Details', accessory=menu)
        if accessory
        else discord.ui.ActionRow(discord.ui.Button(label='Button', custom_id='button'), menu)
    )
    entry = discord.ui.CollapsibleItem('Information', layout, description='Details and actions', expanded=True)
    view = discord.ui.LayoutView(timeout=None).add_item(discord.ui.Container(discord.ui.Collapsible(entry, id=1)))

    payload = view.to_components()
    assert payload[0]['components'][0]['type'] == 24
    assert payload[0]['components'][0]['items'][0]['expanded'] is True
    menu_payload = menu.to_component_dict()
    assert menu_payload['type'] == 25
    assert menu_payload['groups'][0]['components'][0]['style'] == 2
    assert 'custom_id' not in menu_payload['groups'][1]['components'][0]

    component = _component_factory(payload[0])
    assert component is not None
    rebuilt = discord.ui.LayoutView.from_message(SimpleNamespace(components=[component]), timeout=None)
    assert rebuilt.to_components() == payload
    action = rebuilt.find_item(12)
    assert isinstance(action, discord.ui.MenuActionItem)
    assert action.view is rebuilt
    assert isinstance(action.parent, discord.ui.OverflowMenu)
    assert rebuilt.total_children_count == len(list(rebuilt.walk_children())) == 7


def test_nested_component_count_updates() -> None:
    view = discord.ui.LayoutView()
    row = discord.ui.ActionRow()
    section = discord.ui.Section('Details', accessory=discord.ui.Button(label='Button'))
    view.add_item(discord.ui.Collapsible(discord.ui.CollapsibleItem('Actions', row, section)))
    assert view.total_children_count == 5

    menu = make_menu()
    row.add_item(menu)
    assert view.total_children_count == 8
    row.clear_items()
    assert view.total_children_count == 5
    assert menu.view is None
    assert all(action.view is None for action in menu.walk_children())

    section.accessory = menu
    assert view.total_children_count == 7
    section.accessory = discord.ui.Button(label='Updated')
    assert view.total_children_count == 5
    assert menu.view is None


def test_declarative_collapsibles_copy_components() -> None:
    class Details(discord.ui.LayoutView):
        detail = discord.ui.Container(
            discord.ui.Collapsible(discord.ui.CollapsibleItem('Actions', discord.ui.Section('Actions', accessory=make_menu())))
        )

    first = Details()
    second = Details()
    first_action = first.find_item(12)
    second_action = second.find_item(12)
    assert first_action is not second_action
    assert first_action is not None
    assert first_action.view is first
    assert first_action.parent is not None
    assert first_action.parent.parent is not None
    assert first_action.parent.parent.parent is not None
    assert first_action.parent.parent.parent.parent is first.detail


def test_nested_menu_actions_require_explicit_ids_for_persistence() -> None:
    action = discord.ui.MenuActionItem(label='Edit')
    link = discord.ui.MenuActionItem(label='Help', url='https://example.com/help')
    menu = discord.ui.OverflowMenu(discord.ui.OverflowMenuGroup(action, link))
    view = discord.ui.LayoutView(timeout=None).add_item(discord.ui.ActionRow(menu))
    assert view.is_dispatchable()
    assert not view.is_persistent()
    action.custom_id = 'edit'
    assert view.is_persistent()


@pytest.mark.asyncio
async def test_nested_menu_action_dispatch_and_refresh() -> None:
    selected = asyncio.Event()
    updated = discord.ui.MenuActionItem(label='Updated', custom_id='dispatch', id=29)

    class Action(discord.ui.MenuActionItem):
        async def callback(self, interaction: discord.Interaction) -> None:
            selected.set()

    action = Action(label='Original', custom_id='dispatch')
    section = discord.ui.Section('Details', accessory=discord.ui.OverflowMenu(discord.ui.OverflowMenuGroup(action)))
    menu_view = discord.ui.LayoutView(timeout=None).add_item(
        discord.ui.Collapsible(discord.ui.CollapsibleItem('More', section))
    )
    store = ViewStore(Mock())
    store.add_view(menu_view, message_id=1)

    new_section = discord.ui.Section('Details', accessory=discord.ui.OverflowMenu(discord.ui.OverflowMenuGroup(updated)))
    new_layout = discord.ui.Collapsible(discord.ui.CollapsibleItem('More', new_section))
    store.update_from_message(1, [new_layout.to_component_dict()])
    assert action.label == 'Updated'
    assert action.id == 29

    interaction = Mock(spec=discord.Interaction, message=SimpleNamespace(id=1), data={'component_type': 26})
    store.dispatch_view(26, 'dispatch', interaction)
    await asyncio.wait_for(selected.wait(), timeout=1)
