# Full Crew: logo and banner

Two ways to get them:

1. **Use the ready-made files** in `branding/`. They are already the right size, the text is spelled correctly, and all the important parts sit inside the area every device shows.
2. **Generate your own with an AI image tool**, using the prompts below.

AI image tools often misspell words, so the banner prompt asks for a background with **no text**. Add the words afterwards in Canva, Photoshop or a similar editor.

## YouTube sizes

| Item | Upload size | What people see |
|---|---|---|
| Profile picture (logo) | 800 × 800 px, PNG or JPG, under 4 MB | A circle, as small as 24 px wide in comments |
| Banner | 2560 × 1440 px (16:9), under 6 MB | TV: the whole image. Desktop: a full-width strip about 423 px tall. Phone: the centre 1546 × 423 px |

**The banner rule that makes it fit every screen:** put all text and anything important inside the centre box of **1546 × 423 px**. On a 2560 × 1440 canvas that box runs from x = 507 to 2053 and from y = 509 to 932. Anything outside it is background that can be cropped away without loss. `branding/banner_safe_area_guide.jpg` shows the box.

## Logo prompt

Works in Midjourney, DALL·E, Ideogram, Leonardo, Firefly and similar tools.

> Flat vector emblem for a military history YouTube channel. A bold, heavy, stencil-style monogram "FC" in off-white (#E8E2D0), centred on a solid olive-drab circle (#4B5320). A thick off-white ring just inside the edge of the circle, a thinner ring inside it, and evenly spaced rivet dots between the two rings, like a marking painted on the steel of a 1940s vehicle. Light worn-paint texture on the letters only. Perfectly centred and symmetrical, very high contrast, readable when shown tiny. Square 1:1 image; the circle fills about 95% of the frame on a plain charcoal (#1A1B16) background.

**Negative prompt / avoid:** other text, letters other than F and C, stars, eagles, flags, wings, swords, skulls, real military insignia, unit numbers, rank badges, gradients, 3D bevel, photorealism, small details

**Midjourney settings:** add `--ar 1:1 --style raw --v 7` (use your latest version number).

**Alternative idea, a porthole:**

> Flat vector emblem: a round steel porthole or hatch seen straight on, olive drab (#4B5320) with a ring of large bolts, and the letters "FC" stencilled in off-white (#E8E2D0) across the glass. Bold, simple, centred, high contrast, readable at very small size, 1:1, plain charcoal background, no other text, no insignia.

**Checks before you use a generated logo:**

- The letters must read "FC" correctly.
- Nothing important should sit in the corners, because YouTube crops the picture to a circle.
- Shrink it to about 50 px and make sure you can still read it.

## Banner prompt (background only)

> Ultra-wide 16:9 cinematic banner background for a military history documentary channel, 2560 × 1440. Dark weathered olive-black steel armour plate filling the whole frame, divided into large riveted panels with welded seams and worn, chipped paint, like the inside wall of a 1940s tank or warship. Very faint off-white technical line drawings at low opacity, blueprint style, spread across the full width: a tank in side view, a submarine, a four-engine bomber, a small patrol boat and a missile silo cross-section, small and subtle. The central horizontal band (the middle 60% of the width and the middle 30% of the height) is darker, smooth and empty, left clear for text. Soft dark vignette at the edges. Muted, desaturated palette of olive drab, charcoal, rust and bone white. Even, low-contrast lighting.

**Negative prompt / avoid:** text, letters, numbers, words, logos, watermarks, flags, insignia, unit markings, faces, people, explosions, fire, blood, bright colours

**Midjourney settings:** add `--ar 16:9 --style raw --v 7`. If the image comes out smaller than 2560 × 1440, upscale it.

**Then add the text in your editor:**

1. Open a 2560 × 1440 canvas with the generated background.
2. Draw a guide box 1546 × 423 px in the centre, from x 507 to 2053 and y 509 to 932.
3. Inside the box add:
   - **FULL CREW**: a heavy stencil font, about 180 to 200 px high, in off-white #E8E2D0. Free stencil fonts in Canva or Google Fonts include Stardos Stencil, Allerta Stencil and Black Ops One.
   - **Life inside the machines of war**: a clean sans-serif such as Inter or Montserrat SemiBold, about 54 px, in off-white.
   - **NEW VIDEO EVERY 2 DAYS**: about 32 px, wide letter spacing, in a muted tan such as #C9A27A.
4. Optional: thin rust-coloured lines (#8A4B2A) above and below the text block.
5. Delete the guide box and export as JPG, quality around 90, so the file stays under 6 MB.

## Ready-made files

| File | Use |
|---|---|
| `branding/logo_800.png` | Profile picture, upload as it is |
| `branding/banner_2560x1440.jpg` | Banner, upload as it is |
| `branding/banner_safe_area_guide.jpg` | The same banner with the crop zones marked; for checking only, do not upload |
| `branding/preview_crops.png` | How the banner looks on desktop and phone, and the logo at 98, 48 and 24 px |
| `branding/*.svg` | Editable vector versions |

Both are built by `scripts/make_branding.js`. Change the colours or words there and run `node make_branding.js` from the `scripts` folder to rebuild them.

**Rules for both:**

- **No real insignia.** Do not use real unit insignia, service emblems or branch logos (Army, Navy, Air Force, Marines). The US services restrict their use, and the public-domain rule for government photographs does not cover them.
- **AI images are fine here.** Images made with AI tools are allowed for a logo or banner. The disclosure rule applies to realistic scenes inside videos, not to channel art.
