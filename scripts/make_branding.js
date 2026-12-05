// Renders the Full Crew profile picture and banner as PNG files (exact text, exact YouTube sizes).
// Banner: 2560x1440; everything important sits inside the 1546x423 centre area that every device shows.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, '..', 'branding');
const OLIVE = '#4B5320', OLIVE_D = '#2E3313', BONE = '#E8E2D0', CHAR = '#1A1B16', RUST = '#8A4B2A';

const noise = (id, op) => `<filter id="${id}" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="7" result="n"/>
  <feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="linear" slope="${op}"/></feComponentTransfer>
  <feComposite in2="SourceGraphic" operator="in"/></filter>`;
// paint wear: blotchy mask that removes bits of the letters
const wear = `<filter id="wear"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="4" seed="3" result="t"/>
  <feColorMatrix in="t" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -14 10.1" result="m"/>
  <feComposite in="SourceGraphic" in2="m" operator="in"/></filter>`;

let maskN = 0;
function stencilText(x, y, size, text, fill, bg, spacing, bars) {
  // bold letters with thin gaps cut across them, like a paint stencil (gaps only cut the letters)
  const id = 'st' + (maskN++);
  const t = `<text x="${x}" y="${y}" text-anchor="middle" font-family="Inter Display" font-weight="900" font-size="${size}" letter-spacing="${spacing}"`;
  const cuts = bars.map(f => `<rect x="-5000" y="${y - size * f}" width="12000" height="${size * 0.05}" fill="#000"/>`).join('');
  return `<mask id="${id}" maskUnits="userSpaceOnUse" x="-5000" y="-5000" width="12000" height="12000">${t} fill="#fff">${text}</text>${cuts}</mask>
    <g filter="url(#wear)"><rect x="-5000" y="-5000" width="12000" height="12000" fill="${fill}" mask="url(#${id})"/></g>`;
}

function logo() {
  const c = 400, R = 392;
  let rivets = '';
  for (let i = 0; i < 24; i++) { const a = i / 24 * 2 * Math.PI; rivets += `<circle cx="${c + 318 * Math.cos(a)}" cy="${c + 318 * Math.sin(a)}" r="7.5" fill="${BONE}" opacity="0.85"/>`; }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800"><defs>${noise('n1', 0.18)}${wear}
    <radialGradient id="g" cx="50%" cy="42%" r="60%"><stop offset="0" stop-color="#5A6328"/><stop offset="1" stop-color="${OLIVE_D}"/></radialGradient></defs>
    <rect width="800" height="800" fill="${CHAR}"/>
    <circle cx="${c}" cy="${c}" r="${R}" fill="url(#g)"/>
    <circle cx="${c}" cy="${c}" r="${R}" fill="#fff" filter="url(#n1)"/>
    <circle cx="${c}" cy="${c}" r="345" fill="none" stroke="${BONE}" stroke-width="10" opacity="0.9"/>
    <circle cx="${c}" cy="${c}" r="292" fill="none" stroke="${BONE}" stroke-width="4" opacity="0.55"/>
    ${rivets}
    ${stencilText(c, 488, 300, 'FC', BONE, '#4E5622', -6, [0.46])}
  </svg>`;
}

function banner(guide) {
  const W = 2560, H = 1440;
  let plates = '';
  for (let x = 0; x <= W; x += 320) plates += `<line x1="${x}" y1="0" x2="${x}" y2="${H}" stroke="#000" stroke-opacity="0.45" stroke-width="4"/><line x1="${x + 3}" y1="0" x2="${x + 3}" y2="${H}" stroke="#fff" stroke-opacity="0.05" stroke-width="2"/>`;
  for (let y = 0; y <= H; y += 360) plates += `<line x1="0" y1="${y}" x2="${W}" y2="${y}" stroke="#000" stroke-opacity="0.45" stroke-width="4"/><line x1="0" y1="${y + 3}" x2="${W}" y2="${y + 3}" stroke="#fff" stroke-opacity="0.05" stroke-width="2"/>`;
  let rivets = '';
  for (let x = 0; x <= W; x += 320) for (let y = 20; y < H; y += 40) rivets += `<circle cx="${x + 16}" cy="${y}" r="4.5" fill="#C9C2AE" opacity="0.13"/>`;
  for (let y = 0; y <= H; y += 360) for (let x = 40; x < W; x += 40) rivets += `<circle cx="${x}" cy="${y + 16}" r="4.5" fill="#C9C2AE" opacity="0.13"/>`;
  const sx = (W - 1546) / 2, sy = (H - 423) / 2;
  const guides = guide ? `
    <rect x="0" y="${(H - 423) / 2}" width="${W}" height="423" fill="none" stroke="#3FA7FF" stroke-width="6" stroke-dasharray="24 12"/>
    <text x="30" y="${sy - 20}" font-family="Inter" font-size="40" fill="#3FA7FF">Desktop shows about this strip (full width, 423 px tall)</text>
    <rect x="${sx}" y="${sy}" width="1546" height="423" fill="none" stroke="#FF4D4D" stroke-width="8"/>
    <text x="${sx + 10}" y="${sy + 423 + 52}" font-family="Inter" font-size="40" fill="#FF4D4D">Safe area 1546 x 423: shown on every device. Keep all text and logos inside.</text>
    <text x="30" y="70" font-family="Inter" font-size="40" fill="#FFD24D">TV shows the whole 2560 x 1440 image</text>` : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><defs>${noise('n2', 0.22)}${wear}
    <radialGradient id="v" cx="50%" cy="50%" r="75%"><stop offset="0" stop-color="#3A4019"/><stop offset="0.55" stop-color="#262A12"/><stop offset="1" stop-color="#0E0F0A"/></radialGradient>
    <linearGradient id="band" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="0.25" stop-color="#000" stop-opacity="0.35"/><stop offset="0.75" stop-color="#000" stop-opacity="0.35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient></defs>
    <rect width="${W}" height="${H}" fill="url(#v)"/>
    <rect width="${W}" height="${H}" fill="#fff" filter="url(#n2)"/>
    ${plates}${rivets}
    <rect x="0" y="${sy - 10}" width="${W}" height="443" fill="url(#band)"/>
    <line x1="${sx + 120}" y1="${sy + 40}" x2="${sx + 1546 - 120}" y2="${sy + 40}" stroke="${RUST}" stroke-width="6"/>
    <line x1="${sx + 120}" y1="${sy + 383}" x2="${sx + 1546 - 120}" y2="${sy + 383}" stroke="${RUST}" stroke-width="6"/>
    ${stencilText(W / 2, sy + 238, 196, 'FULL CREW', BONE, '#1F2210', 26, [0.47])}
    <text x="${W / 2}" y="${sy + 312}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="54" letter-spacing="3" fill="${BONE}" opacity="0.92">Life inside the machines of war</text>
    <text x="${W / 2}" y="${sy + 360}" text-anchor="middle" font-family="Inter" font-weight="500" font-size="32" letter-spacing="8" fill="#C9A27A">NEW VIDEO EVERY 2 DAYS</text>
    ${guides}
  </svg>`;
}

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ deviceScaleFactor: 1 });
  const shots = [['logo_800.png', logo(), 800, 800], ['banner_2560x1440.png', banner(false), 2560, 1440], ['banner_safe_area_guide.png', banner(true), 2560, 1440]];
  for (const [name, svg, w, h] of shots) {
    fs.writeFileSync(path.join(OUT, name.replace('.png', '.svg')), svg);
    await p.setViewportSize({ width: w, height: h });
    await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
    await p.waitForTimeout(300);
    const jpg = name.startsWith('banner');
    const file = jpg ? name.replace('.png', '.jpg') : name;
    await p.screenshot({ path: path.join(OUT, file), clip: { x: 0, y: 0, width: w, height: h }, ...(jpg ? { type: 'jpeg', quality: 92 } : {}) });
  }
  const B = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(OUT, 'banner_2560x1440.jpg')).toString('base64');
  const L = 'data:image/png;base64,' + fs.readFileSync(path.join(OUT, 'logo_800.png')).toString('base64');
  // previews of how each device crops the banner, and the logo as a small circle
  await p.setViewportSize({ width: 1600, height: 900 });
  await p.setContent(`<html><body style="margin:0;background:#fff;font-family:Inter;padding:20px">
    <div>Desktop crop (2560 x 423, scaled)</div><div style="width:1500px;height:248px;overflow:hidden;background:url(${B}) center/1500px auto"></div>
    <div style="margin-top:14px">Phone crop (1546 x 423, scaled)</div><div style="width:906px;height:248px;overflow:hidden;background:url(${B}) center/1500px auto"></div>
    <div style="margin-top:14px;display:flex;gap:30px;align-items:center">Logo at real sizes:
      <img src="${L}" style="width:98px;border-radius:50%"><img src="${L}" style="width:48px;border-radius:50%"><img src="${L}" style="width:24px;border-radius:50%"></div>
  </body></html>`);
  await p.waitForTimeout(400);
  await p.screenshot({ path: path.join(OUT, 'preview_crops.png') });
  await b.close();
})();
