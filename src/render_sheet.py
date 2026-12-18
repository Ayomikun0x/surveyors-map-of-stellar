#!/usr/bin/env python3
"""Render output/sheet.png from web/snapshot.json.

Survey discipline:
- Main sheet: parcels >= $20M at true area scale (area = claimed value),
  plus one combined "smallholdings" parcel whose area is their true sum.
- Inset register: every smaller parcel as an equal, labelled tile
  (explicitly NOT to scale) so no label is unreadable and no minimum-area
  floor silently inflates tiny parcels.
- Thin valuation (huge claimed value, near-zero volume, e.g. GOLD/SLVR):
  pale wash + clipped red hatch + dashed red boundary + volume printed on
  the parcel. Claimed ground, not settled ground.
- Unsurveyed: grey hatch, clipped to the parcel. A surveyor does not guess.
All hatching is drawn through a per-parcel mask, so it can never overflow
the parcel or the sheet.
"""
import json, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
s = json.loads((ROOT / 'web/snapshot.json').read_text())
parcels = sorted(s['parcels'], key=lambda p: -p['value_usd'])
MAIN_MIN = 20_000_000  # below this, parcels go to the labelled inset register
main = [p for p in parcels if p['value_usd'] >= MAIN_MIN and not p['unsurveyed']]
small = [p for p in parcels if p not in main]
# inset order: surveyed by value, then unsurveyed by population
small.sort(key=lambda p: (p['unsurveyed'], -p['value_usd'] if not p['unsurveyed'] else -p['trustlines']))
thin = [p for p in parcels if p['thin_valuation']]
thin_value = sum(p['value_usd'] for p in thin)
traded_value = s['total_value_usd'] - thin_value
small_value = sum(p['value_usd'] for p in small if not p['unsurveyed'])

W, H = 1600, 1340
PARCH = (244, 236, 216)
img = Image.new('RGB', (W, H), PARCH)
d = ImageDraw.Draw(img)

def font(name, size):
    try:
        return ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/{name}', size)
    except Exception:
        return ImageFont.load_default()

f_title = font('DejaVuSerif-Bold.ttf', 36)
f_sub = font('DejaVuSans.ttf', 19)
f_code = font('DejaVuSans-Bold.ttf', 17)
f_code_sm = font('DejaVuSans-Bold.ttf', 14)
f_val = font('DejaVuSans.ttf', 17)
f_small = font('DejaVuSans.ttf', 14)
f_tile = font('DejaVuSans-Bold.ttf', 15)
f_tile2 = font('DejaVuSans.ttf', 13)
f_head = font('DejaVuSerif-Bold.ttf', 22)

def money(v):
    if v >= 1e9: return f"${v/1e9:.2f}B"
    if v >= 1e6: return f"${v/1e6:.1f}M" if v < 1e8 else f"${v/1e6:.0f}M"
    if v >= 1e3: return f"${v/1e3:.0f}k"
    if 0 < v < 1: return "<$1"
    return f"${v:,.0f}"

def col(e):
    if e is None: return (212, 212, 212)
    return ((127,176,105) if e < .01 else (167,201,87) if e < .05 else
            (224,195,65) if e < .2 else (221,138,60) if e < 1 else (188,108,37))

def pale(c, k=0.68):
    return tuple(round(c[i] + (PARCH[i] - c[i]) * k) for i in range(3))

def hatch(x, y, w, h, colour, gap=9, width=1):
    """Diagonal hatch strictly clipped to the parcel rectangle."""
    w, h = int(w), int(h)
    if w <= 2 or h <= 2:
        return
    mask = Image.new('L', (w, h), 0)
    md = ImageDraw.Draw(mask)
    for i in range(-h, w, gap):
        md.line([i, h, i + h, 0], fill=255, width=width)
    img.paste(Image.new('RGB', (w, h), colour), (int(x), int(y)), mask)

def dashed_rect(x, y, w, h, colour, dash=9, width=3):
    for i in range(0, int(w), dash * 2):
        d.line([x + i, y, min(x + i + dash, x + w), y], fill=colour, width=width)
        d.line([x + i, y + h, min(x + i + dash, x + w), y + h], fill=colour, width=width)
    for i in range(0, int(h), dash * 2):
        d.line([x, y + i, x, min(y + i + dash, y + h)], fill=colour, width=width)
        d.line([x + w, y + i, x + w, min(y + i + dash, y + h)], fill=colour, width=width)

def fits(text, fnt, w):
    return d.textlength(text, font=fnt) <= w - 8

def draw_parcel(p, x, y, w, h):
    base = col(p['elevation'])
    fill = pale(base) if p['thin_valuation'] else base
    d.rectangle([x, y, x + w, y + h], fill=fill)
    if p['unsurveyed']:
        hatch(x, y, w, h, (145, 145, 145), gap=8)
    if p['thin_valuation']:
        hatch(x, y, w, h, (196, 120, 110), gap=16)   # sparse red hatch, clipped
        dashed_rect(x + 2, y + 2, w - 4, h - 4, (176, 0, 0))
    d.rectangle([x, y, x + w, y + h], outline=(40, 40, 40), width=1)
    # labels, only what honestly fits
    code = ('⚓ ' if p['anchor'] else '') + p['code']
    if h < 48 and not p['unsurveyed']:  # short parcel: code + value on one line
        for combo in (f"{code} {money(p['value_usd'])}",
                      f"{code} ${p['value_usd']/1e6:.0f}M"):
            for fnt in (f_code_sm, font('DejaVuSans-Bold.ttf', 12)):
                if fits(combo, fnt, w):
                    d.text((x + 5, y + 4), combo, fill=(20, 20, 20), font=fnt)
                    return
    fnt = f_code if fits(code, f_code, w) else f_code_sm
    if h > 20 and fits(code, fnt, w):
        d.text((x + 5, y + 4), code, fill=(20, 20, 20), font=fnt)
    lines = []
    if p['unsurveyed']:
        lines = ['unsurveyed']
    else:
        lines = [money(p['value_usd'])]
        if p['thin_valuation']:
            lines.append(f"THIN · {money(p['volume24h_usd'])} vol")
    ly = y + 26
    for ln in lines:
        lf = f_val if fits(ln, f_val, w) else f_small
        if ly + 18 <= y + h and fits(ln, lf, w):
            d.text((x + 5, ly), ln,
                   fill=(176, 0, 0) if ln.startswith('THIN') else (40, 40, 40), font=lf)
            ly += 21

# ---- header -------------------------------------------------------------
d.text((30, 18), "Surveyor's Map of Stellar", fill=(20, 20, 20), font=f_title)
d.text((30, 64),
       f"Surveyed {s['surveyed_at'][:10]} · {len(parcels)} parcels · {s['districts']} issuer districts · hash {s['hash'][:12]}",
       fill=(80, 80, 80), font=f_sub)
d.text((30, 90),
       f"{money(s['total_value_usd'])} claimed · {money(traded_value)} on traded ground · "
       f"{money(thin_value)} thin-flagged ({len(thin)} parcels, near-zero volume — claimed, not settled)",
       fill=(120, 30, 30), font=f_sub)

# ---- main sheet (true scale) -------------------------------------------
items = [{**p, 'area': p['value_usd']} for p in main]
items.append({'code': f"{len(small)} smallholdings", 'value_usd': small_value,
              'volume24h_usd': 0, 'elevation': None, 'anchor': False,
              'thin_valuation': False, 'unsurveyed': False,
              'area': small_value, 'combined': True})

def worst(areas, side):
    t = sum(areas)
    return max(max(side * side * a / (t * t), t * t / (side * side * a)) for a in areas)

def place(p, x, y, w, h):
    if p.get('combined'):
        d.rectangle([x, y, x + w, y + h], fill=(232, 222, 196), outline=(40, 40, 40))
        hatch(x, y, w, h, (190, 175, 140), gap=7)
        d.rectangle([x, y, x + w, y + h], outline=(40, 40, 40))
        cand = [[f"{len(small)} small-", "holdings ↓", money(small_value)],
                [f"{len(small)} smallholdings ↓"], [f"{len(small)} ↓ inset"], [f"{len(small)}↓"]]
        lines = next((c for c in cand if all(fits(ln, f_code_sm, w) for ln in c)), cand[-1])
        for i, ln in enumerate(lines):
            if fits(ln, f_code_sm, w) and y + 4 + i * 17 + 15 <= y + h:
                d.text((x + 4, y + 4 + i * 17), ln, fill=(60, 50, 30), font=f_code_sm)
    else:
        draw_parcel(p, x, y, w, h)

def layout(items, x, y, w, h):
    """Proper squarified treemap (Bruls et al.): rows along the shortest
    side, areas normalised to the sheet, so tail parcels stay near-square
    and label-able instead of nesting as strips."""
    if not items:
        return
    scale = (w * h) / sum(p['area'] for p in items)
    items = [{**p, 'area': p['area'] * scale} for p in items]
    while items:
        side = min(w, h)
        row = [items[0]]
        for p in items[1:]:
            if worst([q['area'] for q in row], side) >= worst([q['area'] for q in row] + [p['area']], side):
                row.append(p)
            else:
                break
        ra = sum(p['area'] for p in row)
        if w >= h:  # vertical strip on the left
            rw, cy = ra / h, y
            for p in row:
                ph = p['area'] / rw
                place(p, x, cy, rw, ph); cy += ph
            x, w = x + rw, w - rw
        else:       # horizontal strip on top
            rh, cx = ra / w, x
            for p in row:
                pw = p['area'] / rh
                place(p, cx, y, pw, rh); cx += pw
            y, h = y + rh, h - rh
        items = items[len(row):]

MX, MY, MW, MH = 30, 122, W - 60, 560
layout(items, MX, MY, MW, MH)
d.rectangle([MX, MY, MX + MW, MY + MH], outline=(40, 40, 40), width=2)

# ---- inset register (equal tiles, not to scale) -------------------------
IY = MY + MH + 22
d.text((30, IY), f"Inset — {len(small)} smallholdings register (equal tiles, NOT to scale; sorted by value, unsurveyed last)",
       fill=(20, 20, 20), font=f_head)
cols = 9
rows = (len(small) + cols - 1) // cols
gx, gy, gap = 30, IY + 36, 6
tw = (W - 60 - gap * (cols - 1)) / cols
th = 62
from collections import Counter
dup = Counter(p['code'] for p in parcels)
for idx, p in enumerate(small):
    x = gx + (idx % cols) * (tw + gap)
    y = gy + (idx // cols) * (th + gap)
    base = col(p['elevation'])
    fill = pale(base) if p['thin_valuation'] else base
    d.rectangle([x, y, x + tw, y + th], fill=fill)
    if p['unsurveyed']:
        hatch(x, y, tw, th, (145, 145, 145), gap=8)
    if p['thin_valuation']:
        hatch(x, y, tw, th, (196, 120, 110), gap=14)
        dashed_rect(x + 1, y + 1, tw - 2, th - 2, (176, 0, 0), dash=7, width=2)
    d.rectangle([x, y, x + tw, y + th], outline=(40, 40, 40))
    code = ('⚓ ' if p['anchor'] else '') + p['code']
    if dup[p['code']] > 1:  # same code, different issuer district — say which
        code += f" ·{p['domain'].split('.')[0] if p['domain'] else p['issuer'][-4:]}"
    fnt = f_tile if fits(code, f_tile, tw) else f_code_sm
    d.text((x + 5, y + 4), code, fill=(20, 20, 20), font=fnt)
    if p['unsurveyed']:
        line2 = f"unsurveyed · {p['trustlines']/1000:.0f}k trustlines"
    elif p['thin_valuation']:
        line2 = f"{money(p['value_usd'])} · THIN {money(p['volume24h_usd'])} vol"
    else:
        line2 = f"{money(p['value_usd'])} · {money(p['volume24h_usd'])} vol"
    lf = f_tile2 if fits(line2, f_tile2, tw) else font('DejaVuSans.ttf', 11)
    d.text((x + 5, y + 26), line2,
           fill=(176, 0, 0) if p['thin_valuation'] else (40, 40, 40), font=lf)
    line3 = f"{p['trustlines']:,} trustlines"
    if fits(line3, f_tile2, tw):
        d.text((x + 5, y + 43), line3, fill=(70, 70, 70), font=f_tile2)

# ---- legend -------------------------------------------------------------
LY = gy + rows * (th + gap) + 14
legend = [((127,176,105), 'lowlands (quiet)'), ((224,195,65), 'hills'),
          ((188,108,37), 'peaks (restless)'), (None, 'thin valuation (claimed)'),
          ('uns', 'unsurveyed')]
lx = 30
for sw, label in legend:
    if sw == 'uns':
        d.rectangle([lx, LY, lx + 26, LY + 18], fill=(212, 212, 212))
        hatch(lx, LY, 26, 18, (145, 145, 145), gap=6)
    elif sw is None:
        d.rectangle([lx, LY, lx + 26, LY + 18], fill=pale((127,176,105)))
        hatch(lx, LY, 26, 18, (196, 120, 110), gap=8)
        dashed_rect(lx + 1, LY + 1, 24, 16, (176, 0, 0), dash=5, width=2)
    else:
        d.rectangle([lx, LY, lx + 26, LY + 18], fill=sw)
    d.rectangle([lx, LY, lx + 26, LY + 18], outline=(40, 40, 40))
    d.text((lx + 32, LY), label, fill=(50, 50, 50), font=f_small)
    lx += 38 + d.textlength(label, font=f_small) + 26
d.text((30, LY + 28),
       "Main sheet area = claimed value, true scale · colour = elevation (turnover) · ⚓ anchor harbour · Lists rank. Maps reveal.",
       fill=(60, 60, 60), font=f_sub)

out = ROOT / 'output/sheet.png'
img.save(out)
print(out, img.size, f"main={len(main)} inset={len(small)} thin={len(thin)} "
      f"claimed={money(s['total_value_usd'])} traded={money(traded_value)} thin_value={money(thin_value)}")
