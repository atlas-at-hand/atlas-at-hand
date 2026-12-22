"""Checks content against English Wikipedia. Run from pipeline/ with `uv run python`.

facts.py titles <city>              which articles cited in content/<city>/ do not exist or have moved
facts.py say "<article>" <regex>... what an article says around each pattern
"""

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml

from atlas.paths import REPO


def ask(**query) -> dict:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "redirects": 1, **query})
    for wait in (20, 40, 80, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "atlas-pipeline"})) as answer:
                return json.load(answer)["query"]
        except urllib.error.HTTPError as error:
            if error.code != 429 or not wait:
                raise
            time.sleep(wait)
    raise AssertionError


def titles(city: str) -> None:
    folder = REPO / "content" / city
    cited = {title for landmark in yaml.safe_load((folder / "landmarks.yaml").read_text()) for title in (landmark["wiki"], *landmark.get("also", []))}
    for file in folder.glob("*.yaml"):
        cited |= {urllib.parse.unquote(link).replace("_", " ") for link in re.findall(r'en\.wikipedia\.org/wiki/([^"\s\]]+)', file.read_text())}
    cited = sorted(cited)
    for i in range(0, len(cited), 40):
        answer = ask(titles="|".join(cited[i:i + 40]))
        for page in answer["pages"].values():
            if "missing" in page:
                print("missing:", page["title"])
        for move in answer.get("redirects", []):
            print("moved:", move["from"], "->", move["to"])
        time.sleep(1)
    print(len(cited), "articles checked")


def say(article: str, patterns: list[str]) -> None:
    text = next(iter(ask(prop="extracts", explaintext=1, titles=article)["pages"].values())).get("extract")
    if text is None:
        raise SystemExit(f"no such article: {article}")
    for pattern in patterns:
        for found in list(re.finditer(pattern, text))[:5]:
            print(f"- {pattern}:", text[max(0, found.start() - 140):found.end() + 140].replace("\n", " "))


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["titles", city]:
            titles(city)
        case ["say", article, *patterns] if patterns:
            say(article, patterns)
        case _:
            raise SystemExit(__doc__)
