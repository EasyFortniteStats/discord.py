from __future__ import annotations

import asyncio
from unittest.mock import Mock

import pytest

import discord
from discord.components import _component_factory
from discord.ui.view import ViewStore


def test_colour_picker_submission_and_roundtrip() -> None:
    picker = discord.ui.ColourPicker(custom_id='colour', default=discord.Colour(0x123456), required=False)
    payload = picker.to_component_dict()
    assert payload == {'type': 28, 'custom_id': 'colour', 'required': False, 'default': 0x123456}
    component = _component_factory(payload)
    restored = discord.ui.ColourPicker.from_component(component)
    assert restored.to_component_dict() == payload
    restored._handle_submit(None, {'type': 28, 'id': 1, 'custom_id': 'colour', 'value': 0}, {})
    assert restored.value == discord.Colour(0)
    restored._handle_submit(None, {'type': 28, 'id': 1, 'custom_id': 'colour', 'value': None}, {})
    assert restored.value is None


def test_colour_picker_invalid_default() -> None:
    with pytest.raises(ValueError):
        discord.ui.ColourPicker(default=discord.Colour(0x1000000))


def test_thumbnail_size_roundtrip() -> None:
    thumbnail = discord.ui.Thumbnail('https://example.com/image.png', size=discord.ThumbnailSize.small)
    payload = thumbnail.to_component_dict()
    component = _component_factory(payload)
    assert component.to_dict()['size'] == 4
    assert discord.ui.Thumbnail.from_component(component).size is discord.ThumbnailSize.small
    payload.pop('size')
    assert _component_factory(payload).size is discord.ThumbnailSize.large_responsive


@pytest.mark.asyncio
async def test_label_with_colour_picker_in_modal() -> None:
    picked: list[discord.Colour | None] = []

    class PickerModal(discord.ui.Modal, title='Pick a colour'):
        colour = discord.ui.Label(
            id=5, text='Colour', component=discord.ui.ColourPicker(id=6, custom_id='colour')
        )

        async def on_submit(self, interaction: discord.Interaction) -> None:
            assert isinstance(self.colour.component, discord.ui.ColourPicker)
            picked.append(self.colour.component.value)

    modal = PickerModal()
    payload = modal.to_components()[0]
    component = _component_factory(payload)
    assert isinstance(component, discord.LabelComponent)
    assert discord.ui.Label.from_component(component).to_component_dict() == payload

    store = ViewStore(Mock())
    store.add_view(modal)
    store.dispatch_modal(
        modal.custom_id,
        Mock(spec=discord.Interaction),
        [{'type': 18, 'id': 5, 'component': {'type': 28, 'id': 6, 'custom_id': 'colour', 'value': 0x123456}}],
        {},
    )
    await asyncio.wait_for(modal.wait(), timeout=1)
    assert picked == [discord.Colour(0x123456)]
