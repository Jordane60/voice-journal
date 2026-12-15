// Run from the repository root with node scripts/desktop-icons.mjs.
// Rasterize our SVG at each native size. Small marks trade two bars for legibility.
import { chromium } from "playwright-core";
import { readFile, writeFile } from "node:fs/promises";

const brand = await readFile("docs/assets/voice-journal.svg", "utf8");
function smallMark(state) {
  const colors = {
    idle: ["#19392f", "#baf6dc", "#ffd691"],
    recording: ["#722c24", "#fff4eb", "#ff9177"],
    busy: ["#513b21", "#fff1cc", "#ffd888"],
    loading: ["#243749", "#c1e2f6", "#d4ebfc"],
  };
  const [background, ink, signal] = colors[state];
  const bars = {
    idle: "M4 8v1m2-3v3m2-3v4m2-4v3m2-1v1",
    recording: "M4 7v2m2-4v4m2-3v4m2-5v4m2-2v2",
    busy: "M4 7v2m4-2v2m4-2v2",
    loading: "M4 9h2m2 0h1m2 0h1",
  };
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
    <rect x=".4" y=".4" width="15.2" height="15.2" rx="4" fill="${background}" stroke="${ink}" stroke-opacity=".55" stroke-width=".8"/>
    <circle cx="8" cy="3" r="${state === "recording" ? 2 : 1.25}" fill="${signal}"/>
    <path d="${bars[state]}" stroke="${ink}" stroke-width="1.25" stroke-linecap="round"/>
    <path fill="${ink}" d="M2 10q3 0 6 1.8 3-1.8 6-1.8v1.7q-3 0-6 2-3-2-6-2Z"/>
  </svg>`;
}

// Windows ICO directory followed by independent 32-bit PNG frames.
function ico(frames) {
  const header = Buffer.alloc(6 + frames.length * 16);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(frames.length, 4);
  let offset = header.length;
  frames.forEach(({ size, png }, index) => {
    const pos = 6 + index * 16;
    header[pos] = header[pos + 1] = size === 256 ? 0 : size;
    header.writeUInt16LE(1, pos + 4);
    header.writeUInt16LE(32, pos + 6);
    header.writeUInt32LE(png.length, pos + 8);
    header.writeUInt32LE(offset, pos + 12);
    offset += png.length;
  });
  return Buffer.concat([header, ...frames.map(frame => frame.png)]);
}

const browser = await chromium.launch({ channel: process.env.VJ_BROWSER || "msedge" });
try {
  const page = await browser.newPage();
  async function raster(svg, size) {
    const png = await page.evaluate(async ({ svg, size }) => {
      const image = new Image();
      image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = size;
      canvas.getContext("2d").drawImage(image, 0, 0, size, size);
      return canvas.toDataURL().split(",")[1];
    }, { svg, size });
    return Buffer.from(png, "base64");
  }
  const frames = [];
  for (const size of [16, 20, 24, 32, 40, 48, 64, 128, 256]) {
    frames.push({ size, png: await raster(size <= 24 ? smallMark("idle") : brand, size) });
  }
  await writeFile("src-tauri/icons/icon.ico", ico(frames));
  await writeFile("src-tauri/icons/icon.png", frames.at(-1).png);
  await writeFile("ui/brand.png", frames.find(frame => frame.size === 128).png);
  for (const state of ["idle", "recording", "busy", "loading"]) {
    await writeFile("src-tauri/icons/tray-" + state + ".png", await raster(smallMark(state), 32));
  }
} finally {
  await browser.close();
}
