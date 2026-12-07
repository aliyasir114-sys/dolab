import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { OUT_DIR, frameAt, greyOnly, probe } from "../scripts/lib.mjs";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");

for (const lang of LANGS) {
  test(`dolab-promo-${lang}.mp4 meets the spec`, async () => {
    const file = path.join(OUT_DIR, `dolab-promo-${lang}.mp4`);
    const p = await probe(file);
    assert.equal(p.width, 1080);
    assert.equal(p.height, 1920);
    assert.equal(p.r_frame_rate, "30/1");
    assert.equal(p.codec_name, "h264");
    assert.equal(p.pix_fmt, "yuv420p");
    assert.equal(p.nb_frames, 2700);
    assert.ok(Math.abs(p.duration - 90) <= 0.04, `duration ${p.duration}`);
    assert.equal(p.audio, false);
    for (const t of [2, 15, 86]) {
      const g = await greyOnly(await frameAt(file, t), 10); // tolerance 10: chroma subsampling in yuv420p
      assert.ok(g.ok, `frame ${t}s spread ${g.worst}`);
    }
  });
}
