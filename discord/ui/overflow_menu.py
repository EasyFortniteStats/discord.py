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

import copy
import os
from typing import TYPE_CHECKING, Dict, Generator, List, Literal, Optional, TypeVar, Union, cast

from .item import Item
from ..components import MenuActionItem as MenuActionItemComponent, OverflowMenuComponent
from ..enums import ComponentType, MenuActionItemStyle
from ..partial_emoji import PartialEmoji, _EmojiTag

if TYPE_CHECKING:
    from typing_extensions import Self

    from .dynamic import DynamicItem
    from .view import LayoutView, View
    from ..emoji import Emoji
    from ..types.components import (
        MenuActionItem as MenuActionItemPayload,
        OverflowMenuComponent as OverflowMenuPayload,
        OverflowMenuGroup as OverflowMenuGroupPayload,
    )

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = ('MenuActionItem', 'OverflowMenuGroup', 'OverflowMenu')


class MenuActionItem(Item[V]):
    """An action in an :class:`OverflowMenu`.

    Override :meth:`callback` to respond when a user selects this action.
    Link actions open their URL directly.

    .. versionadded:: 2.8

    Parameters
    ----------
    label: :class:`str`
        The text displayed for the action, up to 80 characters.
    style: :class:`.MenuActionItemStyle`
        The style of the action. Passing a URL selects the link style.
    custom_id: Optional[:class:`str`]
        The ID sent in the interaction, up to 100 characters. One is generated
        if omitted for a non-link action.
    description: Optional[:class:`str`]
        The text below the label, up to 100 characters.
    url: Optional[:class:`str`]
        The URL of a link action, up to 512 characters.
    emoji: Optional[Union[:class:`str`, :class:`.Emoji`, :class:`.PartialEmoji`]]
        The emoji displayed next to the label.
    disabled: :class:`bool`
        Whether the action is disabled.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    __item_repr_attributes__ = ('label', 'style', 'custom_id', 'url', 'id')

    def __init__(
        self,
        *,
        label: str,
        style: MenuActionItemStyle = MenuActionItemStyle.default,
        custom_id: Optional[str] = None,
        description: Optional[str] = None,
        url: Optional[str] = None,
        emoji: Optional[Union[str, Emoji, PartialEmoji]] = None,
        disabled: bool = False,
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        self._provided_custom_id = custom_id is not None
        if url is not None:
            if custom_id is not None:
                raise TypeError('cannot mix url and custom_id')
            style = MenuActionItemStyle.link
        elif style is MenuActionItemStyle.link:
            raise TypeError('link menu action items require a url')
        elif custom_id is None:
            custom_id = os.urandom(16).hex()

        self.label: str = label
        self.style: MenuActionItemStyle = style
        self._custom_id: Optional[str] = custom_id
        self.description: Optional[str] = description
        self.url: Optional[str] = url
        self.emoji = emoji
        self.disabled: bool = disabled
        self.id = id

    @property
    def custom_id(self) -> Optional[str]:
        """Optional[:class:`str`]: The identifier sent when the action is selected."""
        return self._custom_id

    @custom_id.setter
    def custom_id(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError('custom_id must be a str or None')
        self._custom_id = value
        self._provided_custom_id = value is not None

    @property
    def emoji(self) -> Optional[PartialEmoji]:
        """Optional[:class:`.PartialEmoji`]: The emoji displayed next to the label."""
        return self._emoji

    @emoji.setter
    def emoji(self, value: Optional[Union[str, Emoji, PartialEmoji]]) -> None:
        if value is None:
            self._emoji = None
        elif isinstance(value, str):
            self._emoji = PartialEmoji.from_str(value)
        elif isinstance(value, _EmojiTag):
            self._emoji = value._to_partial()
        else:
            raise TypeError(f'expected str, Emoji, or PartialEmoji, received {value.__class__.__name__} instead')

    @property
    def type(self) -> Literal[ComponentType.menu_action_item]:
        return ComponentType.menu_action_item

    def _is_v2(self) -> bool:
        return True

    def is_dispatchable(self) -> bool:
        return self.custom_id is not None

    def is_persistent(self) -> bool:
        if self.style is MenuActionItemStyle.link:
            return self.url is not None
        return super().is_persistent()

    def copy(self) -> Self:
        new = copy.copy(self)
        if new.custom_id is not None and not new._provided_custom_id:
            new._custom_id = os.urandom(16).hex()
        return new

    def __deepcopy__(self, memo: Dict[int, object]) -> Self:
        return self.copy()

    def _refresh_component(self, component: MenuActionItemComponent) -> None:
        self.label = component.label
        self.style = component.style
        self._custom_id = component.custom_id
        self.description = component.description
        self.url = component.url
        self.emoji = component.emoji
        self.disabled = component.disabled
        self.id = component.id

    @classmethod
    def from_component(cls, component: MenuActionItemComponent) -> Self:
        return cls(
            label=component.label,
            style=component.style,
            custom_id=component.custom_id,
            description=component.description,
            url=component.url,
            emoji=component.emoji,
            disabled=component.disabled,
            id=component.id,
        )

    def to_component_dict(self) -> MenuActionItemPayload:
        component = MenuActionItemComponent._raw_construct(
            label=self.label,
            style=self.style,
            custom_id=self.custom_id,
            description=self.description,
            url=self.url,
            emoji=self.emoji,
            disabled=self.disabled,
            id=self.id,
        )
        return component.to_dict()


class OverflowMenuGroup:
    r"""A group of actions in an :class:`OverflowMenu`.

    .. versionadded:: 2.8

    Parameters
    ----------
    \*children: :class:`MenuActionItem`
        The actions in this group. A group must contain at least one action.
    label: Optional[:class:`str`]
        The header displayed above the group, up to 80 characters.
    """

    def __init__(self, *children: Item[Union[View, LayoutView]], label: Optional[str] = None) -> None:
        if not 1 <= len(children) <= 8:
            raise ValueError('an overflow menu group must contain 1 to 8 actions')
        if any(not isinstance(child, Item) or child.type is not ComponentType.menu_action_item for child in children):
            raise TypeError('an overflow menu group can only contain menu action items')

        self.label: Optional[str] = label
        self._children: List[Item[Union[View, LayoutView]]] = list(children)

    @property
    def children(self) -> List[Item[Union[View, LayoutView]]]:
        """List[:class:`Item`]: The actions in the group."""
        return self._children.copy()

    def to_dict(self) -> OverflowMenuGroupPayload:
        payload: OverflowMenuGroupPayload = {
            'components': [cast('MenuActionItemPayload', child.to_component_dict()) for child in self._children],
        }
        if self.label is not None:
            payload['label'] = self.label
        return payload


class OverflowMenu(Item[V]):
    r"""A button that opens a menu of grouped actions.

    This component can be placed in an :class:`ActionRow` or used as a
    :class:`Section` accessory in a :class:`LayoutView`.

    .. versionadded:: 2.8

    Parameters
    ----------
    \*groups: :class:`OverflowMenuGroup`
        The groups in the menu. The menu must contain one to eight actions
        across all groups.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    def __init__(self, *groups: OverflowMenuGroup, id: Optional[int] = None) -> None:
        super().__init__()
        if not 1 <= len(groups) <= 8:
            raise ValueError('an overflow menu must contain 1 to 8 groups')
        if not all(isinstance(group, OverflowMenuGroup) for group in groups):
            raise TypeError('an overflow menu can only contain overflow menu groups')
        if sum(len(group._children) for group in groups) > 8:
            raise ValueError('an overflow menu can contain at most 8 actions')

        self._groups = groups
        self.id = id
        for child in self.walk_children():
            child._parent = self

    @property
    def groups(self) -> List[OverflowMenuGroup]:
        """List[:class:`OverflowMenuGroup`]: The groups in the menu."""
        return list(self._groups)

    @property
    def type(self) -> Literal[ComponentType.overflow_menu]:
        return ComponentType.overflow_menu

    @property
    def _total_count(self) -> int:
        return 1 + sum(len(group._children) for group in self._groups)

    def _is_v2(self) -> bool:
        return True

    def _has_children(self) -> bool:
        return True

    def _update_view(self, view: Optional[V]) -> None:
        super()._update_view(view)
        for child in self.walk_children():
            child._update_view(view)

    def _swap_item(
        self, base: Item[Union[View, LayoutView]], new: DynamicItem[Item[Union[View, LayoutView]]], custom_id: str
    ) -> None:
        for group in self._groups:
            if base in group._children:
                group._children[group._children.index(base)] = new
                base._detach_view()
                new._parent = self
                new._update_view(self.view)
                return
        raise ValueError('the action does not belong to this overflow menu')

    def copy(self) -> Self:
        return copy.deepcopy(self, {id(self._view): self._view, id(self._parent): self._parent})

    def __deepcopy__(self, memo: Dict[int, object]) -> Self:
        new = copy.copy(self)
        memo[id(self)] = new
        new._groups = copy.deepcopy(self._groups, memo)
        for child in new.walk_children():
            child._parent = new
        return new

    def walk_children(self) -> Generator[Item[Union[View, LayoutView]], None, None]:
        """An iterator over the menu's actions in display order."""
        for group in self._groups:
            yield from group._children

    @classmethod
    def from_component(cls, component: OverflowMenuComponent) -> Self:
        return cls(
            *(
                OverflowMenuGroup(*(MenuActionItem.from_component(child) for child in group.children), label=group.label)
                for group in component.groups
            ),
            id=component.id,
        )

    def to_component_dict(self) -> OverflowMenuPayload:
        payload: OverflowMenuPayload = {'type': 25, 'groups': [group.to_dict() for group in self._groups]}
        if self.id is not None:
            payload['id'] = self.id
        return payload
