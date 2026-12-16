// Tests for the final review's findings (Important 1-4).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import path from "node:path";
import { ROOT, isMain } from "../scripts/lib.mjs";


test("isMain matches paths with spaces and Arabic letters", () => {
  const p = "/home/u/مشاريع/My Projects/dolab/promo/video/scripts/seed.mjs";
  assert.equal(isMain(new URL(`file://${encodeURI(p)}`).href, p), true);
  assert.equal(isMain("file:///other.mjs", p), false);
});

test("playwright comes from promo/video's own package, loaded in one place", async () => {
  const pkg = JSON.parse(await readFile(path.join(ROOT, "package.json"), "utf8"));
  assert.ok(pkg.devDependencies?.playwright, "playwright devDependency");
  for (const f of await readdir(path.join(ROOT, "scripts"))) {
    if (f === "lib.mjs") continue;
    assert.doesNotMatch(await readFile(path.join(ROOT, "scripts", f), "utf8"), /require\(\s*\)?\s*\(?"playwright"/, f);
  }
});
