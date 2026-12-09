// Gate 2 (2026-12-07): a Staging card that changed status while the person was away (accepted,
// say) used to vanish from the restored selection. It is now followed to its current status.
// Run: node staging-moved-check.mjs  (bundles src/views.ts; Chrome via playwright-core)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const out = join(mkdtempSync(join(tmpdir(), "staging-moved-")), "views.js");
await build({ entryPoints: ["src/views.ts"], bundle: true, format: "iife", globalName: "Views", outfile: out });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH
  || "C:/Program Files/Google/Chrome/Application/chrome.exe" });
try {
  const page = await browser.newPage();
  await page.setContent("<main></main>");
  await page.addScriptTag({ path: out });
  const seen = await page.evaluate(async () => {
    const card = { id: "moved-1", kind: "source", name: "Moved Card", status: "accepted", source_kind: "document" };
    const calls = [];
    const api = {
      get: async () => ({ offerings: [] }),
      post: async () => ({}),
      tool: async (name, args) => {
        calls.push([name, args]);
        if (name === "staging_show") return card;
        if (name === "staging_list") {
          const here = (args?.status ?? "") === "accepted";
          return { items: here ? [card] : [], counts: { source: { accepted: 1, staged: 0 } }, total: here ? 1 : 0 };
        }
        return {};
      },
    };
    const s = new Views.Staging(api, () => {});
    document.querySelector("main").append(s.el);
    s.kind = "source"; s.selected = "moved-1"; s.resumeScroll = 0;
    await s.finishRestore([]);                      // the card is not in the restored list
    return { selected: s.selected, status: s.status, text: s.el.innerText,
             showed: calls.some(([n, a]) => n === "staging_show" && a?.item_id === "moved-1") };
  });
  assert.equal(seen.selected, "moved-1", "the selection is kept");
  assert.equal(seen.status, "accepted", "the list follows the card to its current status");
  assert.ok(seen.showed, "the card is read again by id");
  assert.match(seen.text, /moved to "accepted"/, "the person is told the card moved");
  console.log("PASS a restored Staging selection follows a card that changed status");
} finally {
  await browser.close();
}
