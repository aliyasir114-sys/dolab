from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy import func, select

from .. import clock, idempotency, sync
from ..config import settings
from ..deps import CurrentUser, Db
from ..media import VARIANTS, InvalidImage, process_image, signature_is_valid, signed_path
from ..models import ItemPhoto, new_id
from .. import vision
from ..photo_analysis import analyze
from ..schemas import PhotoAnalysisOut, PhotoOut, RecognitionOut, SuggestedColor
from ..deletion import delete_with_ledger
from ..services import delete_files_after_commit, delete_photo_files, delete_upload_files
from ..storage import StorageUnavailable, storage
from .items import _own_item

router = APIRouter(tags=["photos"])

MAX_PHOTOS_PER_ITEM = 6


def _out(photo: ItemPhoto) -> PhotoOut:
    return PhotoOut(
        id=photo.id,
        content_type=photo.content_type,
        width=photo.width,
        height=photo.height,
        size_bytes=photo.size_bytes,
        created_at=photo.created_at,
        url=signed_path(photo.id, "original"),
        thumb_url=signed_path(photo.id, "thumb"),
    )


def _unavailable() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "photo storage is unavailable, try again shortly",
                         headers={"Retry-After": "30"})


@router.post("/items/{item_id}/photos", response_model=PhotoOut, status_code=status.HTTP_201_CREATED)
def upload_photo(item_id: str, file: UploadFile, request: Request, user: CurrentUser, db: Db):
    """Attach a photo to one of the user's items.

    The file is checked by its real content, re-encoded (which removes location and device
    data), and stored privately together with a thumbnail. 409 item_listed while the item has an open
    market listing: its photos are what buyers see, and a new one would not have been reviewed.
    """
    # Lock the item so two uploads at once cannot both pass the per-item photo limit.
    key = idempotency.key_from(request)
    item = _own_item(db, user.id, item_id, lock=True)
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "photo is too large")
    if not data:
        raise HTTPException(422, "empty file")
    # The same file sent again with the same key after a lost answer is stored once (step D3).
    request_hash = idempotency.digest(request, data)
    if (saved := idempotency.replay(db, user.id, key, request_hash)) is not None:
        return saved
    # Phase 4h: an item is for_sale exactly while its listing is open (app.market.OPEN).
    if item.status == "for_sale":
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "item_listed",
                             "message": "withdraw the item's listing before adding photos; they are reviewed with it"})
    count = db.scalar(select(func.count()).select_from(ItemPhoto).where(ItemPhoto.item_id == item.id))
    if count >= MAX_PHOTOS_PER_ITEM:
        raise HTTPException(status.HTTP_409_CONFLICT, f"an item can have at most {MAX_PHOTOS_PER_ITEM} photos")
    try:
        processed = process_image(data)
    except InvalidImage as error:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(error)) from error

    photo_id = new_id()
    original_key = f"{user.id}/{photo_id}_original.{processed.extension}"
    thumb_key = f"{user.id}/{photo_id}_thumb.jpg"
    try:
        storage.save(original_key, processed.original)
        storage.save(thumb_key, processed.thumb)
    except StorageUnavailable as error:
        # Best effort, and both files: the thumbnail may have been stored even though its save
        # reported a failure (a lost response), and the original may be there too. The cleanup
        # never raises, so this upload's own error is the one reported (review of #60, Low 5).
        delete_upload_files([original_key, thumb_key])
        raise _unavailable() from error
    photo = ItemPhoto(
        id=photo_id,
        item_id=item.id,
        user_id=user.id,
        original_key=original_key,
        thumb_key=thumb_key,
        content_type=processed.content_type,
        width=processed.width,
        height=processed.height,
        size_bytes=len(processed.original),
        seq=sync.next_seq(db, user.id),  # the user's row is locked by _own_item (app.sync)
        created_at=clock.now(),  # set here, for the answer saved with an Idempotency-Key (step D3)
    )
    db.add(photo)
    answer = _out(photo)
    idempotency.remember(db, user.id, key, request_hash, status.HTTP_201_CREATED, answer)
    try:
        db.commit()
    except Exception:
        # Do not leave files behind without a database record pointing at them.
        delete_photo_files([photo])
        raise
    return answer


@router.get("/photos/recognition", response_model=RecognitionOut)
def recognition(_user: CurrentUser) -> RecognitionOut:
    """Whether /photos/analyze can suggest the type (type=true): the apps offer it only then."""
    return RecognitionOut(available=vision.available())


@router.post("/photos/analyze", response_model=PhotoAnalysisOut)
def analyze_photo(file: UploadFile, _user: CurrentUser,
                  want_type: Annotated[bool, Query(alias="type")] = False) -> PhotoAnalysisOut:
    """Read a clothing photo before the item is saved (phase 2, PRD W3 and W4): warn about problems
    that make its colours unreliable, and suggest the item's colours with a confidence.

    The photo is read in memory on this server and dropped; nothing is stored. With type=true,
    which the person agreed to in the app, it is also sent once to the server's type provider to
    suggest the item's type (part 5a, app.vision); without it, it goes nowhere else. To keep the
    photo, upload it to the item afterwards as usual.
    """
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "photo is too large")
    if not data:
        raise HTTPException(422, "empty file")
    try:
        result = analyze(data)
    except InvalidImage as error:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(error)) from error
    type_status, type_guess = vision.guess(_user.id, data) if want_type else ("not_asked", None)
    return PhotoAnalysisOut(
        colors=[SuggestedColor(key=c.key, name_ar=c.name_ar, name_en=c.name_en, share=c.share) for c in result.colors],
        color_confidence=result.color_confidence,
        quality=result.quality,
        item_separated=result.item_separated,
        type_key=type_guess.type_key if type_guess else None,
        type_confidence=type_guess.confidence if type_guess else None,
        type_status=type_status,
    )


@router.get("/items/{item_id}/photos", response_model=list[PhotoOut])
def list_photos(item_id: str, user: CurrentUser, db: Db) -> list[PhotoOut]:
    item = _own_item(db, user.id, item_id)
    photos = db.scalars(
        select(ItemPhoto).where(ItemPhoto.item_id == item.id).order_by(ItemPhoto.created_at, ItemPhoto.id)
    )
    return [_out(photo) for photo in photos]


@router.delete("/items/{item_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_photo(item_id: str, photo_id: str, user: CurrentUser, db: Db) -> Response:
    item = _own_item(db, user.id, item_id)
    photo = db.get(ItemPhoto, photo_id)
    if photo is None or photo.item_id != item.id or photo.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "photo not found")
    # The ledger entry first; the deletion only once it is confirmed (plan 4.10.1).
    delete_files_after_commit(db, delete_with_ledger(db, "photo", photo.id, user.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/media/{photo_id}/{variant}")
def get_media(photo_id: str, variant: str, exp: int, sig: str, db: Db) -> Response:
    """Serve a photo file. Access is granted by a short-lived signed link, not by a login,

    so the link can be used in an image tag. Links are only handed to the photo's owner.
    """
    if variant not in VARIANTS or not signature_is_valid(photo_id, variant, exp, sig):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "link is invalid or has expired")
    photo = db.get(ItemPhoto, photo_id)
    if photo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "photo not found")
    key, media_type = (
        (photo.original_key, photo.content_type) if variant == "original" else (photo.thumb_key, "image/jpeg")
    )
    try:
        data = storage.read(key)
    except StorageUnavailable as error:
        raise _unavailable() from error
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "photo not found")
    return Response(
        content=data,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=300", "X-Content-Type-Options": "nosniff"},
    )
