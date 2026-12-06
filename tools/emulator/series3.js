// Drives Word on an emulated Psion Series 3a (https://joehaines.com/psion/) to make
// sample documents, saves them to an emulated Flash SSD (drive A:) and downloads them.
//
// Text goes in through the emulator's Paste button (typed keys drop repeated letters and
// leave Shift held). The 3a's Psion key is Alt; Ctrl with two letters applies a style or
// emphasis by its shortcode. Keyboard focus is released after every page click, or arrow
// keys move between the page's own buttons.
const fs = require('fs');
const emulator = require('./psion-emulator');

async function blur(page) {
  await page.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur());
}

// Types text, with \n as Enter.
async function paste(page, text) {
  page.once('dialog', dialog => dialog.accept(text));
  await page.getByRole('button', { name: 'Paste', exact: true }).click();
  await blur(page);
  await page.waitForTimeout(1000 + text.length * 250);  // the device types slower than it is sent
}

async function key(page, name, times = 1) {
  await blur(page);
  for (let i = 0; i < times; i++) {
    await page.keyboard.down(name);
    await page.waitForTimeout(120);
    await page.keyboard.up(name);
    await page.waitForTimeout(350);
  }
}

// Holds the modifiers while pressing each key in turn, such as Ctrl with H then A.
async function chord(page, modifiers, keys) {
  await blur(page);
  for (const m of modifiers) await page.keyboard.down(m);
  for (const k of keys) {
    await page.keyboard.down(k);
    await page.waitForTimeout(150);
    await page.keyboard.up(k);
    await page.waitForTimeout(250);
  }
  for (const m of modifiers.slice().reverse()) await page.keyboard.up(m);
  await page.waitForTimeout(800);
}

// Creates a blank 128K Flash SSD in slot A and inserts it.
async function insertBlankPack(page) {
  await page.getByRole('button', { name: 'SSD Pack', exact: true }).click();
  await page.waitForTimeout(1000);
  await page.getByRole('button', { name: 'Create', exact: true }).first().click();
  await page.waitForTimeout(2000);
  await page.getByRole('button', { name: 'Insert into device', exact: true }).click();
  await page.waitForTimeout(2000);
  const close = page.locator('button:has-text("Close")').last();
  const box = await close.boundingBox();
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await page.waitForTimeout(1500);
}

// Defines a style from the current paragraph (Styles ▸ Style housekeeping ▸ Define) with
// an outline level, and applies it. Shortcodes must be two letters.
async function defineStyle(page, name, shortcode, outlineLevel) {
  await chord(page, ['Shift', 'Alt'], ['h']);
  await paste(page, 'd');
  await key(page, 'Enter');
  await page.waitForTimeout(800);
  await key(page, 'ArrowDown', 5);  // the Outline level line
  await paste(page, String(outlineLevel));
  await paste(page, '\n');
  await page.waitForTimeout(800);
  await paste(page, name);
  await key(page, 'ArrowDown');
  await paste(page, shortcode);
  await key(page, 'Enter');
  await page.waitForTimeout(1500);
}

// File ▸ Save as, onto the SSD in slot A.
async function saveToPack(page, name) {
  await chord(page, ['Alt'], ['a']);
  await paste(page, name);
  await key(page, 'ArrowDown');
  await paste(page, 'A');
  await paste(page, '\n');
  await page.waitForTimeout(4000);
}

// Downloads every file on the packs, unconverted.
async function downloadPacks(page, folder) {
  fs.mkdirSync(folder, { recursive: true });
  await page.getByRole('button', { name: /^SSD Pack/ }).click();
  await page.waitForTimeout(2000);
  const convert = page.getByRole('checkbox').first();
  if (await convert.isChecked()) await convert.uncheck();
  const buttons = page.getByTitle('Download this file from the pack to your computer');
  const saved = [];
  for (let i = 0; i < await buttons.count(); i++) {
    const download = page.waitForEvent('download', { timeout: 120000 });
    await buttons.nth(i).click();
    const file = await download;
    const name = file.suggestedFilename().replace(/^WRD-/, '');
    await file.saveAs(`${folder}/${name}`);
    saved.push(name);
  }
  return saved;
}

// Boots a 3a with a blank SSD and opens Word.
async function openWord() {
  const session = await emulator.boot('Psion Series 3a', 35000);
  await insertBlankPack(session.page);
  await session.page.getByRole('button', { name: 'Word', exact: true }).click();
  await session.page.waitForTimeout(5000);
  return session;
}

module.exports = { paste, key, chord, defineStyle, saveToPack, downloadPacks, openWord, insertBlankPack, screen: emulator.screen };
