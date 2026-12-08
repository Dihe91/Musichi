import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H, FPS, DUR = 1080, 1920, 30, 31.0
D = os.path.expanduser('~/pub/')
A, DL, FR = D + 'a/', D + 'dl/', D + 'fr/'
F8 = A + 'unb800.ttf'
ACC = (255, 122, 168)
random.seed(4)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------- b-roll frames ----------
def extract():
    os.makedirs(FR, exist_ok=True)
    for i in range(4):
        if os.path.exists(f'{FR}b{i}_0150.jpg'): continue
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{DL}b{i}.mp4', '-vf', 'fps=30,scale=1080:1920:flags=lanczos', '-q:v', '3', f'{FR}b{i}_%04d.jpg'], check=True)
_bc = {}
def broll(i, t, speed=1.0):
    n = len([f for f in os.listdir(FR) if f.startswith(f'b{i}_')])
    k = int(clamp(t * speed * FPS, 0, n - 1)) + 1
    key = (i, k)
    if key not in _bc:
        if len(_bc) > 40: _bc.clear()
        _bc[key] = Image.open(f'{FR}b{i}_{k:04d}.jpg').convert('RGB')
    return _bc[key]

# ---------- helpers ----------
def zoom(im, z, cx=.5, cy=.5):
    if abs(z - 1) < 1e-3: return im
    w, h = im.size; cw, ch = w / z, h / z
    x0 = clamp(cx * w - cw / 2, 0, w - cw); y0 = clamp(cy * h - ch / 2, 0, h - ch)
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.BILINEAR)
def grade(im, sat=1., bright=1., contrast=1.):
    if sat != 1: im = ImageEnhance.Color(im).enhance(sat)
    if bright != 1: im = ImageEnhance.Brightness(im).enhance(bright)
    if contrast != 1: im = ImageEnhance.Contrast(im).enhance(contrast)
    return im
def flash(im, a, col=(255, 255, 255)):
    if a <= 0: return im
    return Image.blend(im, Image.new('RGB', im.size, col), clamp(a))
def rgbsplit(im, d):
    if d < 1: return im
    r, g, b = im.split(); d = int(d)
    r = r.transform(im.size, Image.AFFINE, (1, 0, -d, 0, 1, 0)); b = b.transform(im.size, Image.AFFINE, (1, 0, d, 0, 1, 0))
    return Image.merge('RGB', (r, g, b))
def shake(im, amt, t):
    if amt < .5: return im
    dx = int(amt * math.sin(t * 91.7)); dy = int(amt * math.cos(t * 73.3))
    return zoom(im, 1 + amt / 400).transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy))
GR = [Image.effect_noise((W // 3, H // 3), 30).resize((W, H)).convert('RGB') for _ in range(4)]
VIG = Image.new('L', (W, H), 0); ImageDraw.Draw(VIG).ellipse([-W * .35, -H * .2, W * 1.35, H * 1.2], fill=255)
VIG = VIG.filter(ImageFilter.GaussianBlur(200))
BLACK = Image.new('RGB', (W, H), (0, 0, 0))
def finish(im, t, bars=0.):
    im = Image.composite(im, BLACK, VIG)
    g = GR[int(t * FPS) % 4]; im = Image.blend(im, Image.blend(im, g, .5), .07)
    if bars > 0:
        d = ImageDraw.Draw(im); bh = int(230 * bars)
        d.rectangle([0, 0, W, bh], fill=(0, 0, 0)); d.rectangle([0, H - bh, W, H], fill=(0, 0, 0))
    return im

# ---------- text ----------
_tc = {}
def txt(s, size, col=(255, 255, 255), track=0):
    key = (s, size, col, track)
    if key in _tc: return _tc[key]
    f = ImageFont.truetype(F8, size)
    widths = [f.getlength(c) + track for c in s]; tw = int(sum(widths) - track) + 40
    asc, desc = f.getmetrics(); th = asc + desc + 40
    im = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
    for c, wdt in zip(s, widths): d.text((x, 20), c, font=f, fill=col); x += wdt
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda v: int(v * .7)))
    sh = sh.filter(ImageFilter.GaussianBlur(14)); out = Image.new('RGBA', im.size); out.alpha_composite(sh, (0, 6)); out.alpha_composite(im)
    _tc[key] = out; return out
def fit(s, maxw, size, **k):
    while True:
        im = txt(s, size, **k)
        if im.width <= maxw or size < 30: return im
        size -= 4
def put(base, im, cx, cy, a=1., sc=1.):
    if a <= 0: return base
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    b = base.convert('RGBA'); b.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))); return b.convert('RGB')
def slam(base, im, cx, cy, t, t0, t1=99, big=1.6):
    p = (t - t0) / .16
    if p < 0 or t > t1: return base
    out = clamp((t1 - t) / .12)
    sc = big - (big - 1) * ease(p) + .04 * clamp((t - t0) / 2.5)
    return put(base, im, cx, cy, clamp(p * 1.5) * out, sc)
def soft(base, im, cx, cy, t, t0, t1=99):
    p = (t - t0) / .5
    if p < 0 or t > t1: return base
    return put(base, im, cx, cy + (1 - ease(p)) * 20, ease(p) * clamp((t1 - t) / .25))

# ---------- phone ----------
SW = 660; SH = int(SW * 2556 / 1179); RAD = 82; BZ = 16
def rmask(w, h, r):
    m = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
    return m.resize((w, h), Image.LANCZOS)
SMASK = rmask(SW, SH, RAD); PMASK = rmask(SW + 2 * BZ, SH + 2 * BZ, RAD + BZ)
_ph = {}
def phone(name):
    if name in _ph: return _ph[name]
    scr = Image.open(A + name + '.jpg').convert('RGB').resize((SW, SH), Image.LANCZOS)
    pw, ph = SW + 2 * BZ, SH + 2 * BZ
    out = Image.new('RGBA', (pw + 160, ph + 200), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0); ImageDraw.Draw(sh).rounded_rectangle([80, 130, 80 + pw, 130 + ph], RAD, fill=200)
    out.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(45)))
    body = Image.new('RGBA', (pw, ph), (20, 20, 24, 255)); ImageDraw.Draw(body).rounded_rectangle([0, 0, pw - 1, ph - 1], RAD + BZ, outline=(110, 110, 120, 255), width=3)
    out.paste(body, (80, 80), PMASK); out.paste(scr, (80 + BZ, 80 + BZ), SMASK)
    _ph[name] = out; return out
_aur = {}
def aura(cover):
    if cover not in _aur:
        c = Image.open(A + cover + '.jpg').convert('RGB').resize((54, 96)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
        _aur[cover] = grade(c, 1.5, .7, 1.1)
    return _aur[cover]
def phone_scene(t, t0, name, cover, rot=0., sc=1.):
    lt = t - t0
    bg = zoom(aura(cover), 1.05 + .03 * math.sin(t))
    ph = phone(name)
    s = (.82 + .18 * back(clamp(lt / .3))) * sc * (1 + .025 * lt)
    p2 = ph.resize((int(ph.width * s * .74), int(ph.height * s * .74)), Image.BICUBIC)
    if rot: p2 = p2.rotate(rot * (1 - ease(clamp(lt / .4))) + rot * .15, Image.BICUBIC, expand=True)
    b = bg.convert('RGBA'); b.alpha_composite(p2, (int(W / 2 - p2.width / 2), int(H * .615 - p2.height / 2)))
    return b.convert('RGB')

# ---------- timeline ----------
CUTS = [0, 1.8, 3.6, 5.0, 7.25, 11.0, 12.6, 14.75, 15.6, 17.4, 18.5, 19.0, 20.1, 21.56, 22.66, 23.6, 26.4]
def hit(t, at, dur=.12):
    return clamp(1 - (t - at) / dur) if 0 <= t - at < dur else 0.

def frame(t):
    bars = 1.0 if t < 14.75 else 0.
    # --- picture ---
    if t < 1.8:
        im = BLACK.copy()
    elif t < 5.0:
        lt = t - 1.8; im = grade(zoom(broll(1, lt * .6 + .5), 1.15 + .05 * lt), .25, .55, 1.2)
    elif t < 7.25:
        lt = t - 5.0; im = grade(zoom(broll(2, lt * .55), 1.1 + .04 * lt), .6, .65, 1.2)
    elif t < 11.0:
        lt = t - 7.25; im = grade(zoom(broll(2, 1.25 + lt * .6), 1.18 + .06 * lt), 1.0, .85, 1.15)
        if t > 10.2: im = rgbsplit(im, (t - 10.2) * 30 * (int(t * 15) % 2))
    elif t < 12.6:
        im = BLACK.copy()
    elif t < 14.75:
        lt = t - 12.6
        seq = ['p0', 'p1', 'p2', 'fav_on', 'lib', 'p1_swipe']; covs = ['c0', 'c1', 'c2', 'c2', 'c2', 'c1']
        rate = 2.2 + lt * 6
        k = int(lt * rate) % len(seq)
        im = phone_scene(t, 12.6 + int(lt * rate) / rate, seq[k], covs[k], sc=1 + lt * .12)
        im = grade(im, 1., .6 + lt * .2)
    elif t < 15.6:
        lt = t - 14.75; im = grade(zoom(broll(0, 1.2 + lt), 1.22 - .12 * ease(lt / .3)), 1.2, 1.05, 1.1)
    elif t < 17.4: im = phone_scene(t, 15.6, 'p0', 'c0', rot=-6)
    elif t < 18.5: im = phone_scene(t, 17.4, 'p1', 'c1', rot=6)
    elif t < 19.0:
        lt = t - 18.5; im = grade(zoom(broll(3, 1.0 + lt * 1.4), 1.3 - .25 * ease(lt / .4)), 1.3, 1.0, 1.1)
    elif t < 20.1: im = phone_scene(t, 19.0, 'p2', 'c2', rot=-5)
    elif t < 21.56: im = grade(phone_scene(t, 20.1, 'fav_on', 'c2', rot=8, sc=1.15), 1, .55)
    elif t < 22.66: im = grade(phone_scene(t, 21.56, 'lib', 'c1', rot=-8, sc=1.15), 1, .55)
    elif t < 23.6:
        lt = t - 22.66; im = grade(zoom(broll(0, 2.6 + lt), 1.2), 1.1, .55, 1.1)
    elif t < 26.4:
        lt = t - 23.6; im = grade(zoom(broll(1, 2.0 + lt * .7), 1.05 + .08 * lt, .5, .45), 1.4, .9, 1.15)
        r, g, b = im.split(); im = Image.merge('RGB', (r.point(lambda v: min(255, int(v * 1.15))), g, b.point(lambda v: min(255, int(v * 1.2)))))
    else:
        lt = t - 26.4; bg = zoom(aura('c2'), 1.1 - .04 * lt)
        im = grade(bg, 1.2, .55 * ease(lt / .4) + .15)

    # --- text ---
    if t < 5.0:
        im = soft(im, txt('DANS UN MONDE', 54, track=8), W / 2, 820, t, .35, 1.75)
        im = soft(im, txt('OÙ TA MUSIQUE DORT', 54, track=8), W / 2, 960, t, 2.0, 4.85)
        im = soft(im, txt('DANS DES LISTES', 54, track=8), W / 2, 1060, t, 3.55, 4.85)
        im = soft(im, txt('SANS ÂME.', 70, col=(255, 255, 255), track=10), W / 2, 1160, t, 3.95, 4.85)
    if 7.25 <= t < 11.0:
        im = slam(im, txt('UN LECTEUR', 104), W / 2, 860, t, 7.35, 10.9)
        im = slam(im, fit('VA TOUT CHANGER.', 980, 96, col=ACC), W / 2, 1010, t, 8.2, 10.9)
    if 11.0 <= t < 12.6:
        lt = t - 11.0
        logo = txt('MUSICHI.', 170)
        sc = 1.35 - .35 * ease(lt / .15) + .05 * lt
        im = put(im, logo, W / 2, H / 2, 1., sc)
        im = rgbsplit(im, max(0, 22 * (1 - lt / .5))); im = shake(im, 30 * max(0, 1 - lt / .6), t)
    if 14.75 <= t < 17.4:
        im = slam(im, txt('CHAQUE SON', 110), W / 2, 330, t, 15.0, 17.3)
        im = slam(im, txt('PREND VIE.', 120, col=ACC), W / 2, 470, t, 16.5, 17.3)
    if 17.4 <= t < 20.1:
        im = slam(im, fit('CHAQUE COULEUR', 1000, 104), W / 2, 330, t, 17.4, 20.0)
        im = slam(im, fit('VIBRE AVEC TOI.', 1000, 110, col=ACC), W / 2, 470, t, 18.9, 20.0)
    if 20.1 <= t < 23.6:
        for s, t0, t1 in [('SANS\nINTERNET.', 20.1, 21.5), ('SANS\nPUB.', 21.56, 22.6), ('SANS\nLIMITE.', 22.66, 23.55)]:
            a, b = s.split('\n')
            im = slam(im, fit(a, 1000, 150), W / 2, 820, t, t0, t1, big=2.0)
            im = slam(im, fit(b, 1000, 170, col=ACC), W / 2, 1010, t, t0 + .1, t1, big=2.0)
    if 23.6 <= t < 26.4:
        im = slam(im, txt('CET HIVER,', 100), W / 2, 760, t, 23.75, 26.3)
        im = slam(im, fit('REPRENDS', 1000, 150), W / 2, 920, t, 24.55, 26.3)
        im = slam(im, fit('LE POUVOIR.', 1000, 150, col=ACC), W / 2, 1080, t, 24.9, 26.3)
    if t >= 26.4:
        lt = t - 26.4
        ic = Image.open(A + 'icon.png').convert('RGBA').resize((330, 330), Image.LANCZOS); m = rmask(330, 330, 74)
        icm = Image.new('RGBA', ic.size, (0, 0, 0, 0)); icm.paste(ic, (0, 0), m)
        pi = clamp(lt / .3)
        if pi > 0: im = put(im, icm, W / 2, 700, clamp(pi * 2), back(pi))
        im = slam(im, txt('MUSICHI.', 168), W / 2, 1010, t, 26.55, 99, big=1.8)
        im = soft(im, txt('MAINTENANT SUR iPHONE', 46, col=(235, 230, 240), track=6), W / 2, 1150, t, 28.2)
        if 26.55 <= t < 27.1: im = rgbsplit(im, 18 * (1 - (t - 26.55) / .55)); im = shake(im, 22 * (1 - (t - 26.55) / .55), t)
        if t > 30.3: im = Image.blend(im, BLACK, clamp((t - 30.3) / .6))

    # --- punches, flashes, shakes on cuts and hits ---
    for c in CUTS[1:]:
        if 0 <= t - c < .2: im = zoom(im, 1 + .08 * (1 - (t - c) / .2))
    fl = max(hit(t, 3.6, .15) * .5, hit(t, 7.25, .15) * .7, hit(t, 11.0, .1), hit(t, 14.75, .18), hit(t, 18.5, .12) * .8,
             hit(t, 20.1, .1) * .6, hit(t, 21.56, .1) * .6, hit(t, 22.66, .1) * .6, hit(t, 26.4, .12) * .8)
    im = flash(im, fl)
    if 14.75 <= t < 15.3: im = shake(im, 26 * (1 - (t - 14.75) / .55), t)
    if 18.5 <= t < 18.85: im = shake(im, 18 * (1 - (t - 18.5) / .35), t)
    return finish(im, t, bars)

if __name__ == '__main__':
    extract()
    if sys.argv[1] == 'still':
        for tt in sys.argv[2:]:
            frame(float(tt)).resize((360, 640)).save(f'{D}still_{tt}.jpg', quality=80)
    else:
        a, b = float(sys.argv[2]), float(sys.argv[3]); out = sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out + '.tmp.mp4'], stdin=subprocess.PIPE)
        for i in range(int(round(a * FPS)), int(round(b * FPS))):
            p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); p.wait(); assert p.returncode == 0; os.replace(out + '.tmp.mp4', out)
        print('ok', out)
