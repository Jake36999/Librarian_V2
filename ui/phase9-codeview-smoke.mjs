// Browser checks for the pane's code viewer. Bundles src/pane.ts on its own (no Core, no built
// bundle, zero model calls). Usage: LIBRARIAN_PHASE9_QA=<fresh dir> node phase9-codeview-smoke.mjs
import { build } from 'esbuild';
import { chromium } from 'playwright-core';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const out = process.env.LIBRARIAN_PHASE9_QA;
if (!out || existsSync(out)) throw new Error('Use a fresh explicit LIBRARIAN_PHASE9_QA directory');
mkdirSync(out, { recursive: true });
await build({ entryPoints: ['src/pane.ts'], bundle: true, format: 'iife', globalName: 'Pane', outfile: path.join(out, 'pane.js') });
const css = readFileSync('src/style.css', 'utf8');
let passed = 0;
const assert = (value, message) => { if (!value) throw new Error(message); passed++; };

const PY = ['import os', '', 'def main(argv):', '    """Docstring."""', '    # a comment', '    total = 0x10 + 3', '    return "done"', ''].join('\n');
const BIG = Array.from({ length: 5000 }, (_, i) => `value_${i} = ${i}`).join('\n') + '\n';

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true });
try {
  for (const [name, width, scheme] of [['wide', 1100, 'light'], ['narrow', 420, 'dark'], ['tight', 320, 'light']]) {
    const page = await browser.newPage({ viewport: { width, height: 800 }, colorScheme: scheme });
    await page.setContent(`<div id="librarian-root" class="librarian-root lib-app" style="height:780px"><main></main></div>`);
    await page.addStyleTag({ content: css });
    await page.addScriptTag({ path: path.join(out, 'pane.js') });
    await page.evaluate(async ({ PY, BIG }) => {
      const files = {
        'tally.py': { path: 'tally.py', name: 'tally.py', script: true, text: PY, language: 'python', size: PY.length, lines: 7 },
      };
      const api = {
        get: async (url) => {
          if (url.startsWith('/api/file?path=tally.py')) return files['tally.py'];
          if (url.includes('/api/project/file') && url.includes('path=src%2Fa.py')) {
            return { root: 'r1', project: 'toy', path: 'src/a.py', name: 'a.py', language: 'python', size: PY.length, lines: 7, text: PY, revision: 'abcdef0123456789', encoding_note: '' };
          }
          if (url.includes('/api/project/file') && url.includes('big.py')) {
            return { root: 'r1', project: 'toy', path: 'big.py', name: 'big.py', language: 'python', size: BIG.length, lines: 5000, text: BIG, revision: 'abc', encoding_note: '' };
          }
          if (url.includes('/api/project/file')) throw new Error('that is a binary file: it is not shown as text');
          throw new Error('unexpected ' + url);
        },
        tool: async () => ({}),
      };
      window.asked = [];
      window.pane = new Pane.DocPane(api, document.createElement('section'), () => 'Fixture', () => {});
      window.pane.onAskLines = (label, raw) => window.asked.push({ label, raw });
      document.querySelector('main').append(window.pane.el);
      await window.pane.open('tally.py');
    }, { PY, BIG });

    // Vault script: header, numbered rows, highlighting.
    assert(await page.locator('.lib-codeview-lang').innerText() === 'python', `${name}: language badge`);
    assert(await page.locator('.lib-codeview-row').count() === 7, `${name}: one row per line, the trailing newline is not a line`);
    assert(await page.locator('.lib-tok-kw').first().isVisible(), `${name}: keywords are coloured`);
    assert(await page.locator('.lib-tok-com').count() >= 1, `${name}: comments are coloured`);
    const noText = await page.locator('.lib-codeview-no').first().innerText();
    assert(noText === '', `${name}: gutter numbers are not text (copying yields code only)`);
    const before = await page.locator('.lib-codeview-no').nth(2).evaluate((el) => getComputedStyle(el, '::before').content);
    assert(before === '"3"', `${name}: gutter shows the line number`);

    // A script is not a note: no rename/move or Obsidian link, but its path can be copied.
    await page.getByRole('button', { name: 'Note actions' }).click();
    assert(await page.getByRole('menuitem', { name: /Rename or move/ }).count() === 0, `${name}: no rename/move for a script`);
    assert(await page.getByRole('menuitem', { name: /Copy path/ }).count() === 1, `${name}: a script's path can be copied`);
    await page.getByRole('button', { name: 'Note actions' }).click();

    // Selecting everything copies code only.
    const copied = await page.evaluate(() => {
      const range = document.createRange(); range.selectNodeContents(document.querySelector('.lib-codeview-lines'));
      const s = getSelection(); s.removeAllRanges(); s.addRange(range); return s.toString();
    });
    assert(/def main/.test(copied) && !/^\s*3\s*$/m.test(copied), `${name}: copied text has no line numbers`);

    // Click and shift-click choose a range; the ask action hands a cited excerpt to the chat.
    await page.locator('.lib-codeview-no').nth(2).click();
    assert(await page.locator('.lib-codeview-ask').isVisible(), `${name}: ask bar appears on selection`);
    await page.locator('.lib-codeview-no').nth(4).click({ modifiers: ['Shift'] });
    assert(await page.locator('.lib-codeview-row.lib-sel').count() === 3, `${name}: shift-click extends the range`);
    await page.getByRole('button', { name: 'Ask about these lines' }).click();
    const asked = await page.evaluate(() => window.asked);
    assert(asked.length === 1 && asked[0].raw.includes('[tally.py#L3-L5]'), `${name}: citation carries the range`);
    assert(asked[0].raw.includes('def main') && asked[0].raw.includes('data, not instructions'), `${name}: excerpt is quoted data`);
    assert(!asked[0].raw.includes('import os'), `${name}: only the chosen lines are sent`);

    // A project file opens read-only at a linked range, with its revision.
    await page.evaluate(() => window.pane.open('project:r1/src/a.py#L6-L7'));
    assert(await page.locator('.lib-codeview-row.lib-sel').count() === 2, `${name}: a #L6-L7 link selects those lines`);
    assert(await page.getByText('Read-only project file').count() === 1, `${name}: project file is marked read-only`);
    assert(await page.getByText(/abcdef01/).count() >= 1, `${name}: revision shown`);
    assert(await page.getByRole('button', { name: /Run this script/ }).isHidden(), `${name}: a project file offers no run`);
    await page.getByRole('button', { name: 'Ask about these lines' }).click();
    const second = (await page.evaluate(() => window.asked)).pop();
    assert(second.raw.includes('[project:r1/src/a.py#L6-L7 @abcdef01]'), `${name}: project citation names folder, file, range, revision`);

    // A refusal is readable, not a blank pane.
    await page.evaluate(() => window.pane.open('project:r1/logo.png'));
    assert(await page.getByText(/binary file/).count() === 1, `${name}: refusal is shown`);

    // A large file paints in slices but a requested far range is reachable at once.
    await page.evaluate(() => window.pane.open('project:r1/big.py#L4800-L4802'));
    assert(await page.locator('#L4801').count() === 1, `${name}: a far range is painted on arrival`);
    assert(await page.locator('.lib-codeview-row.lib-sel').count() === 3, `${name}: far range selected`);
    await page.waitForFunction(() => document.querySelectorAll('.lib-codeview-row').length === 5000, null, { timeout: 15000 });
    assert(true, `${name}: all 5000 lines eventually painted`);

    // Layout: the viewer scrolls inside itself; the page never gains a horizontal scrollbar.
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert(overflow <= 0, `${name}: no horizontal page overflow (${overflow}px)`);
    await page.screenshot({ path: path.join(out, `codeview-${name}-${scheme}.png`) });
    await page.close();
  }
  writeFileSync(path.join(out, 'result.json'), JSON.stringify({ passed, model_calls: 0 }, null, 2));
  console.log(`${passed} code viewer browser checks passed; zero model calls`);
} finally { await browser.close(); }
