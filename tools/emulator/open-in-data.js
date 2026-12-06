#!/usr/bin/env node
// Opens each Data file in Data on an emulated Series 5mx and saves screenshots of what
// Data shows: the list of entries, then the first entry's card (Enter), or a message
// such as "Corrupt".
//
//   npm install            (once, in this folder)
//   node open-in-data.js out-folder file [more files ...]
//
// PSION_TAPS="x,y;x,y" taps the screen (device pixels, 640 × 240) after opening, with a
// screenshot after each tap: to select entries in the list, for example.
//
// Each file gets its own fresh machine (about a minute each), so files can't affect each
// other. Adapted from open-in-sheet.js.
const path = require('path');
const fs = require('fs');
const os = require('os');
const emulator = require('./psion-emulator');

(async () => {
  const [outFolder, ...files] = process.argv.slice(2);
  if (!outFolder || files.length === 0) {
    console.error('Usage: node open-in-data.js out-folder file [more files ...]');
    process.exit(2);
  }
  fs.mkdirSync(outFolder, { recursive: true });
  for (const file of files) {
    // The card keeps the file's name; give it a short DOS name so it lists first and alone.
    const staging = fs.mkdtempSync(path.join(os.tmpdir(), 'psion-'));
    const name = path.basename(file).replace(/[^A-Za-z0-9]/g, '').slice(0, 8).toUpperCase() || 'TEST';
    const copy = path.join(staging, name);
    fs.copyFileSync(file, copy);
    const { browser, page } = await emulator.boot('Psion Series 5mx');
    try {
      await emulator.insertCard(page, [copy]);
      await emulator.waitForSystem5mx(page, 120000);
      await emulator.showCard5mx(page);
      await emulator.screen(page, path.join(outFolder, `${name}-card.png`));
      await emulator.openFirstFile5mx(page);
      await emulator.screen(page, path.join(outFolder, `${name}-data.png`));
      const taps = (process.env.PSION_TAPS || '').split(';').filter(Boolean);
      for (const [index, point] of taps.entries()) {
        const [x, y] = point.split(',').map(Number);
        await emulator.tap(page, x, y);
        await page.waitForTimeout(1500);
        await emulator.screen(page, path.join(outFolder, `${name}-tap${index + 1}.png`));
      }
      console.log(`${file}: ${path.join(outFolder, `${name}-data.png`)}`);
    } finally {
      await browser.close();
    }
  }
})();
