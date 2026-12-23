"""Which Costs More in 3D: a grandpa remembers the old prices, a bargain-hunting raccoon guesses; the receipts of the old look are the card above them."""
import random, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import core

GRANDPA, RACCOON = 10, 31
START = ['Ooh, let me guess.', 'I was not even born yet.', 'That sounds cheap. Too cheap.', 'Okay, I am ready.']
MID = ['No way. Really?', 'I need a second job.', 'My piggy bank just cried.', 'You are making that up!', 'Can we go back in time?', 'That explains my receipt.']
THINK = ['Hmm. Give me a second.', 'I will guess. Do not laugh.', 'Okay, I have my answer.']


def cut(im, base, bg, y0, y1, pad=26):
    """The old look's frame without its empty background: only the part that holds content, as a rounded card."""
    a, b = (x.convert('RGB').crop((0, y0, 1080, y1)) for x in (im, base)); m = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 14 else 0).getbbox()
    if not m: return None
    x0, x1 = max(0, min(m[0], 1080 - m[2]) - pad), 1080 - max(0, min(m[0], 1080 - m[2]) - pad); a = a.crop((x0, max(0, m[1] - pad), x1, min(a.height, m[3] + pad)))
    k = min(980 / a.width, 760 / a.height); a = a.resize((int(a.width * k), int(a.height * k)), Image.LANCZOS).convert('RGBA')
    q = Image.new('L', a.size, 0); ImageDraw.Draw(q).rounded_rectangle((0, 0, a.width - 1, a.height - 1), 42, fill=255); a.putalpha(q)
    c = Image.new('RGBA', (980, a.height)); c.alpha_composite(a, ((980 - a.width) // 2, 0)); return c      # full width: the engine scales pictures by width


def render(T, TM, v, mp4, n=0):
    if not core.on(n): return None
    try:
        more = 'scenes' in v; rnd = random.Random(v['title']); ep = core.Ep(Path(mp4).with_suffix(''), 'en', 'neseli'); base = T.background(' ')
        B = [b if more else b['say'] for b in v['beats']]; pl = rnd.choice(['dukkan', 'salon', 'meydan', 'koy']); mids = rnd.sample(MID, 2); react = {0: rnd.choice(START)}
        for j, i in enumerate(sorted({len(B) // 2, len(B) - 2})): react.setdefault(i, mids[j % 2])
        def draw(i, t):
            if not more: return cut(T.frame(base, v, min(i, 3), t, v['fmt']), base, 0, 180, 1500 if i > 2 else 1800)
            sc = v['scenes'][i]; keep = sc.get('cta'); sc['cta'] = None; items = TM.show_items
            if sc['t'] == 'multi': TM.show_items = lambda *a: None      # the small product picture would stretch the card
            try: return cut(TM.frame(base, v, i, t), base, 0, 180, 1800)
            finally: sc['cta'] = keep; TM.show_items = items
        last = None
        for i, b in enumerate(B):
            im = draw(i, 99.0); last = ep.pic(im) if im else last; pic = [last] if last else None
            if b in ('Pick one.', 'Think about it.', 'Watch the line.'): ep.say(pl, GRANDPA, RACCOON, b, pic, i); ep.say(pl, RACCOON, GRANDPA, rnd.choice(THINK), pic, i); continue
            ep.say(pl, GRANDPA, RACCOON, b, pic, i)
            if i in react and i < len(B) - 1: ep.say(pl, RACCOON, GRANDPA, react[i], pic, i)
        return core.make(ep, mp4)
    except Exception as e:
        print(f'::warning::3D episode failed, old look: {type(e).__name__} {str(e)[:200]}', flush=True); return None
