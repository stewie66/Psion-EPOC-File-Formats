#!/usr/bin/env node
// Opens each Series 3 Data file (.DBF) in Data on an emulated Series 3a and saves
// screenshots: Data's Open file dialog, then Data showing the file. The file goes on a
// new SSD in slot A, which files it in \DAT\.
//
//   npm install            (once, in this folder)
//   node open-in-data3.js out-folder file.DBF [more files ...]
//
// PSION_KEYS="Down;Down" presses keys after opening (Playwright key names), with a
// screenshot after each: to move between entries, for example.
const path = require('path');
const fs = require('fs');
const os = require('os');
const emulator = require('./psion-emulator');
const s3 = require('./series3');

// A new pack in slot A holding the files, inserted into the machine.
async function insertPackWith(page, files) {
  await page.getByRole('button', { name: 'SSD Pack', exact: true }).click();
  await page.waitForTimeout(1000);
  await page.getByRole('button', { name: 'Create', exact: true }).first().click();
  await page.waitForTimeout(2000);
  const chooser = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: '+ Add files…', exact: true }).first().click();
  await (await chooser).setFiles(files);
  await page.waitForTimeout(2000);
  await page.getByRole('button', { name: 'Insert into device', exact: true }).click();
  await page.waitForTimeout(2000);
  const close = page.locator('button:has-text("Close")').last();
  const box = await close.boundingBox();
  if (box) await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await page.waitForTimeout(2000);
}

(async () => {
  const [outFolder, ...files] = process.argv.slice(2);
  if (!outFolder || files.length === 0) {
    console.error('Usage: node open-in-data3.js out-folder file.DBF [more files ...]');
    process.exit(2);
  }
  fs.mkdirSync(outFolder, { recursive: true });
  for (const file of files) {
    const staging = fs.mkdtempSync(path.join(os.tmpdir(), 'psion3-'));
    const base = path.basename(file).replace(/\.[^.]*$/, '').replace(/[^A-Za-z0-9]/g, '').slice(0, 8).toUpperCase() || 'TEST';
    const copy = path.join(staging, `${base}.DBF`);
    fs.copyFileSync(file, copy);
    const { browser, page } = await emulator.boot('Psion Series 3a', 35000);
    try {
      await insertPackWith(page, [copy]);
      // Start Data on its own file, then open ours with Psion+O: its name, then disk A.
      await page.getByRole('button', { name: 'Data', exact: true }).click();
      await page.waitForTimeout(2000);
      await s3.key(page, 'Enter');
      await page.waitForTimeout(5000);
      await s3.chord(page, ['Alt'], ['o']);
      await page.waitForTimeout(1000);
      await s3.paste(page, base);
      await s3.key(page, 'ArrowDown');
      await s3.paste(page, 'A');
      await emulator.screen(page, path.join(outFolder, `${base}-open.png`));
      await s3.key(page, 'Enter');
      await page.waitForTimeout(6000);
      await emulator.screen(page, path.join(outFolder, `${base}-data.png`));
      const keys = (process.env.PSION_KEYS || '').split(';').filter(Boolean);
      for (const [index, key] of keys.entries()) {
        await s3.key(page, key);
        await page.waitForTimeout(1200);
        await emulator.screen(page, path.join(outFolder, `${base}-key${index + 1}.png`));
      }
      console.log(`${file}: ${path.join(outFolder, `${base}-data.png`)}`);
    } finally {
      await browser.close();
    }
  }
})();
