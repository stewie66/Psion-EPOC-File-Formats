#!/usr/bin/env node
// Opens each Sheet file in Sheet on an emulated Series 5mx and saves a screenshot of what
// Sheet shows, such as the worksheet or a "Corrupt" message.
//
//   npm install            (once, in this folder)
//   node open-in-sheet.js out-folder file [more files ...]
//
// Each file gets its own fresh machine (about a minute each), so files can't affect each
// other. Adapted from open-in-word.js.
const path = require('path');
const fs = require('fs');
const os = require('os');
const emulator = require('./psion-emulator');

(async () => {
  const [outFolder, ...files] = process.argv.slice(2);
  if (!outFolder || files.length === 0) {
    console.error('Usage: node open-in-sheet.js out-folder file [more files ...]');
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
      const shot = path.join(outFolder, `${name}-sheet.png`);
      await emulator.screen(page, shot);
      console.log(`${file}: ${shot}`);
    } finally {
      await browser.close();
    }
  }
})();
