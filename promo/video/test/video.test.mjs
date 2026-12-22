import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { OUT_DIR, frameAt, greyFrame, loudness, probe, videoName } from "../scripts/lib.mjs";
import { NARRATION } from "../composition/narration.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");

for (const lang of LANGS) {
  test(`${videoName(lang)}.mp4 meets the spec`, async () => {
    const file = path.join(OUT_DIR, `${videoName(lang)}.mp4`);
    const p = await probe(file);
    assert.equal(p.width, 1080);
    assert.equal(p.height, 1920);
    assert.equal(p.r_frame_rate, "30/1");
    assert.equal(p.codec_name, "h264");
    assert.equal(p.pix_fmt, "yuv420p");
    assert.equal(p.nb_frames, 2700);
    assert.ok(Math.abs(p.duration - 90) <= 0.04, `duration ${p.duration}`);
    // Voice-over and music (spec §11): AAC 48 kHz stereo at the platforms' loudness.
    assert.equal(p.audioStream?.codec_name, "aac");
    assert.equal(Number(p.audioStream.sample_rate), 48000);
    assert.equal(p.audioStream.channels, 2);
    assert.ok(Math.abs(Number(p.audioStream.duration) - 90) <= 0.1, `audio ${p.audioStream.duration}s`);
    const all = await loudness(file);
    assert.ok(Math.abs(all.I + 14) <= 1.5, `loudness ${all.I} LUFS`);
    assert.ok(all.peak <= -0.5, `true peak ${all.peak}`);
    // The voice stands out: a spoken stretch is louder than the music alone right after it.
    const life = NARRATION[lang].find((l) => l.id === "khaled-life");
    const spoken = await loudness(file, life.at + 0.5, life.at + 7.5), musicOnly = await loudness(file, 28, 32);
    assert.ok(spoken.I - musicOnly.I >= 4, `voice ${spoken.I} vs music ${musicOnly.I}`);
    for (const t of [86.5, 89.2]) { // the end card
      const g = await greyFrame(await frameAt(file, t)); // H.264 rings a few pixels at white-on-black edges
      assert.ok(g.ok, `frame ${t}s: worst ${g.worst}, ${g.over} px past 10`);
    }
  });
}
