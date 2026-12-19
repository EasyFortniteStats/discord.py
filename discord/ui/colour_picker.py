from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Dict, Literal, Optional, TypeVar

from .item import Item
from ..colour import Colour
from ..components import ColourPickerComponent
from ..enums import ComponentType
from ..utils import MISSING

if TYPE_CHECKING:
    from .view import BaseView
    from ..interactions import Interaction
    from ..types.components import ColourPickerComponent as ColourPickerPayload
    from ..app_commands.namespace import ResolveKey
    from ..types.interactions import ModalSubmitColourPickerInteractionData

__all__ = ('ColourPicker', 'ColorPicker')
V = TypeVar('V', bound='BaseView', covariant=True)


class ColourPicker(Item[V]):
    """A colour picker for use inside a modal :class:`Label`.

    .. versionadded:: 2.8

    Parameters
    ----------
    custom_id: :class:`str`
        Identifier returned with the modal submission.
        If omitted, one is generated.
    required: :class:`bool`
        Whether a colour must be selected.
    default: Optional[:class:`discord.Colour`]
        Initially selected colour.
    id: Optional[:class:`int`]
        Component identifier.
    """

    def __init__(
        self,
        *,
        custom_id: str = MISSING,
        required: bool = True,
        default: Optional[Colour] = None,
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        self._provided_custom_id = custom_id is not MISSING
        custom_id = os.urandom(16).hex() if custom_id is MISSING else custom_id
        if not isinstance(custom_id, str):
            raise TypeError('custom_id must be a str')
        self._custom_id = custom_id
        self.required = required
        self.default = default
        self.id = id
        self._value: Optional[Colour] = None

    @property
    def custom_id(self) -> str:
        """:class:`str`: The identifier returned with the modal submission."""
        return self._custom_id

    @custom_id.setter
    def custom_id(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError('custom_id must be a str')
        self._custom_id = value
        self._provided_custom_id = True

    @property
    def default(self) -> Optional[Colour]:
        """Optional[:class:`discord.Colour`]: The initially selected colour."""
        return self._default

    @default.setter
    def default(self, value: Optional[Colour]) -> None:
        if value is not None:
            if not isinstance(value, Colour):
                raise TypeError('default must be a Colour or None')
            if not 0 <= value.value <= 0xFFFFFF:
                raise ValueError('default must be an RGB colour')
        self._default = value

    @property
    def type(self) -> Literal[ComponentType.colour_picker]:
        return ComponentType.colour_picker

    @property
    def width(self) -> int:
        return 5

    @property
    def value(self) -> Optional[Colour]:
        """Optional[:class:`discord.Colour`]: The selected colour, if any."""
        return self._value

    def to_component_dict(self) -> ColourPickerPayload:
        data: ColourPickerPayload = {'type': 28, 'custom_id': self.custom_id, 'required': self.required}
        if self.id is not None:
            data['id'] = self.id
        if self.default is not None:
            data['default'] = self.default.value
        return data

    def _handle_submit(
        self, interaction: Interaction, data: ModalSubmitColourPickerInteractionData, resolved: Dict[ResolveKey, Any]
    ) -> None:
        value = data.get('value')
        self._value = Colour(value) if value is not None else None

    def _refresh_component(self, component: ColourPickerComponent) -> None:
        self.custom_id = component.custom_id
        self.required = component.required
        self.default = Colour(component.default) if component.default is not None else None
        self.id = component.id

    @classmethod
    def from_component(cls, component: ColourPickerComponent) -> ColourPicker:
        return cls(
            custom_id=component.custom_id,
            required=component.required,
            default=Colour(component.default) if component.default is not None else None,
            id=component.id,
        )

    def is_dispatchable(self) -> bool:
        return False


ColorPicker = ColourPicker
