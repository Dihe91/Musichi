import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H, FPS, DUR = 1080, 1920, 30, 30.0
D = os.path.expanduser('~/pub/'); A, FR = D + 'a/', D + 'fr/'
UNB = A + 'unb800.ttf'; ISB = A + 'Inter-SemiBold.otf'; IRG = A + 'Inter-Regular.otf'
ACC = (255, 122, 168); WHITE = (255, 255, 255); GREY = (170, 168, 178)
BLACK = Image.new('RGB', (W, H), (6, 6, 8))

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def eio(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)   # smootherstep
def eout(x): x = clamp(x); return 1 - (1 - x) ** 4
def win(t, a, b, fi=.5, fo=.4): return clamp((t - a) / fi) * clamp((b - t) / fo)

_bc = {}
def broll(i, t):
    n = len([f for f in os.listdir(FR) if f.startswith(f'b{i}_')]); k = int(clamp(t * FPS, 0, n - 1)) + 1
    if (i, k) not in _bc:
        if len(_bc) > 30: _bc.clear()
        _bc[(i, k)] = Image.open(f'{FR}b{i}_{k:04d}.jpg').convert('RGB')
    return _bc[(i, k)]
def zoom(im, z):
    if abs(z - 1) < 1e-3: return im
    w, h = im.size; cw, ch = w / z, h / z
    return im.crop((int((w - cw) / 2), int((h - ch) / 2), int((w + cw) / 2), int((h + ch) / 2))).resize((w, h), Image.BILINEAR)
def grade(im, sat=1., bri=1., con=1.):
    if sat != 1: im = ImageEnhance.Color(im).enhance(sat)
    if bri != 1: im = ImageEnhance.Brightness(im).enhance(bri)
    if con != 1: im = ImageEnhance.Contrast(im).enhance(con)
    return im

# ---------- type ----------
_tc = {}
def txt(s, font, size, col=WHITE, track=0):
    k = (s, font, size, col, track)
    if k in _tc: return _tc[k]
    f = ImageFont.truetype(font, size); ws = [f.getlength(c) + track for c in s]
    tw = int(sum(ws) - track) + 20; asc, desc = f.getmetrics()
    im = Image.new('RGBA', (tw, asc + desc + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 10
    for c, w in zip(s, ws): d.text((x, 10), c, font=f, fill=col); x += w
    _tc[k] = im; return im
def put(base, im, cx, cy, a=1., sc=1.):
    if a <= .003: return base
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    b = base.convert('RGBA'); b.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))); return b.convert('RGB')
def rise(base, im, cx, cy, t, t0, t1, dy=26):
    a = win(t, t0, t1, .55, .35)
    return put(base, im, cx, cy + (1 - eout((t - t0) / .7)) * dy, a)
def headline(base, t, t0, t1, l1, l2=None, y=300):
    base = rise(base, txt(l1, ISB, 66), W / 2, y, t, t0, t1)
    if l2: base = rise(base, txt(l2, IRG, 40, GREY), W / 2, y + 78, t, t0 + .15, t1)
    return base

# ---------- phone ----------
SW = 600; SH = int(SW * 2556 / 1179); RAD = 74; BZ = 14
def rmask(w, h, r):
    m = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
    return m.resize((w, h), Image.LANCZOS)
SM = rmask(SW, SH, RAD); PM = rmask(SW + 2 * BZ, SH + 2 * BZ, RAD + BZ)
_scr = {}
def scr(name):
    if name not in _scr: _scr[name] = Image.open(A + name + '.jpg').convert('RGB').resize((SW, SH), Image.LANCZOS)
    return _scr[name]
SHADOW = None
def phone_img(screen):
    global SHADOW
    pw, ph = SW + 2 * BZ, SH + 2 * BZ
    if SHADOW is None:
        s = Image.new('L', (pw + 240, ph + 300), 0); ImageDraw.Draw(s).rounded_rectangle([120, 190, 120 + pw, 190 + ph], RAD, fill=150)
        SHADOW = s.filter(ImageFilter.GaussianBlur(60))
    out = Image.new('RGBA', (pw + 240, ph + 300), (0, 0, 0, 0)); out.paste((0, 0, 0, 255), (0, 0), SHADOW)
    body = Image.new('RGBA', (pw, ph), (24, 24, 28, 255)); ImageDraw.Draw(body).rounded_rectangle([0, 0, pw - 1, ph - 1], RAD + BZ, outline=(78, 78, 86, 255), width=2)
    out.paste(body, (120, 120), PM); out.paste(screen, (120 + BZ, 120 + BZ), SM)
    return out
def place_phone(base, screen, cy=1170, sc=1., a=1.):
    p = phone_img(screen)
    if sc != 1: p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    return put(base, p, W / 2, cy, a)
_glow = {}
def glow(cover, amt=.55):
    k = (cover, amt)
    if k not in _glow:
        c = Image.open(A + cover + '.jpg').convert('RGB').resize((30, 54)).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BICUBIC)
        c = grade(c, 1.2, 1.0)
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([-W * .2, H * .25, W * 1.2, H * 1.05], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(220)).point(lambda v: int(v * amt))
        _glow[k] = Image.composite(c, BLACK, m)
    return _glow[k]
def bg_mix(covers_alphas):
    im = BLACK
    for cov, a in covers_alphas:
        if a > 0: im = Image.blend(im, glow(cov), a) if im is not BLACK else Image.blend(BLACK, glow(cov), a)
    return im

def finger(base, x, y, a):
    if a <= 0: return base
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([x - 34, y - 34, x + 34, y + 34], fill=(255, 255, 255, int(90 * a)), outline=(255, 255, 255, int(200 * a)), width=3)
    b = base.convert('RGBA'); b.alpha_composite(lay); return b.convert('RGB')

# ---------- icons for features ----------
def icon(kind, s=84, col=WHITE):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = max(3, s // 16)
    if kind == 'offline':
        for i, r in enumerate([.42, .29, .16]):
            R = s * r; d.arc([s / 2 - R, s * .62 - R, s / 2 + R, s * .62 + R], 225, 315, fill=col, width=w)
        d.ellipse([s / 2 - w, s * .62 - w, s / 2 + w, s * .62 + w], fill=col); d.line([s * .18, s * .18, s * .82, s * .82], fill=col, width=w)
    elif kind == 'noads':
        d.ellipse([w, w, s - w, s - w], outline=col, width=w); d.line([s * .24, s * .24, s * .76, s * .76], fill=col, width=w)
    else:
        d.rounded_rectangle([s * .1, s * .26, s * .9, s * .74], s * .08, outline=col, width=w); d.line([s * .1, s * .4, s * .9, s * .4], fill=col, width=w)
        d.line([s * .14, s * .16, s * .86, s * .84], fill=col, width=w)
    return im

ICON = None
def appicon(s):
    global ICON
    if ICON is None: ICON = Image.open(A + 'icon.png').convert('RGBA')
    ic = ICON.resize((s, s), Image.LANCZOS); out = Image.new('RGBA', (s, s), (0, 0, 0, 0)); out.paste(ic, (0, 0), rmask(s, s, int(s * .225))); return out

VIG = Image.new('L', (W, H), 0); ImageDraw.Draw(VIG).ellipse([-W * .4, -H * .25, W * 1.4, H * 1.25], fill=255); VIG = VIG.filter(ImageFilter.GaussianBlur(220))
def frame(t):
    # ---------- 0 – 4.8 intro ----------
    if t < 4.8:
        im = grade(zoom(broll(0, 1.0 + t * .55), 1.08 + .025 * t), .75, .55, 1.05)
        im = Image.blend(BLACK, im, eio(t / 1.2) * (1 - .9 * eio((t - 4.2) / .6)))
        im = rise(im, txt('Ta musique mérite', ISB, 70), W / 2, 880, t, .55, 4.4)
        im = rise(im, txt('un lecteur à sa hauteur.', ISB, 70), W / 2, 975, t, 1.5, 4.4)
    # ---------- 4.8 – 6.6 logo ----------
    elif t < 6.6:
        lt = t - 4.8; im = BLACK.copy()
        a = win(t, 4.95, 6.55, .6, .35); sc = 1.05 - .05 * eout(lt / 1.4)
        im = put(im, txt('Musichi', UNB, 150), W / 2 - 22, H / 2 - 20, a, sc)
        lw = txt('Musichi', UNB, 150).width * sc
        r = 18 * eout(clamp((t - 5.35) / .35)); x = W / 2 - 22 + lw / 2 + 22; y = H / 2 + 36
        if r > 0:
            d = ImageDraw.Draw(im); d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(c * a + 6 * (1 - a)) for c in ACC))
    # ---------- 6.6 – 12 colours ----------
    elif t < 12.0:
        lt = t - 6.6
        k1 = eio((t - 8.4) / .6); k2 = eio((t - 9.9) / .6)
        bg = Image.blend(Image.blend(glow('c0'), glow('c1'), k1), glow('c2'), k2)
        bg = Image.blend(BLACK, bg, eio(lt / .8))
        s = Image.blend(Image.blend(scr('p0'), scr('p1'), k1), scr('p2'), k2)
        im = place_phone(bg, s, cy=1210 + 140 * (1 - eout(lt / 1.1)), a=eio(lt / .6))
        im = headline(im, t, 6.9, 11.75, 'Ta musique, en couleurs.', 'Chaque pochette colore l’interface.')
    # ---------- 12 – 15.6 swipe ----------
    elif t < 15.6:
        lt = t - 12.0; bg = glow('c2'); k = eio((t - 13.25) / .5)
        bg = Image.blend(glow('c1'), glow('c2'), k) if t < 13.75 else glow('c2')
        a_s, b_s = scr('p1'), scr('p2'); comp = Image.new('RGB', (SW, SH))
        off = int(SW * k); comp.paste(a_s, (-off, 0)); comp.paste(b_s, (SW - off, 0))
        im = place_phone(bg, comp, cy=1210)
        if 12.8 < t < 13.9:
            q = eio((t - 12.95) / .7); fx = W / 2 + 150 - 300 * q; im = finger(im, fx, 1210 - 360, win(t, 12.8, 13.9, .15, .2))
        im = headline(im, t, 12.3, 15.35, 'Un geste suffit.', 'Glisse la pochette pour passer au suivant.')
    # ---------- 15.6 – 19.6 library ----------
    elif t < 19.6:
        lt = t - 15.6; bg = glow('c2'); k = eio((t - 16.3) / .7)
        base = scr('fav_on').copy()
        if k > 0:
            base = Image.blend(base, Image.new('RGB', base.size, (0, 0, 0)), .45 * k)
            off = int((1 - k) * SH); base.paste(scr('lib').crop((0, 0, SW, SH - off)), (0, off))
        im = place_phone(bg, base, cy=1210)
        if 15.95 < t < 16.95:
            q = eio((t - 16.05) / .7); im = finger(im, W / 2, 1210 + 560 - 420 * q, win(t, 15.95, 16.95, .15, .2))
        im = headline(im, t, 15.9, 19.35, 'Ta bibliothèque,', 'toujours à portée de main.')
    # ---------- 19.6 – 24 features ----------
    elif t < 24.0:
        lt = t - 19.6; im = Image.blend(BLACK, glow('c1', .35), eio(lt / .6) * (1 - eio((t - 23.5) / .5)))
        rows = [('offline', 'Hors ligne', 'Ta musique, même sans réseau.', 19.9), ('noads', 'Sans publicité', 'Rien entre toi et le son.', 20.82), ('nosub', 'Sans abonnement', 'Gratuit. Pour de vrai.', 22.16)]
        for i, (ic, a, b, t0) in enumerate(rows):
            y = 760 + i * 210; al = win(t, t0, 23.85, .5, .35); dx = (1 - eout((t - t0) / .7)) * 30
            im = put(im, icon(ic), 250 + dx, y, al)
            im = put(im, txt(a, ISB, 58), 0 + 330 + txt(a, ISB, 58).width / 2 + dx, y - 22, al)
            im = put(im, txt(b, IRG, 36, GREY), 330 + txt(b, IRG, 36, GREY).width / 2 + dx, y + 36, al)
    # ---------- 24 – 30 end ----------
    else:
        lt = t - 24.0; im = Image.blend(BLACK, glow('c2', .4), eio(lt / 1.0))
        im = put(im, appicon(300), W / 2, 760 - 20 * (1 - eout(lt / .9)), eio(lt / .6))
        im = rise(im, txt('Musichi', UNB, 130), W / 2 - 16, 1010, t, 24.35, 40)
        if t > 24.6:
            r = 15 * eout(clamp((t - 24.6) / .35)); lw = txt('Musichi', UNB, 130).width
            d = ImageDraw.Draw(im); x = W / 2 - 16 + lw / 2 + 18; y = 1046; d.ellipse([x - r, y - r, x + r, y + r], fill=ACC)
        pa = win(t, 25.2, 40, .6, .3)
        if pa > 0:
            pill = Image.new('RGBA', (760, 100), (0, 0, 0, 0)); dp = ImageDraw.Draw(pill); dp.rounded_rectangle([0, 0, 759, 99], 50, fill=(255, 255, 255, 240))
            tx = txt('Disponible sur ton smartphone', ISB, 38, (12, 10, 16)); pill.alpha_composite(tx, (int(380 - tx.width / 2), int(50 - tx.height / 2)))
            im = put(im, pill, W / 2, 1190 + (1 - eout((t - 25.2) / .7)) * 20, pa)
        if t > 29.2: im = Image.blend(im, BLACK, eio((t - 29.2) / .8))
    return Image.composite(im, BLACK, VIG)

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for tt in sys.argv[2:]: frame(float(tt)).resize((360, 640), Image.LANCZOS).save(f'{D}pst_{tt}.jpg', quality=80)
    else:
        a, b, out = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', out + '.tmp.mp4'], stdin=subprocess.PIPE)
        for i in range(int(round(a * FPS)), int(round(b * FPS))): p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); p.wait(); assert p.returncode == 0; os.replace(out + '.tmp.mp4', out); print('ok', out)
