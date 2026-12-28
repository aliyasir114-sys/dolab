"""World Heritage (PRD 4.6, H1 and H2; phase 6, notice #210): the countries and their traditional
dress, read from the reviewed files in app/heritage. The same for everyone signed in; it reads
nothing of theirs. Each answer carries the content's version as its ETag, so the Android app can
keep a copy and ask again with If-None-Match (304 when nothing changed)."""
from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel

from .. import heritage
from ..deps import CurrentUser
from ..heritage import HeritageCountry, HeritageText

router = APIRouter(prefix="/heritage", tags=["heritage"])


class HeritageNameOut(BaseModel):
    key: str
    name: HeritageText


class HeritageSummaryOut(BaseModel):
    """A country in the list (H1): its code, which the apps name and sort in the reader's
    language, and the names of its dresses."""

    country: str
    dresses: list[HeritageNameOut]


class HeritageIndexOut(BaseModel):
    version: str
    countries: list[HeritageSummaryOut]


class HeritageAllOut(BaseModel):
    """Everything at once, for reading without a connection."""

    version: str
    countries: list[HeritageCountry]


def _fresh(request: Request, response: Response, version: str) -> bool:
    """Set the ETag; True when the caller already has this version."""
    tag = f'"{version}"'
    response.headers["ETag"] = tag
    return tag in [part.strip() for part in request.headers.get("if-none-match", "").split(",")]


def _not_modified(version: str) -> Response:
    return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers={"ETag": f'"{version}"'})


@router.get("", response_model=HeritageIndexOut, responses={304: {"description": "Not modified"}})
def countries(user: CurrentUser, request: Request, response: Response):
    """The countries with heritage entries, by code, each with its dresses' names."""
    found = heritage.content()
    if _fresh(request, response, found.version):
        return _not_modified(found.version)
    return HeritageIndexOut(version=found.version, countries=[
        HeritageSummaryOut(country=code, dresses=[HeritageNameOut(key=d.key, name=d.name) for d in entry.dresses])
        for code, entry in sorted(found.countries.items())])


@router.get("/all", response_model=HeritageAllOut, responses={304: {"description": "Not modified"}})
def everything(user: CurrentUser, request: Request, response: Response):
    """Every country with every field, for the Android app to keep for reading offline."""
    found = heritage.content()
    if _fresh(request, response, found.version):
        return _not_modified(found.version)
    return HeritageAllOut(version=found.version, countries=[entry for _, entry in sorted(found.countries.items())])


@router.get("/{country}", response_model=HeritageCountry, responses={304: {"description": "Not modified"}})
def one_country(country: str, user: CurrentUser, request: Request, response: Response):
    """One country's dresses (H2): name, origin, occasions and how it is worn, in both languages,
    with the sources each was written from. 404 for a country with no entry yet."""
    found = heritage.content()
    entry = found.countries.get(country.upper())
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no heritage entry for this country yet")
    if _fresh(request, response, found.version):
        return _not_modified(found.version)
    return entry
