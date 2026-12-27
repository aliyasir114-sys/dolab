"""Phase 2, W3 and W4: reading a clothing photo (docs/proposals/phase-2-smart-wardrobe.md)."""
import io

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from app import photo_analysis
from app.config import settings
from app.media import InvalidImage
from app.storage import storage

SIZE = (900, 1100)
WHITE_WALL = (240, 240, 238)


def garment(colour, background=WHITE_WALL, size=SIZE) -> Image.Image:
    """A shirt-like shape in the middle of the frame, with a little sensor noise."""
    image = Image.new("RGB", size, background)
    w, h = size
    ImageDraw.Draw(image).polygon(
        [(w * .3, h * .15), (w * .7, h * .15), (w * .9, h * .35), (w * .75, h * .42), (w * .72, h * .85),
         (w * .28, h * .85), (w * .25, h * .42), (w * .1, h * .35)], fill=colour)
    noise = Image.effect_noise(size, 6).convert("RGB")
    return ImageChops.add(image, noise, 1.0, -128)


def encode(image: Image.Image, fmt: str = "JPEG") -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, fmt, **({"quality": 88} if fmt == "JPEG" else {}))
    return buffer.getvalue()


def read(image: Image.Image, fmt: str = "JPEG") -> photo_analysis.Analysis:
    return photo_analysis.analyze(encode(image, fmt))


def test_lab_conversion_matches_reference_values():
    assert photo_analysis.rgb_to_lab((255, 255, 255)) == pytest.approx((100, 0, 0), abs=0.05)
    assert photo_analysis.rgb_to_lab((0, 0, 0)) == pytest.approx((0, 0, 0), abs=0.05)
    # sRGB red, D65: L 53.24, a 80.09, b 67.20
    assert photo_analysis.rgb_to_lab((255, 0, 0)) == pytest.approx((53.24, 80.09, 67.20), abs=0.1)


@pytest.mark.parametrize(("colour", "background", "expected"), [
    ((200, 30, 35), WHITE_WALL, "red"),
    ((28, 38, 75), (215, 195, 160), "navy"),
    ((25, 25, 28), (150, 150, 150), "black"),
    ((245, 245, 243), (120, 80, 50), "white"),
    ((120, 120, 122), (245, 245, 245), "grey"),
    ((105, 105, 45), WHITE_WALL, "olive"),
    ((235, 150, 180), (245, 245, 245), "pink"),
    ((40, 90, 200), (230, 225, 215), "blue"),
])
def test_clean_photo_gives_the_item_colour_with_high_confidence(colour, background, expected):
    result = read(garment(colour, background))
    assert result.colors[0].key == expected
    assert result.colors[0].share > 0.9
    assert result.quality == []
    assert result.item_separated
    assert result.color_confidence >= 0.75


def test_names_are_given_in_both_languages():
    main = read(garment((200, 30, 35))).colors[0]
    assert (main.name_ar, main.name_en) == ("أحمر", "Red")


def test_a_faint_tint_does_not_turn_a_neutral_into_a_colour():
    # A grey shirt photographed under slightly warm light stays grey, not beige.
    assert read(garment((132, 128, 122))).colors[0].key == "grey"


def test_two_colour_item_lists_the_second_colour():
    image = garment((40, 130, 60))
    w, h = SIZE
    ImageDraw.Draw(image).rectangle([w * .3, h * .5, w * .7, h * .85], fill=(25, 35, 80))
    keys = [c.key for c in read(image).colors]
    assert keys[:2] == ["green", "navy"] or keys[:2] == ["navy", "green"]


def test_transparent_png_uses_the_outline():
    image = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse([100, 100, 500, 500], fill=(240, 130, 30, 255))
    result = read(image, "PNG")
    assert result.item_separated
    assert [c.key for c in result.colors] == ["orange"]


def test_close_up_reads_the_whole_frame():
    noise = Image.effect_noise((700, 700), 12).convert("RGB")
    fabric = ImageChops.add(Image.new("RGB", (700, 700), (40, 90, 190)), noise, 1.0, -128)
    result = read(fabric)
    assert not result.item_separated
    assert result.colors[0].key == "blue"
    assert "item_unclear" not in result.quality


def test_blurred_photo_is_flagged():
    result = read(garment((200, 30, 35)).filter(ImageFilter.GaussianBlur(6)))
    assert "blurry" in result.quality
    assert result.colors[0].key == "red"


def test_black_and_white_photo_is_flagged_with_low_confidence():
    result = read(ImageOps.grayscale(garment((200, 30, 35))).convert("RGB"))
    assert "black_and_white" in result.quality
    assert result.color_confidence < 0.5


def test_tinted_filter_is_flagged():
    sepia = ImageOps.colorize(ImageOps.grayscale(garment((28, 38, 75), (215, 195, 160))),
                              (40, 20, 0), (255, 230, 170))
    result = read(sepia)
    assert "color_cast" in result.quality
    assert result.color_confidence < 0.5


def test_dark_photo_is_flagged():
    result = read(garment((200, 30, 35)).point(lambda v: v // 6))
    assert "too_dark" in result.quality
    assert result.color_confidence < 0.5


def test_overexposed_photo_is_flagged():
    result = read(garment((235, 150, 180)).point(lambda v: min(255, v * 3)))
    assert "too_bright" in result.quality


def test_small_photo_is_flagged():
    result = read(garment((200, 30, 35)).resize((240, 290)))
    assert "low_resolution" in result.quality
    assert result.colors[0].key == "red"


def test_not_an_image_is_refused():
    with pytest.raises(InvalidImage):
        photo_analysis.analyze(b"not a photo at all")


# --- the endpoint -----------------------------------------------------------------------------


def post(client, headers, data, name="photo.jpg", content_type="image/jpeg"):
    return client.post("/photos/analyze", files={"file": (name, data, content_type)}, headers=headers)


def test_endpoint_answers_with_the_suggestion(client, signup):
    headers = signup()
    response = post(client, headers, encode(garment((28, 38, 75), (215, 195, 160))))
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"colors", "color_confidence", "quality", "item_separated", "type_key", "type_confidence",
                         "type_status"}
    assert body["type_status"] == "not_asked"
    assert body["colors"][0] == {"key": "navy", "name_ar": "كحلي", "name_en": "Navy",
                                 "share": body["colors"][0]["share"]}
    assert 0.75 <= body["color_confidence"] <= 1
    assert body["quality"] == []


def test_endpoint_needs_a_login(client):
    assert post(client, {}, encode(garment((200, 30, 35)))).status_code == 401


def test_endpoint_stores_nothing(client, signup):
    headers = signup()
    user_id = client.get("/me", headers=headers).json()["id"]
    assert post(client, headers, encode(garment((200, 30, 35)))).status_code == 200
    assert storage.list_keys(f"{user_id}/") == []


def test_endpoint_refuses_what_is_not_a_photo(client, signup):
    headers = signup()
    assert post(client, headers, b"%PDF-1.7 not an image", "doc.jpg").status_code == 415
    assert post(client, headers, b"").status_code == 422


def test_endpoint_refuses_a_photo_over_the_size_limit(client, signup):
    headers = signup()
    limit = settings.max_upload_bytes
    object.__setattr__(settings, "max_upload_bytes", 1000)  # settings are frozen; lower the limit for this test
    try:
        assert post(client, headers, encode(garment((200, 30, 35)))).status_code == 413
    finally:
        object.__setattr__(settings, "max_upload_bytes", limit)


# --- saving the confidence with the item ------------------------------------------------------


def test_item_keeps_the_confidence_and_a_correction_clears_it(client, signup):
    headers = signup()
    created = client.post("/items", json={"name": "Navy shirt", "category": "shirt", "primary_color": "Navy",
                                          "color_confidence": 0.82, "color_confirmed": True}, headers=headers)
    assert created.status_code == 201, created.text
    item = created.json()
    assert (item["color_confidence"], item["color_confirmed"]) == (0.82, True)

    # The user changes the colour by hand: the reading's confidence no longer applies.
    patched = client.patch(f"/items/{item['id']}", json={"base_version": item["version"], "primary_color": "Black",
                                                          "color_confidence": None}, headers=headers)
    assert patched.status_code == 200, patched.text
    assert patched.json()["color_confidence"] is None
    assert patched.json()["primary_color"] == "Black"


def test_confidence_outside_zero_to_one_is_refused(client, signup):
    headers = signup()
    response = client.post("/items", json={"name": "Shirt", "category": "shirt", "color_confidence": 1.5},
                           headers=headers)
    assert response.status_code == 422
