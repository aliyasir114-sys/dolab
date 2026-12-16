import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { PHOTOS_DIR, readManifest } from "../scripts/lib.mjs";

test("every item photo is a 1080x1350 JPEG", async () => {
  for (const e of await readManifest()) {
    const out = execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height", "-of", "csv=p=0", path.join(PHOTOS_DIR, e.file)]).toString().trim();
    assert.equal(out, "mjpeg,1080,1350", e.file);
  }
});
