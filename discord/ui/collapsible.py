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
from typing import TYPE_CHECKING, Dict, Generator, List, Literal, Optional, TypeVar, cast

from .item import Item
from .view import _component_to_item
from ..enums import ComponentType

if TYPE_CHECKING:
    from typing_extensions import Self

    from .view import LayoutView
    from ..components import CollapsibleComponent
    from ..types.components import (
        CollapsibleComponent as CollapsiblePayload,
        CollapsibleItem as CollapsibleItemPayload,
        CollapsibleItemChildComponent as CollapsibleItemChildPayload,
    )

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = ('Collapsible', 'CollapsibleItem')

_ALLOWED_CHILDREN = (
    ComponentType.action_row,
    ComponentType.section,
    ComponentType.text_display,
    ComponentType.media_gallery,
    ComponentType.file,
    ComponentType.separator,
)


class CollapsibleItem:
    r"""An expandable item in a :class:`Collapsible`.

    .. versionadded:: 2.8

    Parameters
    ----------
    label: :class:`str`
        The heading of this item, up to 100 characters.
    \*children: :class:`Item`
        Components shown when the item is expanded. At least one is required.
    description: Optional[:class:`str`]
        The text below the heading, up to 100 characters.
    expanded: :class:`bool`
        Whether the item starts expanded.
    """

    def __init__(
        self,
        label: str,
        *children: Item[LayoutView],
        description: Optional[str] = None,
        expanded: bool = False,
    ) -> None:
        if not children:
            raise ValueError('a collapsible item must contain at least one component')
        if any(not isinstance(child, Item) or child.type not in _ALLOWED_CHILDREN for child in children):
            raise TypeError(
                'a collapsible item only accepts action rows, sections, text displays, media galleries, files, and separators'
            )

        self.label: str = label
        self.description: Optional[str] = description
        self.expanded: bool = expanded
        self._children = children

    @property
    def children(self) -> List[Item[LayoutView]]:
        """List[:class:`Item`]: The components shown when this item is expanded."""
        return list(self._children)

    def to_dict(self) -> CollapsibleItemPayload:
        payload: CollapsibleItemPayload = {
            'label': self.label,
            'expanded': self.expanded,
            'components': [cast('CollapsibleItemChildPayload', child.to_component_dict()) for child in self._children],
        }
        if self.description is not None:
            payload['description'] = self.description
        return payload


class Collapsible(Item[V]):
    r"""Groups components into items that users can expand or collapse.

    This component can be placed directly in a :class:`LayoutView` or
    inside a :class:`Container`.

    .. versionadded:: 2.8

    Parameters
    ----------
    \*items: :class:`CollapsibleItem`
        The items in this component. A collapsible must contain one to ten items.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    def __init__(self, *items: CollapsibleItem, id: Optional[int] = None) -> None:
        super().__init__()
        if not 1 <= len(items) <= 10:
            raise ValueError('a collapsible must contain 1 to 10 items')
        if any(not isinstance(item, CollapsibleItem) for item in items):
            raise TypeError('a collapsible can only contain collapsible items')

        self._items = items
        self.id = id
        for child in self._iter_children():
            child._parent = self

    @property
    def items(self) -> List[CollapsibleItem]:
        """List[:class:`CollapsibleItem`]: The expandable items in this component."""
        return list(self._items)

    @property
    def type(self) -> Literal[ComponentType.collapsible]:
        return ComponentType.collapsible

    @property
    def _total_count(self) -> int:
        return 1 + sum(child._total_count for child in self._iter_children())

    def _is_v2(self) -> bool:
        return True

    def _has_children(self) -> bool:
        return True

    def _iter_children(self) -> Generator[Item[LayoutView], None, None]:
        for item in self._items:
            yield from item._children

    def _update_view(self, view: Optional[V]) -> None:
        super()._update_view(view)
        for child in self._iter_children():
            child._update_view(view)

    def copy(self) -> Self:
        return copy.deepcopy(self, {id(self._view): self._view, id(self._parent): self._parent})

    def __deepcopy__(self, memo: Dict[int, object]) -> Self:
        new = copy.copy(self)
        memo[id(self)] = new
        new._items = copy.deepcopy(self._items, memo)
        for child in new._iter_children():
            child._parent = new
        return new

    def walk_children(self) -> Generator[Item[LayoutView], None, None]:
        """An iterator over the components nested in the collapsible."""
        for child in self._iter_children():
            yield child
            if child._has_children():
                yield from child.walk_children()  # type: ignore

    @classmethod
    def from_component(cls, component: CollapsibleComponent) -> Self:
        return cls(
            *(
                CollapsibleItem(
                    item.label,
                    *(_component_to_item(child) for child in item.children),
                    description=item.description,
                    expanded=item.expanded,
                )
                for item in component.items
            ),
            id=component.id,
        )

    def to_component_dict(self) -> CollapsiblePayload:
        payload: CollapsiblePayload = {'type': 24, 'items': [item.to_dict() for item in self._items]}
        if self.id is not None:
            payload['id'] = self.id
        return payload
