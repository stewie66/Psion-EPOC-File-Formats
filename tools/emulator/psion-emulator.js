// Drives the web Psion emulator (https://joehaines.com/psion/) with Playwright.
//
// The emulator boots each machine's real ROM in WebAssembly. Files reach the machine on
// an emulated CompactFlash card (drive D:). Keys from the PC keyboard proved unreliable
// in a headless browser, so the System screen is driven by pen taps, given in the
// device's own screen pixels.
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

// Decodes an 8-bit RGB or RGBA PNG, as Playwright's screenshots are: { width, height, rgba }.
function decodePNG(buffer) {
  let offset = 8, width = 0, height = 0, channels = 4;
  const data = [];
  while (offset < buffer.length) {
    const length = buffer.readUInt32BE(offset);
    const type = buffer.toString('ascii', offset + 4, offset + 8);
    const body = buffer.subarray(offset + 8, offset + 8 + length);
    if (type === 'IHDR') {
      width = body.readUInt32BE(0);
      height = body.readUInt32BE(4);
      channels = body[9] === 6 ? 4 : 3;
    } else if (type === 'IDAT') {
      data.push(body);
    }
    offset += 12 + length;
  }
  const raw = zlib.inflateSync(Buffer.concat(data));
  const stride = width * channels;
  const pixels = Buffer.alloc(height * stride);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    for (let x = 0; x < stride; x++) {
      const value = raw[y * (stride + 1) + 1 + x];
      const a = x >= channels ? pixels[y * stride + x - channels] : 0;
      const b = y > 0 ? pixels[(y - 1) * stride + x] : 0;
      const c = x >= channels && y > 0 ? pixels[(y - 1) * stride + x - channels] : 0;
      let predicted = 0;
      if (filter === 1) predicted = a;
      else if (filter === 2) predicted = b;
      else if (filter === 3) predicted = (a + b) >> 1;
      else if (filter === 4) {
        const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
        predicted = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
      }
      pixels[y * stride + x] = (value + predicted) & 0xFF;
    }
  }
  return { width, height, channels, pixels };
}

// The share of near-black pixels in a part of the screen, given as fractions of its size.
// (The 5mx's LCD background is itself fairly dark, so only near-black counts.)
async function darkness(page, [left, top, right, bottom]) {
  const image = decodePNG(await page.locator('canvas').first().screenshot());
  let dark = 0, total = 0;
  for (let y = Math.floor(top * image.height); y < Math.floor(bottom * image.height); y++) {
    for (let x = Math.floor(left * image.width); x < Math.floor(right * image.width); x++) {
      const i = (y * image.width + x) * image.channels;
      total++;
      if (image.pixels[i] + image.pixels[i + 1] + image.pixels[i + 2] < 10) dark++;
    }
  }
  return total ? dark / total : 0;
}

// Waits until a part of the screen has dark marks on two checks in a row, so a screen
// shown briefly during startup doesn't count.
async function waitForDarkness(page, region, minimum, timeout) {
  const end = Date.now() + timeout;
  let seen = 0;
  while (Date.now() < end) {
    const dark = await page.locator('canvas').count() > 0 && await darkness(page, region) >= minimum;
    seen = dark ? seen + 1 : 0;
    if (seen >= 2) return true;
    await page.waitForTimeout(4000);
  }
  return false;
}

// Waits for the 5mx to show its System screen or a program.
async function waitForSystem5mx(page, timeout = 240000) {
  if (!await waitForDarkness(page, PROGRAM_BAR_5MX, 0.1, timeout)) throw new Error('The Series 5mx did not reach its System screen');
}

// A Chromium for Playwright: $PSION_CHROMIUM, else the newest one Playwright installed.
function chromiumPath() {
  if (process.env.PSION_CHROMIUM) return process.env.PSION_CHROMIUM;
  const cache = path.join(process.env.HOME, 'Library/Caches/ms-playwright');
  const builds = fs.existsSync(cache) ? fs.readdirSync(cache).filter(d => /^chromium-\d+$/.test(d)).sort() : [];
  for (const build of builds.reverse()) {
    const exe = path.join(cache, build, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
    if (fs.existsSync(exe)) return exe;
  }
  return undefined;  // Playwright's own default
}

// The 5mx's program bar on the right: blank on the startup screen, about 20% near-black
// once the System screen or a program shows.
const PROGRAM_BAR_5MX = [0.89, 0.1, 1.0, 0.7];

async function boot(device, bootMilliseconds = 50000) {
  const browser = await chromium.launch({ executablePath: chromiumPath(), headless: true });
  const page = await (await browser.newContext({ viewport: { width: 1400, height: 1000 } })).newPage();
  // Some loads never go network-idle; continue once the page has loaded.
  try {
    await page.goto('https://joehaines.com/psion/', { waitUntil: 'networkidle', timeout: 60000 });
  } catch {
    await page.waitForLoadState('load', { timeout: 60000 });
  }
  const row = page.getByText(device, { exact: true }).first().locator('xpath=ancestor::*[.//button[normalize-space()="Load"]][1]');
  await row.getByRole('button', { name: 'Load', exact: true }).click();
  if (device === 'Psion Series 5mx') {
    // Loading and booting take one to two minutes; wait for the System screen.
    await waitForSystem5mx(page);
    await page.waitForTimeout(3000);
  } else {
    await page.waitForTimeout(bootMilliseconds);
  }
  return { browser, page };
}

async function screen(page, file) {
  await page.locator('canvas').first().screenshot({ path: file });
}

// A pen tap at x, y in the device's screen pixels (640 × 240 on the Series 5mx).
async function tap(page, x, y) {
  const canvas = page.locator('canvas').first();
  const box = await canvas.boundingBox();
  const [width, height] = await canvas.evaluate(c => [c.width, c.height]);
  await page.mouse.move(box.x + x * box.width / width, box.y + y * box.height / height);
  await page.mouse.down();
  await page.waitForTimeout(150);
  await page.mouse.up();
  await page.waitForTimeout(1500);
}

// Makes a blank 16 MB card holding the files and inserts it.
async function insertCard(page, files) {
  await page.getByRole('button', { name: 'CF Card', exact: true }).click();
  await page.waitForTimeout(800);
  await page.getByRole('button', { name: '16 MB', exact: true }).click();
  await page.waitForTimeout(800);
  const chooser = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Add files…', exact: true }).click();
  await (await chooser).setFiles(files);
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Attach to device', exact: true }).click();
  await page.waitForTimeout(1500);
  const close = page.getByRole('button', { name: 'Close', exact: true });
  if (await close.isVisible()) await close.click();
  await page.waitForTimeout(3000);
}

// Series 5mx System screen: the drive button, then D: in its list.
async function showCard5mx(page) {
  await tap(page, 13, 225);
  await tap(page, 73, 216);
  await page.waitForTimeout(2000);
}

// Opens the first file on drive D: in its program: tap to select, tap again to open.
async function openFirstFile5mx(page, waitMilliseconds = 18000) {
  await tap(page, 120, 30);
  await tap(page, 120, 30);
  await page.waitForTimeout(waitMilliseconds);
}

module.exports = { waitForSystem5mx, boot, screen, tap, insertCard, showCard5mx, openFirstFile5mx, darkness, waitForDarkness, decodePNG };
