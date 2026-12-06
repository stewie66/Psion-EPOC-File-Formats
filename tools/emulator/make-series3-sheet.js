#!/usr/bin/env node
// Types entries into Sheet on an emulated Psion Series 3a, saves the worksheet to an
// emulated Flash SSD and downloads it, to learn the Series 3 Sheet format from files whose
// contents are known.
//
//   node make-series3-sheet.js out-folder NAME "entries"
//
// entries: cells separated by "|", rows by "\n" (written as \n), each typed into the next
// cell down; "→" moves to the top of the next column. Example: "Item|tea|→Qty|125".
// A screenshot after every entry shows whether Sheet accepted it.
const fs = require('fs');
const path = require('path');
const s3 = require('./series3');
const emulator = require('./psion-emulator');

(async () => {
  const [folder, name, entries] = process.argv.slice(2);
  fs.mkdirSync(folder, { recursive: true });
  const session = await emulator.boot('Psion Series 3a', 35000);
  const page = session.page;
  try {
    await s3.insertBlankPack(page);
    await page.getByRole('button', { name: 'Sheet', exact: true }).click();
    await page.waitForTimeout(6000);
    await emulator.screen(page, path.join(folder, `${name}-0-open.png`));
    let column = 0;
    let row = 0;
    let shot = 1;
    for (const item of entries.split('|')) {
      let text = item;
      if (text.startsWith('→')) {
        text = text.slice(1);
        await s3.key(page, 'ArrowUp', row);
        await s3.key(page, 'ArrowRight');
        row = 0;
        column += 1;
      }
      if (text.length) {
        await s3.paste(page, text);
        await s3.key(page, 'Enter');
        await page.waitForTimeout(600);
        // A rejected entry stays on the input line; Esc abandons it so the next entry
        // starts clean. After an accepted entry, Esc does nothing.
        await s3.key(page, 'Escape');
      }
      await emulator.screen(page, path.join(folder, `${name}-${shot++}.png`));
      await s3.key(page, 'ArrowDown');
      row += 1;
    }
    await s3.saveToPack(page, name);
    await emulator.screen(page, path.join(folder, `${name}-saved.png`));
    console.log(name, '→', (await s3.downloadPacks(page, folder)).join(', '));
  } finally {
    await session.browser.close();
  }
})();
