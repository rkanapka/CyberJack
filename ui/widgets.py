from kivy.properties import (
    AliasProperty,
    ColorProperty,
    ListProperty,
    NumericProperty,
    StringProperty,
)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.layout import Layout

DESIGN_WIDTH, DESIGN_HEIGHT = 1600, 900


class Stage(Layout):
    """A 16:9 area centred in the window.

    Each child has a `box`: [x, y, width, height] on a 1600x900 board,
    with y counted from the top. The stage scales it to the real window.
    """

    def add_widget(self, widget, *args, **kwargs):
        widget.fbind("box", self._trigger_layout)
        return super().add_widget(widget, *args, **kwargs)

    def remove_widget(self, widget, *args, **kwargs):
        widget.funbind("box", self._trigger_layout)
        return super().remove_widget(widget, *args, **kwargs)

    def on_size(self, *_):
        self._trigger_layout()

    def on_pos(self, *_):
        self._trigger_layout()

    def do_layout(self, *_):
        unit = min(self.width / DESIGN_WIDTH, self.height / DESIGN_HEIGHT)
        left = self.center_x - unit * DESIGN_WIDTH / 2
        top = self.center_y + unit * DESIGN_HEIGHT / 2
        for child in self.children:
            x, y, width, height = child.box
            child.unit = unit
            child.size = width * unit, height * unit
            child.pos = left + x * unit, top - (y + height) * unit


class StageLabel(Label):
    box = ListProperty([0, 0, 100, 100])
    unit = NumericProperty(1)


class Panel(StageLabel):
    """A label on a plate with two cut corners."""

    fill = ColorProperty([0, 0, 0, 1])
    outline = ColorProperty([0, 0, 0, 0])
    cut = NumericProperty(16)

    def _get_corners(self):
        x, y, right, top = self.x, self.y, self.right, self.top
        cut = self.cut * self.unit
        return [
            x, y, right - cut, y, right, y + cut,
            right, top, x + cut, top, x, top - cut,
        ]

    corners = AliasProperty(_get_corners, bind=("pos", "size", "cut", "unit"))

    def _get_mesh(self):
        points = self.corners
        return [
            value
            for i in range(0, len(points), 2)
            for value in (points[i], points[i + 1], 0, 0)
        ]

    mesh = AliasProperty(_get_mesh, bind=("corners",))


class StageButton(ButtonBehavior, Panel):
    pass


class StageImage(Image):
    box = ListProperty([0, 0, 100, 100])
    unit = NumericProperty(1)
    angle = NumericProperty(0)


class Chip(ButtonBehavior, StageImage):
    amount = NumericProperty(0)


class CardImage(StageImage):
    card_name = StringProperty("BACK")
