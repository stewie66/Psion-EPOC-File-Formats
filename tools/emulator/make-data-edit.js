#!/usr/bin/env node
// Edits a Data file in Data on an emulated Series 5mx and downloads the file Data saves,
// to check that Data can change files written by other programs, and to see how Data writes a change.
//
//   node make-data-edit.js out-folder file "keys"
//
// keys: arrows as ←→↑↓ (each one press), ⇧ before an arrow holds Shift (to select),
// {x,y} presses the screen at device pixels x, y (640 × 240) for 0.6 seconds (toolbar
// buttons ignore shorter taps), {x,y,ms} for ms, {wait} pauses 3 seconds, and
// anything else is pasted as typed, with \n as Enter. Example: "{600,117}zed\n" presses
// New entry, types zed and saves the entry. Data is then closed (Ctrl+E) and the card's
// copy is downloaded unconverted. Adapted from make-sheet-edit.js.
const path = require('path');
const fs = require('fs');
const os = require('os');
const emulator = require('./psion-emulator');

async function blur(page) {
  await page.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur());
}

async function key(page, name, modifiers = []) {
  await blur(page);
  for (const m of modifiers) {
    await page.keyboard.down(m);
    await page.waitForTimeout(250);
  }
  await page.keyboard.down(name);
  await page.waitForTimeout(120);
  await page.keyboard.up(name);
  for (const m of modifiers.slice().reverse()) await page.keyboard.up(m);
  await page.waitForTimeout(400);
}

async function paste(page, text) {
  page.once('dialog', dialog => dialog.accept(text));
  await page.getByRole('button', { name: 'Paste', exact: true }).click();
  await blur(page);
  await page.waitForTimeout(1500 + text.length * 300);
}

const arrows = { '←': 'ArrowLeft', '→': 'ArrowRight', '↑': 'ArrowUp', '↓': 'ArrowDown' };

(async () => {
  const [outFolder, file, keys] = process.argv.slice(2);
  fs.mkdirSync(outFolder, { recursive: true });
  const staging = fs.mkdtempSync(path.join(os.tmpdir(), 'psion-'));
  const name = path.basename(file).replace(/[^A-Za-z0-9]/g, '').slice(0, 8).toUpperCase();
  fs.copyFileSync(file, path.join(staging, name));
  const { browser, page } = await emulator.boot('Psion Series 5mx');
  try {
    await emulator.insertCard(page, [path.join(staging, name)]);
    await emulator.waitForSystem5mx(page, 120000);
    await emulator.showCard5mx(page);
    await emulator.openFirstFile5mx(page);
    await emulator.screen(page, path.join(outFolder, `${name}-opened.png`));
    let text = '';
    let shift = false;
    const flush = async () => { if (text) { await paste(page, text); text = ''; } };
    const input = keys.replace(/\\n/g, '\n');
    for (let i = 0; i < input.length; i++) {
      const character = input[i];
      if (character === '⇧') {
        shift = true;
      } else if (arrows[character]) {
        await flush();
        await key(page, arrows[character], shift ? ['Shift'] : []);
        shift = false;
      } else if (character === '{') {
        await flush();
        const close = input.indexOf('}', i);
        const command = input.slice(i + 1, close);
        if (command === 'wait') {
          await page.waitForTimeout(3000);
        } else {
          // {x,y} or {x,y,hold}: toolbar buttons need a press of about half a second.
          const [x, y, hold = 600] = command.split(',').map(Number);
          const canvas = page.locator('canvas').first();
          const box = await canvas.boundingBox();
          const [width, height] = await canvas.evaluate(c => [c.width, c.height]);
          await page.mouse.move(box.x + x * box.width / width, box.y + y * box.height / height);
          await page.mouse.down();
          await page.waitForTimeout(hold);
          await page.mouse.up();
          await page.waitForTimeout(1500);
        }
        i = close;
      } else {
        text += character;
      }
    }
    await flush();
    await emulator.screen(page, path.join(outFolder, `${name}-edited.png`));
    await key(page, 'e', ['Control']);
    await page.waitForTimeout(4000);
    await emulator.screen(page, path.join(outFolder, `${name}-closed.png`));

    await page.getByRole('button', { name: /CF Card/ }).first().click();
    await page.waitForTimeout(1500);
    await page.getByRole('button', { name: '↻ Refresh' }).click();
    await page.waitForTimeout(3000);
    const convert = page.getByRole('checkbox').first();
    if (await convert.isChecked()) await convert.uncheck();
    await page.getByText(name, { exact: true }).first().click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(outFolder, `${name}-card-dialog.png`) });
    const download = page.waitForEvent('download', { timeout: 120000 });
    await page.getByRole('button', { name: 'Download', exact: true }).click();
    const saved = path.join(outFolder, `${name}-saved`);
    await (await download).saveAs(saved);
    console.log(`saved ${saved}`);
  } finally {
    await browser.close();
  }
})();
