// Puts the Full Crew text on an AI-generated banner background and exports a 2560x1440 JPEG.
// usage: node make_banner_from_bg.js <background image> <output name>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, '..', 'branding');
const bg = process.argv[2] || path.join(OUT, 'banner_background_ai.webp');
const outName = process.argv[3] || 'banner_final_2560x1440.jpg';
const ext = path.extname(bg).slice(1).replace('jpg', 'jpeg');
const B64 = `data:image/${ext};base64,` + fs.readFileSync(bg).toString('base64');
const W = 2560, H = 1440, SW = 1546, SH = 423, sx = (W - SW) / 2, sy = (H - SH) / 2;
const BONE = '#E8E2D0', RUST = '#8A4B2A';
const wear = `<filter id="wear"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="4" seed="3" result="t"/>
  <feColorMatrix in="t" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -14 10.1" result="m"/>
  <feComposite in="SourceGraphic" in2="m" operator="in"/></filter>
  <filter id="shadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="#000" flood-opacity="0.75"/></filter>`;
function stencil(x, y, size, text, spacing) {
  const t = `<text x="${x}" y="${y}" text-anchor="middle" font-family="Inter Display" font-weight="900" font-size="${size}" letter-spacing="${spacing}"`;
  return `<mask id="m1" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}">${t} fill="#fff">${text}</text>
      <rect x="0" y="${y - size * 0.47}" width="${W}" height="${size * 0.05}" fill="#000"/></mask>
    <g filter="url(#shadow)"><g filter="url(#wear)"><rect x="0" y="0" width="${W}" height="${H}" fill="${BONE}" mask="url(#m1)"/></g></g>`;
}
const overlay = (guide) => `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" style="position:absolute;left:0;top:0"><defs>${wear}
  <radialGradient id="dark" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#000" stop-opacity="0.35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient></defs>
  <ellipse cx="${W / 2}" cy="${H / 2}" rx="${SW * 0.62}" ry="${SH * 0.75}" fill="url(#dark)"/>
  <line x1="${sx + 130}" y1="${sy + 42}" x2="${sx + SW - 130}" y2="${sy + 42}" stroke="${RUST}" stroke-width="6"/>
  <line x1="${sx + 130}" y1="${sy + SH - 40}" x2="${sx + SW - 130}" y2="${sy + SH - 40}" stroke="${RUST}" stroke-width="6"/>
  ${stencil(W / 2, sy + 238, 196, 'FULL CREW', 26)}
  <text x="${W / 2}" y="${sy + 312}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="54" letter-spacing="3" fill="${BONE}" filter="url(#shadow)">Life inside the machines of war</text>
  <text x="${W / 2}" y="${sy + 360}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="32" letter-spacing="8" fill="#C9A27A" filter="url(#shadow)">NEW VIDEO EVERY 2 DAYS</text>
  ${guide ? `<rect x="0" y="${sy}" width="${W}" height="${SH}" fill="none" stroke="#3FA7FF" stroke-width="6" stroke-dasharray="24 12"/>
  <rect x="${sx}" y="${sy}" width="${SW}" height="${SH}" fill="none" stroke="#FF4D4D" stroke-width="8"/>
  <text x="30" y="${sy - 20}" font-family="Inter" font-size="40" fill="#3FA7FF">Desktop: full-width strip</text>
  <text x="${sx + 10}" y="${sy + SH + 52}" font-family="Inter" font-size="40" fill="#FF4D4D">Phone and safe area: 1546 x 423</text>
  <text x="30" y="70" font-family="Inter" font-size="40" fill="#FFD24D">TV: whole image</text>` : ''}
</svg>`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  for (const [name, guide] of [[outName, false], [outName.replace('.jpg', '_guide.jpg'), true]]) {
    await p.setContent(`<html><body style="margin:0;width:${W}px;height:${H}px;position:relative;overflow:hidden">
      <img src="${B64}" style="position:absolute;left:0;top:0;width:${W}px;height:${H}px;object-fit:cover;image-rendering:high-quality">${overlay(guide)}</body></html>`);
    await p.waitForTimeout(500);
    await p.screenshot({ path: path.join(OUT, name), type: 'jpeg', quality: 92 });
  }
  const F = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(OUT, outName)).toString('base64');
  await p.setViewportSize({ width: 1600, height: 1250 });
  await p.setContent(`<html><body style="margin:0;background:#fff;font-family:Inter;padding:20px">
    <div>TV (whole image, scaled)</div><img src="${F}" style="width:800px">
    <div style="margin-top:10px">Desktop crop (2560 x 423, scaled)</div><div style="width:1500px;height:248px;background:url(${F}) center/1500px auto"></div>
    <div style="margin-top:10px">Phone crop (1546 x 423, scaled)</div><div style="width:906px;height:248px;background:url(${F}) center/1500px auto"></div></body></html>`);
  await p.waitForTimeout(500);
  await p.screenshot({ path: path.join(OUT, 'preview_final_crops.png') });
  await b.close();
  console.log(fs.statSync(path.join(OUT, outName)).size, 'bytes');
})();
