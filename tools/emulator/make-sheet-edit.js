#!/usr/bin/env node
// Edits a Sheet file in Sheet on an emulated Series 5mx and downloads the file Sheet saves,
// to see how Sheet itself writes a change.
//
//   node make-sheet-edit.js out-folder file "keys"
//
// keys: arrows as ←→↑↓ and Escape as ⎋ (each one press), ⇧ before an arrow holds Shift (to select),
// {x,y} presses the screen at device pixels x, y (640 × 240) for 0.6 seconds (toolbar
// buttons ignore shorter taps), {x,y,ms} for ms, {d:x1,y1,x2,y2} drags the pen (to select
// a range: Sheet ignores the toolbar after selecting with Shift), {^q} presses Ctrl+Q ({^⇧q}
// with Shift too), {menu} the Menu key, {shot} saves a screenshot, {wait} pauses 3 seconds, and
// anything else is pasted as typed, with \n as Enter. Example: "→↓↓↓↓↓↓↓↓=1\n" goes to
// B9 and enters =1. The file is then saved (Ctrl+S), Sheet is closed (Ctrl+E) and the
// card's copy is downloaded unconverted.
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

const arrows = { '←': 'ArrowLeft', '→': 'ArrowRight', '↑': 'ArrowUp', '↓': 'ArrowDown', '⎋': 'Escape' };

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
    let shots = 0;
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
        } else if (command.startsWith('^')) {
          // {^q} presses Ctrl+Q, {^⇧q} Shift+Ctrl+Q: menu commands without the toolbar.
          const shifted = command.includes('⇧');
          await key(page, command.slice(-1), shifted ? ['Shift', 'Control'] : ['Control']);
          await page.waitForTimeout(1500);
        } else if (command === 'menu') {
          // {menu}: the Menu key, on the emulator's own keyboard.
          const b = await page.getByRole('button', { name: 'Menu key' }).first().boundingBox();
          await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
          await page.mouse.down();
          await page.waitForTimeout(300);
          await page.mouse.up();
          await page.waitForTimeout(1200);
        } else if (command === 'shot') {
          await emulator.screen(page, path.join(outFolder, `${name}-shot${shots++}.png`));
        } else if (command.startsWith('d:')) {
          // {d:x1,y1,x2,y2} drags the pen, as to select a range.
          const [x1, y1, x2, y2] = command.slice(2).split(',').map(Number);
          const canvas = page.locator('canvas').first();
          const box = await canvas.boundingBox();
          const [width, height] = await canvas.evaluate(c => [c.width, c.height]);
          const at = (x, y) => [box.x + x * box.width / width, box.y + y * box.height / height];
          await page.mouse.move(...at(x1, y1));
          await page.mouse.down();
          await page.waitForTimeout(300);
          for (let step = 1; step <= 10; step++) {
            await page.mouse.move(...at(x1 + (x2 - x1) * step / 10, y1 + (y2 - y1) * step / 10));
            await page.waitForTimeout(60);
          }
          await page.waitForTimeout(300);
          await page.mouse.up();
          await page.waitForTimeout(1500);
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
    await key(page, 's', ['Control']);
    await page.waitForTimeout(3000);
    await emulator.screen(page, path.join(outFolder, `${name}-saving.png`));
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
