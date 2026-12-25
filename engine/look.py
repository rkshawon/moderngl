"""A story's own house style: body shapes, faces, outline and colour finish.

`Scene(look=Look(...))` switches it on for one story. `Look()` with no arguments is the engine's own look, and a
scene without a look keeps every default, so other stories render exactly as before.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Look:
    name: str = "engine"
    face: int = 0  # 0 the engine's faces, 1 round eyes with whites, 2 tall glossy bean eyes
    ink: tuple = (0.141, 0.083, 0.167)  # outline and line colour
    outline: float = 1.0  # outline thickness
    body: str = "bean"  # torso shape: bean, pear or gumdrop
    head: float = 1.0  # head size
    limb: float = 1.0  # arm and leg thickness
    boots: bool = False  # round boots instead of thin feet
    hands: float = 1.0  # mitten size
    warmth: float = 0.0  # colour finish: -1 cool to 1 warm
    saturation: float = 1.0
    paper: float = 0.0  # paper-grain texture over the frame
    nose: bool = False  # a small soft nose on every face


ENGINE = Look()
current = ENGINE

# Torso width along its height (ten rings from the hips up) for each body shape.
BODIES = {
    "bean": (1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    "pear": (1, 1.07, 1.09, 1.1, 1.09, 1.0, 0.88, 0.84, 0.82, 1),
    "gumdrop": (1, 1.15, 1.18, 1.17, 1.12, 0.98, 0.84, 0.78, 0.72, 1),
}


def use(look):
    """Make `look` the one the rig and the renderer draw with (None means the engine's own)."""
    global current
    current = look or ENGINE
    return current
