import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { greyFrame } from "../scripts/lib.mjs";

// A 100x100 grey PNG with one filled box.
const png = (box) => execFileSync("ffmpeg", ["-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x808080:s=100x100",
  "-vf", `drawbox=${box}:t=fill`, "-frames:v", "1", "-f", "image2", "-c:v", "png", "pipe:1"]);

test("greyFrame tolerates H.264 ringing: a few pixels a few levels off grey", async () => {
  const g = await greyFrame(png("x=10:y=10:w=2:h=2:color=0x8A8090"));
  assert.ok(g.worst > 10 && g.worst <= 24, `worst ${g.worst}`); // about 16 (drawbox goes through YUV)
  assert.ok(g.ok, JSON.stringify(g));
});

test("greyFrame catches real colour: a coloured area, however small its tint", async () => {
  const g = await greyFrame(png("x=10:y=10:w=40:h=40:color=0x8A8090"));
  assert.equal(g.ok, false, JSON.stringify(g));
});

test("greyFrame catches a strong colour even on a few pixels", async () => {
  const g = await greyFrame(png("x=10:y=10:w=2:h=2:color=0xFF0000"));
  assert.equal(g.ok, false, JSON.stringify(g));
});
