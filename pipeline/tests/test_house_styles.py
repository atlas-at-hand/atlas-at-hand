"""House tiles store a style's number, so buildings.KINDS and STYLES in web/src/city/tiles.ts must list the same styles in
the same order. The comment above each run of `style(` calls names the styles of that run."""

import re
from pathlib import Path

from atlas.derivations.city import buildings

TILES = Path(__file__).resolve().parents[2] / "web" / "src" / "city" / "tiles.ts"


def styles_block() -> str:
    text = TILES.read_text()
    block = text[text.index("const STYLES: Style[] = ["):]
    return block[: block.index("\n];")]


def web_styles():
    """The style names of tiles.ts in order, one per `style(` call, from the comments above the calls."""
    block = styles_block()
    names, comment, calls = [], [], 0

    def close():
        if not comment and not calls:
            return
        named = [n.strip() for n in re.sub(r"\([^)]*\)", "", " ".join(comment)).split(",") if n.strip()]
        assert len(named) == calls, f"{named} name {len(named)} styles, but {calls} style( calls follow them"
        names.extend(named)

    for line in block.splitlines()[1:]:
        line = line.strip()
        if line.startswith("//"):
            if calls:
                close()
                comment, calls = [], 0
            comment.append(line[2:])
        elif line.startswith("style("):
            calls += 1
    close()
    return names


def test_house_styles_match_the_web():
    assert web_styles() == list(buildings.KINDS)


def test_gabled_styles_match_the_web():
    calls = re.split(r"\n\s*style\(", styles_block())[1:]
    gabled = [name for name, call in zip(web_styles(), calls, strict=True) if "gable: true" in call]
    assert gabled == list(buildings.GABLED)
