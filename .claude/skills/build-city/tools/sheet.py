"""uv run python sheet.py <out.png> <columns> <pictures...>: joins pictures into one, to look at them together."""

import sys

from PIL import Image

PANEL, CREDITS = 300, 815  # The side panel's width, and where the credits begin on a picture of 1400 by 900.

out, columns, *files = sys.argv[1:]
columns = int(columns)
pictures = [Image.open(file).convert("RGB") for file in files]
pictures = [p.crop((PANEL, 0, p.width, CREDITS)).resize((825, 611)) if p.size == (1400, 900) else p for p in pictures]
width, height = max(p.width for p in pictures), max(p.height for p in pictures)
sheet = Image.new("RGB", (width * columns, height * -(-len(pictures) // columns)))
for i, picture in enumerate(pictures):
    sheet.paste(picture, (i % columns * width, i // columns * height))
sheet.save(out)
