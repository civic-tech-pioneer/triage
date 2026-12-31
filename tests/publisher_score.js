/** Score a published board on its real page; design/TECHNICAL.md section 6. */
const { chromium } = require('playwright');
const { existsSync } = require('node:fs');

const [url, board] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || (existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined),
    args: ['--no-sandbox', '--host-resolver-rules=MAP *.localhost 127.0.0.1'],
  });
  try {
    const page = await browser.newPage();
    await page.addInitScript(id => localStorage.setItem('triage-board', id), board);
    await page.goto(url);
    for (const [dimension, value] of [['importance', '8000'], ['urgency', '7000'], ['effort', '3000']]) {
      const select = page.getByLabel(`First item: ${dimension}`);
      await select.waitFor();
      await select.selectOption(value);
      await page.locator('.items article').first().getByRole('status').getByText('Counted.').waitFor();
    }
    await page.locator('.order li:not(.unplaced)').first().waitFor();
    console.log('publisher page: score counted and order changed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
