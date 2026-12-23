"""Shared bridge to the Fennec Studio 3D engine (studio3d/render.mjs, runs in a browser, free).
on(): repo variable ENGINE3D = on | half (every other video, to compare with the old look) | off, optional ENGINE3D_FROM=YYYY-MM-DD.
make(): returns the finished mp4 or None; None means the old renderer makes the video, so no slot is missed."""
import json, os, re, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def on(n=None):
    v = (os.environ.get('ENGINE3D') or 'off').strip()
    start = (os.environ.get('ENGINE3D_FROM') or '').strip()
    if start and datetime.now(timezone.utc).strftime('%Y-%m-%d') < start: return False
    if v == 'half': return (datetime.now(timezone.utc).toordinal() if n is None else n) % 2 == 0
    return v == 'on'


def clean(t):
    t = re.sub(r'[*_#"“”]|[\U0001F000-\U0001FAFF☀-➿️]', '', t).strip()
    return t if re.search(r'[.!?…]$', t) else t + '.'


class Ep:
    """One episode: say(place, speaker, listener, text, pictures=[PIL or path], group, label)"""
    def __init__(s, out, lang='en', music='neseli'):
        s.dir = Path(out); s.dir.mkdir(parents=True, exist_ok=True)
        s.d = dict(dil=lang, muzik=music, kart=[], etiket=[], resim=[], ses=[], ozel={}); s.k = 0

    def pic(s, im):
        if not isinstance(im, Image.Image): return str(im)
        f = f'p{s.k}.webp'; s.k += 1; im.save(s.dir / f, quality=88, method=4); return f

    def ball(s, key, name, im, voice, ses='M4', ring=None):
        s.d['ozel'][key] = dict(id=key, name=name, top=s.pic(im), voice=voice, ses=ses, perde=1, **({'halka': ring} if ring else {})); return key

    def say(s, place, who, other, text, pics=None, group=None, label='', voice=None):
        s.d['kart'].append([place, who, -1 if other is None else other, clean(text)]); s.d['etiket'].append(label); s.d['ses'].append(str(Path(voice).resolve()) if voice else None)
        s.d['resim'].append(dict(r=[p if isinstance(p, str) else s.pic(p) for p in pics], g=group) if pics else None)


def make(ep, mp4, limit=17400):
    try:
        mp4 = Path(mp4); mp4.parent.mkdir(parents=True, exist_ok=True); n = len(ep.d['kart'])
        if not 3 <= n <= 30: raise ValueError(f'{n} lines')
        f = ep.dir / 'episode.json'; f.write_text(json.dumps(ep.d, ensure_ascii=False, indent=1), encoding='utf-8'); t0 = time.time()
        subprocess.run(['node', str(HERE / 'render.mjs'), str(f), str(mp4)], check=True, timeout=limit)
        o = subprocess.run(['ffmpeg', '-i', str(mp4)], capture_output=True, text=True).stderr
        h, m, sec = re.search(r'Duration: (\d+):(\d+):([\d.]+)', o).groups(); dur = int(h) * 3600 + int(m) * 60 + float(sec)
        if dur < 8 or mp4.stat().st_size < 500_000: raise ValueError(f'video too small ({dur}s)')
        print(f'[3d] {mp4.name} {dur:.1f}s in {time.time() - t0:.0f}s', flush=True); return mp4
    except Exception as e:
        print(f'::warning::3D render failed, using the old look: {type(e).__name__} {str(e)[:200]}', flush=True); return None


def font(sz): return ImageFont.truetype(str(HERE / 'font.ttf'), sz)


def banner(text, bg='#17102e', ink='#ffffff', w=980, sz=62):
    """Slim title strip for the top of the screen"""
    S = 2; d = ImageDraw.Draw(Image.new('RGBA', (8, 8))); L = [text]; f = font(sz * S)
    if d.textlength(text, font=f) > (w - 70) * S:
        q = text.split(); k = min(range(1, len(q)), key=lambda i: abs(len(' '.join(q[:i])) - len(' '.join(q[i:])))) if len(q) > 1 else 0; L = [' '.join(q[:k]), ' '.join(q[k:])] if k else [text]
    f = min((fit(d, l, sz * S, (w - 70) * S) for l in L), key=lambda x: x.size); lh = int(f.size * 1.2); h = lh * len(L) + 44 * S
    c = Image.new('RGBA', (w * S, h)); d = ImageDraw.Draw(c); d.rounded_rectangle((0, 0, w * S, h), 34 * S, fill=bg)
    for i, l in enumerate(L): d.text((w * S / 2, 22 * S + lh * (i + .5)), l, font=f, fill=ink, anchor='mm')
    return c.resize((w, h // S), Image.LANCZOS)


def fit(d, s, sz, w):
    while sz > 26 and d.textlength(s, font=font(sz)) > w: sz -= 2
    return font(sz)


def contain(im, w, h):
    k = min(w / im.width, h / im.height); return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)


def card(head, im, options=(), correct=None, state=None, th=None, h=780):
    """Question card. state: None question, 3/2/1 countdown, 'ok' answer. th: dict(bg, ink, bar, ok)"""
    th = {**dict(bg='#ffffff', ink='#1b1436', bar='#ffd23d', ok='#1fa65a', dim='#d9d6e6'), **(th or {})}; W, S = 980, 2
    c = Image.new('RGBA', (W * S, h * S)); d = ImageDraw.Draw(c); R = lambda a, r, **k: d.rounded_rectangle([v * S for v in a], r * S, **k)
    R((0, 0, W, h), 44, fill=th['bg']); R((0, 0, W, 92), 44, fill=th['bar']); d.rectangle([0, 50 * S, W * S, 92 * S], fill=th['bar'])
    d.text((36 * S, 47 * S), head, font=fit(d, head, 52 * S, 760 * S), fill=th.get('hink', th['ink']), anchor='lm')
    two = len(options) == 4; bot = h - 24 - 92 * (2 if two else len(options)); box = (24, 108, W - 24, bot - 10); p = contain(im.convert('RGBA'), (box[2] - box[0]) * S, (box[3] - box[1]) * S)
    c.alpha_composite(p, (int((box[0] + box[2]) / 2 * S - p.width / 2), int((box[1] + box[3]) / 2 * S - p.height / 2)))
    for i, o in enumerate(options):
        x0, x1 = ((24, 482) if i % 2 == 0 else (498, W - 24)) if two else (24, W - 24)
        y = bot + (i // 2 if two else i) * 92; good = state == 'ok' and o == correct; R((x0, y, x1, y + 82), 24, fill=th['ok'] if good else th['dim'])
        t = f"{'ABCD'[i]}   {o}" if len(options) > 1 else o; d.text(((x0 + 30) * S, (y + 41) * S), t, font=fit(d, t, (44 if two else 50) * S, (x1 - x0 - 56) * S), fill='#ffffff' if good else ('#8d88a3' if state == 'ok' else th['ink']), anchor='lm')
    if state in (5, 4, 3, 2, 1):
        d.ellipse([v * S for v in (W - 122, 6, W - 22, 106)], fill=th['ink']); d.text(((W - 72) * S, 56 * S), str(state), font=font(66 * S), fill='#ffffff', anchor='mm')
    return c.resize((W, h), Image.LANCZOS)
