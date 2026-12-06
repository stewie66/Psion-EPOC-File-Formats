#!/usr/bin/env node
// Makes Series 3a Word sample documents in the web emulator and saves them to a folder.
//
//   node make-series3-samples.js out-folder
//
// S3BASIC.WRD  the built-in styles (Heading A, Heading B, Bulleted list, Body text),
//              bold and italic emphases and a tab.
// S3OUTLN.WRD  styles Level1 (LA, outline level 1) and Level2 (LB, outline level 2), laid
//              out like a travel diary: title, countries, towns, entries.
// Each takes about three minutes.
const s3 = require('./series3');

const samples = {
  async S3BASIC(page) {
    await s3.paste(page, 'Great Encounter Overland\nEngland\nLondon\nThu 8 Dec - Pre departure meeting, met the group.\nPacked: tent\nSome ');
    await s3.chord(page, ['Control'], ['b', 'b']);
    await s3.paste(page, 'bold');
    await s3.chord(page, ['Control'], ['n', 'n']);
    await s3.paste(page, ' and ');
    await s3.chord(page, ['Control'], ['i', 'i']);
    await s3.paste(page, 'italic');
    await s3.chord(page, ['Control'], ['n', 'n']);
    await s3.paste(page, ' text.\tAfter a tab.');
    await s3.key(page, 'ArrowUp', 5);
    await s3.chord(page, ['Control'], ['h', 'a']);
    await s3.key(page, 'ArrowDown');
    await s3.chord(page, ['Control'], ['h', 'b']);
    await s3.key(page, 'ArrowDown', 3);
    await s3.chord(page, ['Control'], ['b', 'l']);
  },
  async S3OUTLN(page) {
    await s3.paste(page, 'Great Encounter Overland\nMorocco\nFez\nStayed in campsite on outskirts of town.\nMarrakech\nSnake charmers in the square.\nAlgeria\nTamanrasset\nCrossed the Sahara by truck.');
    await s3.key(page, 'ArrowUp', 7);  // Morocco
    await s3.defineStyle(page, 'Level1', 'LA', 1);
    await s3.key(page, 'ArrowDown');  // Fez
    await s3.defineStyle(page, 'Level2', 'LB', 2);
    await s3.key(page, 'ArrowDown', 2);  // Marrakech
    await s3.chord(page, ['Control'], ['l', 'b']);
    await s3.key(page, 'ArrowDown', 2);  // Algeria
    await s3.chord(page, ['Control'], ['l', 'a']);
    await s3.key(page, 'ArrowDown');  // Tamanrasset
    await s3.chord(page, ['Control'], ['l', 'b']);
    await s3.key(page, 'ArrowUp', 7);  // title
    await s3.chord(page, ['Control'], ['h', 'a']);
  },
};

(async () => {
  const folder = process.argv[2];
  if (!folder) {
    console.error('Usage: node make-series3-samples.js out-folder');
    process.exit(2);
  }
  for (const [name, build] of Object.entries(samples)) {
    const { browser, page } = await s3.openWord();
    try {
      await build(page);
      await s3.screen(page, `${folder}/${name}.png`);
      await s3.saveToPack(page, name);
      console.log(name, '→', (await s3.downloadPacks(page, folder)).join(', '));
    } finally {
      await browser.close();
    }
  }
})();
