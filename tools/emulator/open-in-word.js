#!/usr/bin/env node
// Opens each Word file in Word on an emulated Series 5mx and saves a screenshot of what
// Word shows, such as the document or a "Corrupt" message.
//
//   npm install            (once, in this folder)
//   node open-in-word.js out-folder file.wrd [more.wrd ...]
//
// Each file gets its own fresh machine (about a minute each), so files can't affect
// each other. The Series 7 emulation did not notice the card (December 2026); use the 5mx,
// which runs the same Word.
const path = require('path');
const fs = require('fs');
const os = require('os');
const emulator = require('./psion-emulator');

(async () => {
  const [outFolder, ...files] = process.argv.slice(2);
  if (!outFolder || files.length === 0) {
    console.error('Usage: node open-in-word.js out-folder file.wrd [more.wrd ...]');
    process.exit(2);
  }
  fs.mkdirSync(outFolder, { recursive: true });
  for (const file of files) {
    // The card keeps the file's name; give it a short DOS name so it lists first and alone.
    const staging = fs.mkdtempSync(path.join(os.tmpdir(), 'psion-'));
    const name = path.basename(file).replace(/[^A-Za-z0-9]/g, '').replace(/WRD$/i, '').slice(0, 8).toUpperCase() || 'TEST';
    const copy = path.join(staging, `${name}.WRD`);
    fs.copyFileSync(file, copy);
    const { browser, page } = await emulator.boot('Psion Series 5mx');
    try {
      await emulator.insertCard(page, [copy]);
      await emulator.waitForSystem5mx(page, 120000);
      await emulator.showCard5mx(page);
      await emulator.screen(page, path.join(outFolder, `${name}-card.png`));
      await emulator.openFirstFile5mx(page);
      const shot = path.join(outFolder, `${name}-word.png`);
      await emulator.screen(page, shot);
      console.log(`${file}: ${shot}`);
    } finally {
      await browser.close();
    }
  }
})();
