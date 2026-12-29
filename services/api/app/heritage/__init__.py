"""The World Heritage section (PRD 4.6, H1 and H2; phase 6, docs/proposals/heritage.md, notice #210).

Ali chose option A on 2026-12-28: a first set of countries, written from published sources that
each entry names, and reviewed by Ali before it is published. The content is one JSON file per
country in this folder, named by its ISO 3166-1 alpha-2 code (SD.json), and reviewed in pull
requests like any change; merging a file is publishing it. No table and no migration.

Each file:

    {"country": "SD",
     "dresses": [{"key": "jalabiya",
                  "name": {"ar": "...", "en": "..."},
                  "origin": {"ar": "...", "en": "..."},
                  "occasions": {"ar": "...", "en": "..."},
                  "how_to_wear": {"ar": "...", "en": "..."},
                  "sources": [{"title": "...", "url": "https://..."}]}]}

Every text is in both languages; every dress has at least one source on https. Wikipedia is not
a source: its licence (CC BY-SA) asks that adapted text carry the same licence, which this
repository's does not allow. The apps name the countries and sort them in the reader's language
(H1: alphabetical, no regions, no country put first).
"""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FOLDER = Path(__file__).parent
ARABIC = re.compile(r"[\u0600-\u06FF]")
NOT_SOURCES = ("wikipedia.org", "wikimedia.org", "wikiwand.com")


class HeritageText(BaseModel):
    """One text in both languages."""

    model_config = ConfigDict(extra="forbid")

    ar: str = Field(min_length=1, max_length=1200)
    en: str = Field(min_length=1, max_length=1200)

    @model_validator(mode="after")
    def _languages(self) -> "HeritageText":
        if not self.ar.strip() or not self.en.strip():
            raise ValueError("both languages are needed")
        if not ARABIC.search(self.ar):
            raise ValueError(f"the Arabic text has no Arabic letters: {self.ar[:40]!r}")
        if ARABIC.search(self.en):
            raise ValueError(f"the English text has Arabic letters: {self.en[:40]!r}")
        return self


class HeritageSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    url: str = Field(max_length=500)

    @field_validator("url")
    @classmethod
    def _url(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.netloc:
            raise ValueError(f"a source needs an https address: {value!r}")
        host = parts.netloc.lower()
        if any(host == bad or host.endswith("." + bad) for bad in NOT_SOURCES):
            raise ValueError(f"Wikipedia is not a source here (its licence): {value!r}")
        return value


class HeritageDress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=r"^[a-z][a-z0-9-]{1,39}$")
    name: HeritageText
    origin: HeritageText
    occasions: HeritageText
    how_to_wear: HeritageText
    sources: list[HeritageSource] = Field(min_length=1)


class HeritageCountry(BaseModel):
    """One country's traditional dress (H2), with the sources each entry was written from."""

    model_config = ConfigDict(extra="forbid")

    country: str = Field(pattern=r"^[A-Z]{2}$")
    dresses: list[HeritageDress] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> "HeritageCountry":
        keys = [dress.key for dress in self.dresses]
        if len(keys) != len(set(keys)):
            raise ValueError(f"{self.country}: two dresses share a key")
        return self


class Content(BaseModel):
    """Every country, by code, and a version that changes whenever any file does."""

    countries: dict[str, HeritageCountry]
    version: str


def read(folder: Path = FOLDER) -> Content:
    """Read and check every file; a bad file is an error, never left out quietly."""
    countries: dict[str, HeritageCountry] = {}
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.json")):
        raw = path.read_bytes()
        digest.update(path.name.encode() + b"\0" + raw + b"\0")
        country = HeritageCountry.model_validate(json.loads(raw))
        if path.stem != country.country:
            raise ValueError(f"{path.name} holds {country.country}: a file is named by its country's code")
        countries[country.country] = country
    return Content(countries=countries, version=digest.hexdigest()[:16])


@lru_cache(maxsize=1)
def content() -> Content:
    return read()
