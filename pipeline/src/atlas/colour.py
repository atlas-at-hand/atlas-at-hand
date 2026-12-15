"""OKLCH colour maths, ported from World at War's site/colors.js."""

from __future__ import annotations

import math


def _linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _encoded(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_oklch(colour: str) -> tuple[float, float, float]:
    """Lightness, chroma, and hue in degrees."""
    r, g, b = (_linear(int(colour[i : i + 2], 16) / 255) for i in (1, 3, 5))
    l = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    lightness = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s
    a_axis = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s
    b_axis = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
    return lightness, math.hypot(a_axis, b_axis), math.degrees(math.atan2(b_axis, a_axis)) % 360


def oklch_to_hex(lightness: float, chroma: float, hue: float) -> str:
    a = chroma * math.cos(math.radians(hue))
    b = chroma * math.sin(math.radians(hue))
    l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lightness - 0.0894841775 * a - 1.291485548 * b) ** 3
    channels = (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
    )
    return "#" + "".join(f"{math.floor(min(1, max(0, _encoded(c))) * 255 + 0.5):02x}" for c in channels)


def muted_fill(fill: str) -> str:
    """The paler twin of a state's colour, for states outside the war in view (mutedFill in colors.js)."""
    lightness, chroma, hue = hex_to_oklch(fill)
    return oklch_to_hex(min(0.95, lightness + 0.035), chroma * 0.45, hue)


def _strong(pastel: str) -> tuple[float, float]:
    """Chroma and hue for a people's colours."""
    _, chroma, hue = hex_to_oklch(pastel)
    return min(0.12, max(0.07, chroma * 1.6)), hue


def mark_colour(pastel: str) -> str:
    """A fuller colour in the hue of a pastel, for a people's soft mark on a light map (peopleColors in colors.js)."""
    return oklch_to_hex(0.74, *_strong(pastel))


def line_ink(pastel: str) -> str:
    """A strong ink in the hue of a pastel fill, for lines on a light map (peopleColors in colors.js)."""
    return oklch_to_hex(0.42, *_strong(pastel))
