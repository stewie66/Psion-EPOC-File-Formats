#!/usr/bin/env node
// Makes a Series 3a Data sample in the web emulator: a new Data file on the Flash SSD
// (A:) with three entries typed into Data's default labels, then downloads it.
//
//   node make-series3-data.js out-folder
//
// Data's entry form: Enter or Down moves to the next label, Tab saves the entry. The
// emulator's Paste can't type accented letters, so é and ë are dropped.
const path = require("path");
const s3 = require('./series3');
const emulator = require('./psion-emulator');
const out = process.argv[2];
(async () => {
  const session = await emulator.boot('Psion Series 3a', 35000);
  const page = session.page;
  try {
    await s3.insertBlankPack(page);
    await page.getByRole('button', { name: 'Data', exact: true }).click();
    await page.waitForTimeout(3000);
    await s3.chord(page, ['Alt'], ['n']);
    await s3.paste(page, 'S3DATA');
    await s3.key(page, 'ArrowDown');
    await s3.paste(page, 'A\n');
    await page.waitForTimeout(5000);
    // Name, Home, Work, Fax, Address, Notes; Enter moves on, Tab saves.
    await s3.paste(page, 'Ann Lee\n020 7946 0001\n\n\n12 High St\nFirst entry');
    await s3.key(page, 'Tab');
    await page.waitForTimeout(1500);
    await s3.paste(page, 'Bob Smith\n\n01234 567890\n\nFlat 2, Café Row');
    await s3.key(page, 'Tab');
    await page.waitForTimeout(1500);
    await s3.paste(page, 'Zoë\n\n\n555 1234');
    await s3.key(page, 'Tab');
    await page.waitForTimeout(1500);
    await s3.screen(page, `${out}/s3-entered.png`);
    await s3.chord(page, ['Alt'], ['l']);
    await page.waitForTimeout(1500);
    await s3.screen(page, `${out}/s3-labels.png`);
    await s3.key(page, 'Escape');
    await page.waitForTimeout(1500);
    await s3.chord(page, ['Alt'], ['x']);
    await page.waitForTimeout(3000);
    console.log('saved', (await s3.downloadPacks(page, out)).join(', '));
  } finally {
    await session.browser.close();
  }
})();
