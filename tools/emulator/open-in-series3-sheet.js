#!/usr/bin/env node
// Opens Series 3 Sheet files in Sheet on an emulated Psion Series 3a, to check files
// written by other programs: the files go onto an emulated Flash SSD (drive A:), Sheet opens each,
// and a screenshot is saved next to it.
//
//   node open-in-series3-sheet.js folder NAME.SPR [NAME.SPR …]
//
// RETYPE=1 types 1 into the current cell afterwards so Sheet recalculates every formula
// itself (the 3a shows the results stored in the file until then). MOVES=ArrowDown,… presses
// keys and screenshots after each.
const path = require('path');
const emulator = require('./psion-emulator');
const s3 = require('./series3');
(async () => {
  const [folder, ...files] = process.argv.slice(2);
  const s = await emulator.boot('Psion Series 3a', 35000);
  const page = s.page;
  await page.getByRole('button', { name: 'SSD Pack', exact: true }).click();
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Create', exact: true }).first().click();
  await page.waitForTimeout(2000);
  const chooser = page.waitForEvent('filechooser');
  await page.getByTitle('Pick files from your computer to drop into the pack').click();
  await (await chooser).setFiles(files.map(n => path.join(folder, n)));
  await page.waitForTimeout(2500);
  await page.getByRole('button', { name: 'Insert into device', exact: true }).click();
  await page.waitForTimeout(2000);
  const close = page.locator('button:has-text("Close")').last();
  const box = await close.boundingBox();
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Sheet', exact: true }).click();
  await page.waitForTimeout(6000);
  for (const name of files) {
    const base = name.replace(/\.SPR$/, '');
    await s3.chord(page, ['Alt'], ['o']);
    await page.waitForTimeout(1000);
    await emulator.screen(page, `${folder}/${base}-dialog.png`);
    await s3.key(page, 'ArrowDown');
    await s3.paste(page, 'A');
    await s3.key(page, 'ArrowUp');
    await s3.paste(page, base[0]);
    await emulator.screen(page, `${folder}/${base}-dialog2.png`);
    await s3.paste(page, '\n');
    await page.waitForTimeout(5000);
    await emulator.screen(page, `${folder}/${base}-open.png`);
    if (process.env.RETYPE) {
      // Type a value into the current cell, so Sheet recalculates.
      await s3.paste(page, process.env.RETYPE);
      await s3.key(page, 'Enter');
      await page.waitForTimeout(2000);
      await emulator.screen(page, `${folder}/${base}-recalc.png`);
    }
    const moves = (process.env.MOVES || '').split(',').filter(Boolean);
    let i = 0;
    for (const m of moves) {
      await s3.key(page, m);
      await page.waitForTimeout(500);
      await emulator.screen(page, `${folder}/${base}-m${i++}.png`);
    }
  }
  await s.browser.close();
})();
