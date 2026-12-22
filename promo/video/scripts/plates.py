"""Plates for the photo cut, from Gemini's proposal video (supplied by Ali, kept out of git).

Gemini burned its captions and labels into the frames. Inpainting them leaves smears on a busy photo, so each
plate keeps the photo sharp where there was no text and shows a heavily blurred, inpainted copy in the caption
bands, feathered into each other. Our own subtitles and cards then sit over those bands.

In:  assets/supplied/gemini/source.mp4
Out: assets/supplied/gemini/<name>.jpg
Run: python3 -I scripts/plates.py   (needs numpy and opencv-python-headless)
"""
import os, subprocess, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "..", "assets", "supplied", "gemini")
SRC = os.path.join(DIR, "source.mp4")

TOP, BOTTOM = (0, 105, 1080, 228), (0, 1578, 1080, 1735)  # Gemini's label and subtitle, every shot
# name: (time in the source, crop (x0, y0, x1, y1), caption rects in source pixels)
PLATES = {
    "rana-room": (0.4, (0, 0, 1080, 990), [TOP]),
    "khaled-room": (0.4, (0, 995, 1080, 1920), [BOTTOM]),
    "rana-think": (8.4, (0, 0, 1080, 1920), [(110, 210, 970, 460), (0, 1500, 1080, 1705)]),  # Lamees's call card
    "cafe": (35.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
    "khaled-formal": (49.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
    "khaled-traditional": (54.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
    "khaled-festive": (59.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
    "rana-traditional": (64.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
    "delivery": (75.4, (0, 0, 1080, 1920), [TOP, BOTTOM]),
}
# Two of the photos on Gemini's "coming soon" collage, cut out of their polaroid frames.
POLAROIDS = {"polaroid-tryon": (74.6, (96, 600, 500, 960)), "polaroid-stylist": (74.6, (584, 612, 990, 978))}


def frame(t):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", SRC, "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], check=True, capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)


def plate(img, rects):
    mask = np.zeros(img.shape[:2], np.uint8)
    for x0, y0, x1, y1 in rects:
        cv2.rectangle(mask, (x0, y0), (x1, y1), 255, -1)
    q = 4  # inpaint a quarter-size copy: a smooth fill, and quick
    small = cv2.resize(img, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA)
    msmall = cv2.dilate(cv2.resize(mask, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
    fill = cv2.inpaint(small, msmall, 6, cv2.INPAINT_TELEA)
    fill = cv2.GaussianBlur(cv2.resize(fill, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 28)
    soft = cv2.GaussianBlur(cv2.dilate(mask, np.ones((25, 25), np.uint8)), (0, 0), 16).astype(np.float32)[..., None] / 255
    return (img * (1 - soft) + fill * soft).astype(np.uint8)


def main():
    if not os.path.exists(SRC):
        sys.exit(f"missing {SRC}: copy Gemini's proposal video there")
    for name, (t, (x0, y0, x1, y1), rects) in PLATES.items():
        img = plate(frame(t), rects)[y0:y1, x0:x1]
        cv2.imwrite(os.path.join(DIR, f"{name}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(name, img.shape[1], "x", img.shape[0])
    for name, (t, (x0, y0, x1, y1)) in POLAROIDS.items():
        cv2.imwrite(os.path.join(DIR, f"{name}.jpg"), frame(t)[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(name)


if __name__ == "__main__":
    main()
