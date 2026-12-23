"""What the hand-written files of content/peoples and content/routes share: years, sources and their check."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from atlas.chronology import parse_year

# The end of something that still goes on.
NOW = 9999


def _year(value: object) -> int:
    """A hand-written year: 760, "9500 BCE" or "now"."""
    if value == "now":
        return NOW
    if isinstance(value, int) and not isinstance(value, bool):
        if not 0 < value < 2100:
            raise ValueError(f"write a year before year 1 with its era, such as '500 BCE', not {value}")
        return value
    return parse_year(str(value))


Year = Annotated[int, BeforeValidator(_year)]
Point = tuple[Annotated[float, Field(ge=-180, le=180)], Annotated[float, Field(ge=-90, le=90)]]
Id = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Text = Annotated[str, Field(min_length=1), BeforeValidator(lambda text: " ".join(str(text).split()))]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(Strict):
    title: Text
    url: Annotated[str, Field(pattern=r"^https?://")] | None = None


ARTICLE = re.compile(r"https://en\.wikipedia\.org/wiki/([^#?\s]+)")


def _ask(titles: list[str]) -> dict:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "format": "json", "redirects": 1, "titles": "|".join(titles)})
    for wait in (20, 40, 80, 120, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "atlas-pipeline"})) as answer:
                return json.load(answer)["query"]
        except urllib.error.HTTPError as error:
            if error.code != 429 or not wait:
                raise
            asked = error.headers.get("Retry-After", "")
            time.sleep(max(wait, min(int(asked), 300) if asked.isdigit() else 0))
    raise AssertionError


def missing_articles(sources: Iterable[Source]) -> list[str]:
    """The articles of English Wikipedia among the sources that do not exist."""
    cited = sorted({urllib.parse.unquote(match[1]).replace("_", " ") for source in sources if source.url and (match := ARTICLE.match(source.url))})
    missing = []
    for start in range(0, len(cited), 40):
        answer = _ask(cited[start:start + 40])
        gone = {page["title"] for page in answer["pages"].values() if "missing" in page}
        missing += [title for title in cited[start:start + 40] if title in gone or title[:1].upper() + title[1:] in gone]
    return missing
