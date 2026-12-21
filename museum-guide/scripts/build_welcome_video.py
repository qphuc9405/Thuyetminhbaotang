"""Build the ~2 minute introduction film shown on the welcome screen (vi / en / zh).

Visuals: existing project illustrations and app screenshots, animated with
camera moves, title cards and lower-thirds (Pillow). Music: an original score
synthesised in intro_film/music.py. Narration: Piper voices when the models are
present in museum-guide/data/models/piper (or --voice-dir); otherwise the film
is built with music only and the narration is kept as captions (.vtt).

Build dependencies: Pillow, numpy, ffmpeg (system or imageio-ffmpeg), optional piper-tts.
Usage: python museum-guide/scripts/build_welcome_video.py [--lang vi] [--no-voice] [--preview]
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent / 'intro_film'))
from music import SR, compose  # noqa: E402
from story import INTERFACE_TAG, SCENES  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'frontend/public'
FILM = Path(__file__).resolve().parent / 'intro_film'
OUT = PUBLIC / 'intro'
VOICE_DIR = ROOT / 'museum-guide/data/models/piper'
MODELS = {'vi': 'vi_VN-vais1000-medium', 'en': 'en_US-lessac-medium', 'zh': 'zh_CN-huayan-medium'}
W, H, FPS = 1280, 720, 25
XFADE = .8
GOLD, CREAM, INK = (222, 184, 112), (246, 239, 224), (8, 22, 24)
CJK_FONTS = ['C:/Windows/Fonts/msyh.ttc', '/System/Library/Fonts/PingFang.ttc', '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',
             '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']


def ffmpeg_exe():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except ImportError:
        found = shutil.which('ffmpeg')
        if not found:
            sys.exit('ffmpeg not found: install it or `pip install imageio-ffmpeg`')
        return found


# ---------- typography ----------
class Fonts:
    def __init__(self, lang):
        f = FILM / 'fonts'
        cjk = next((p for p in CJK_FONTS if Path(p).exists()), None) if lang == 'zh' else None
        if lang == 'zh' and not cjk:
            sys.exit('No CJK font found for the Chinese film; add one to CJK_FONTS')

        def serif(size, weight=600):
            if cjk:
                return ImageFont.truetype(cjk, size)
            font = ImageFont.truetype(str(f / 'PlayfairDisplay[wght].ttf'), size)
            font.set_variation_by_axes([weight])
            return font

        def sans(size, style='Regular'):
            return ImageFont.truetype(cjk, size) if cjk else ImageFont.truetype(str(f / f'BeVietnamPro-{style}.ttf'), size)
        self.serif, self.sans = serif, sans
        self.latin_sans = lambda size, style='Regular': ImageFont.truetype(str(f / f'BeVietnamPro-{style}.ttf'), size)
        self.latin_serif = lambda size, weight=600: (lambda font: (font.set_variation_by_axes([weight]), font)[1])(
            ImageFont.truetype(str(f / 'PlayfairDisplay[wght].ttf'), size))


def wrap(text, font, width):
    if any('\u4e00' <= c <= '\u9fff' for c in text):
        lines, line = [], ''
        for ch in text:
            if font.getlength(line + ch) > width and line:
                lines.append(line)
                line = ''
            line += ch
        return lines + [line] if line else lines
    lines, line = [], ''
    for word in text.split():
        trial = (line + ' ' + word).strip()
        if font.getlength(trial) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def text_layer(lines, font, fill, spacing=1.18, tracking=0, shadow=True, align='left'):
    """Render lines to a tight RGBA image with a soft shadow."""
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * spacing)

    def width(s):
        return font.getlength(s) + tracking * max(0, len(s) - 1)
    w = int(max(width(s) for s in lines)) + 24
    h = lh * len(lines) + 24
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(lines):
        x = 12 + ((w - 24 - width(s)) / 2 if align == 'center' else 0)
        y = 12 + i * lh
        if tracking:
            for ch in s:
                d.text((x, y), ch, font=font, fill=fill)
                x += font.getlength(ch) + tracking
        else:
            d.text((x, y), s, font=font, fill=fill)
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        sh.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .55)))
        img = Image.alpha_composite(sh, img)
    return img


# ---------- image helpers ----------
def load(ref):
    where, name = ref.split(':', 1)
    return Image.open((PUBLIC if where == 'public' else FILM / 'screens') / name).convert('RGBA')


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def ken_burns(src, p, move):
    (x0, y0, z0), (x1, y1, z1) = move
    e = p * p * (3 - 2 * p)
    cx, cy, z = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e, z0 + (z1 - z0) * e
    bw, bh = src.width / z, src.height / z
    left = min(max(cx * src.width - bw / 2, 0), src.width - bw)
    top = min(max(cy * src.height - bh / 2, 0), src.height - bh)
    return src.transform((W, H), Image.EXTENT, (left, top, left + bw, top + bh), Image.BICUBIC)


def gradient(direction, strength=.88, reach=.7):
    a = np.zeros((H, W), np.float32)
    if direction == 'left':
        x = np.linspace(0, 1, W)[None, :]
        a[:] = np.clip(1 - x / reach, 0, 1) ** 1.6
    elif direction == 'bottom':
        y = np.linspace(0, 1, H)[:, None]
        a[:] = np.clip((y - (1 - reach)) / reach, 0, 1) ** 1.4
    else:  # vignette
        y, x = np.mgrid[0:H, 0:W]
        r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
        a[:] = np.clip((r - .35) / .9, 0, 1) ** 1.5
    img = Image.new('RGBA', (W, H), INK + (0,))
    img.putalpha(Image.fromarray((a * 255 * strength).astype(np.uint8)))
    return img


def rounded(img, radius):
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    img = img.copy()
    img.putalpha(mask)
    return img


def framed(img, width, radius=14):
    img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    img = rounded(img, radius)
    pad = 40
    canvas = Image.new('RGBA', (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    shadow = Image.new('L', canvas.size, 0)
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 12, pad + img.width, pad + img.height + 12), radius, fill=150)
    canvas.putalpha(shadow.filter(ImageFilter.GaussianBlur(16)))
    canvas.alpha_composite(img, (pad, pad))
    border = ImageDraw.Draw(canvas)
    border.rounded_rectangle((pad, pad, pad + img.width - 1, pad + img.height - 1), radius, outline=(255, 255, 255, 60), width=1)
    return canvas


def backdrop(ref='public:map/flycam.webp', blur=18, dark=.64):
    img = cover(load(ref), W, H).filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(Image.new('RGBA', (W, H), INK + (int(255 * dark),)))
    img.alpha_composite(gradient('vignette', .8))
    return img


def ease(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


def with_alpha(img, a):
    if a >= .999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel('A').point(lambda v: int(v * a)))
    return out


# ---------- scenes ----------
class Scene:
    def __init__(self, spec, lang, fonts):
        self.spec, self.lang, self.f = spec, lang, fonts
        self.items = []  # (layer, x, y, delay)
        kind = spec['kind']
        getattr(self, 'setup_' + kind)()

    def tr(self, key):
        return self.spec[key][self.lang]

    def add(self, layer, x, y, delay):
        self.items.append((layer, x, y, delay))
        return layer

    def tag(self, label):
        self.add(text_layer([label], self.f.sans(13, 'Light'), (255, 255, 255, 170), shadow=False), W - 30 - int(self.f.sans(13, 'Light').getlength(label)) - 24, H - 44, 1.2)

    def lower_text(self, x, y, width, eyebrow=None, title_size=54, index=None):
        f = self.f
        if index:
            y += self.add(text_layer([index], f.latin_serif(64, 500), GOLD + (255,)), x - 12, y - 12, .35).height - 30
        if eyebrow:
            lay = self.add(text_layer([eyebrow], f.sans(15, 'SemiBold'), GOLD + (255,), tracking=3), x - 12, y - 12, .35)
            y += lay.height - 6
        lines = wrap(self.tr('title'), f.serif(title_size), width)
        lay = self.add(text_layer(lines, f.serif(title_size), CREAM + (255,), spacing=1.08), x - 12, y - 12, .55)
        y += lay.height - 14
        self.rule = (x, y + 4)
        y += 22
        lines = wrap(self.tr('body'), f.sans(21, 'Light'), width)
        lay = self.add(text_layer(lines, f.sans(21, 'Light'), CREAM + (235,), spacing=1.4), x - 12, y - 12, .8)
        return y + lay.height - 12

    def stats_row(self, x, y):
        f = self.f
        for i, (value, label) in enumerate(self.spec.get('stats', [])):
            value = value if self.lang == 'vi' else value.replace(',', '.')
            v = self.add(text_layer([value], f.latin_serif(38, 600), GOLD + (255,)), x - 12, y - 12, 1.25 + i * .3)
            lbl = wrap(label[self.lang], f.sans(14), 170)
            self.add(text_layer(lbl, f.sans(14), CREAM + (210,), spacing=1.3), x - 12, y + v.height - 30, 1.35 + i * .3)
            x += max(v.width - 24, 170) + 34

    def setup_title(self):
        self.src = load(self.spec['image'])
        scrim = Image.new('L', (W, H), 0)
        ImageDraw.Draw(scrim).ellipse((W * .18, H * .22, W * .82, H * .78), fill=150 if self.spec.get('closing') else 90)
        center = Image.new('RGBA', (W, H), INK + (0,))
        center.putalpha(scrim.filter(ImageFilter.GaussianBlur(90)))
        self.overlays = [gradient('vignette', .95), Image.new('RGBA', (W, H), INK + (95,)), center]
        f = self.f
        closing = self.spec.get('closing')
        eb = text_layer([self.tr('eyebrow')], f.sans(17, 'SemiBold'), GOLD + (255,), tracking=4, align='center')
        title = text_layer([self.tr('title')], f.serif(100 if not closing else 76, 600), CREAM + (255,), align='center')
        body = text_layer([self.tr('body')], f.sans(25, 'Light'), CREAM + (240,), align='center')
        total = eb.height + title.height + body.height + 10
        y = (H - total) // 2 - 10
        self.add(eb, (W - eb.width) // 2, y, .6 if not closing else .4)
        y += eb.height - 6
        self.add(title, (W - title.width) // 2, y, 1.1 if not closing else .8)
        y += title.height
        self.rule = (W // 2, y - 4, 'center')
        self.add(body, (W - body.width) // 2, y + 12, 1.8 if not closing else 1.4)

    def setup_photo(self):
        self.src = load(self.spec['image'])
        self.overlays = [gradient('left', .9, .72), gradient('bottom', .55, .45)]
        end = self.lower_text(72, 0, 560, eyebrow=self.tr('eyebrow'))
        # Vertically anchor the block above the stats row.
        block = end + (110 if self.spec.get('stats') else 0)
        shift = H - 70 - block
        self.items = [(lay, x, y + shift, d) for lay, x, y, d in self.items]
        self.rule = (self.rule[0], self.rule[1] + shift)
        if self.spec.get('stats'):
            self.stats_row(72, end + shift + 22)

    def setup_card(self):
        self.src = backdrop(self.spec['image'], blur=26, dark=.72)
        self.overlays = []
        f = self.f
        eb = text_layer([self.tr('eyebrow')], f.sans(16, 'SemiBold'), GOLD + (255,), tracking=5, align='center')
        self.add(eb, (W - eb.width) // 2, H // 2 - 110, .4)
        title = text_layer([self.tr('title')], f.serif(64, 500), CREAM + (255,), align='center')
        self.add(title, (W - title.width) // 2, H // 2 - 76, .9)
        self.rule = (W // 2, H // 2 - 76 + title.height - 2, 'center')
        body = text_layer([self.tr('body')], f.sans(22, 'Light'), CREAM + (225,), align='center')
        self.add(body, (W - body.width) // 2, H // 2 - 76 + title.height + 18, 1.6)

    def setup_screen(self):
        self.src = backdrop()
        self.overlays = []
        self.shot = framed(load(self.spec['image']), 720)
        self.shot_pos = (W - self.shot.width + 10, (H - self.shot.height) // 2)
        self.lower_text(70, 190, 380, index=self.spec['index'], title_size=44)
        self.tag(INTERFACE_TAG[self.lang])

    def setup_guide(self):
        self.src = backdrop('public:museum/nha-trung-bay-mat-tien.jpg', blur=14, dark=.60)
        self.overlays = []
        g = load(self.spec['image'])
        if 'image2' in self.spec:
            g1 = g.resize((round(g.width * 450 / g.height), 450), Image.LANCZOS)
            g2 = load(self.spec['image2'])
            g2 = g2.resize((round(g2.width * 450 / g2.height), 450), Image.LANCZOS)
            canvas_w = 760
            canvas = Image.new('RGBA', (canvas_w, 480), (0, 0, 0, 0))
            canvas.alpha_composite(g2, (canvas_w - g2.width + 65, 30))
            canvas.alpha_composite(g1, (-40, 30))
            self.shot, self.shot_pos = canvas, (W - canvas_w + 10, H - 470)
        else:
            g = g.resize((round(g.width * 620 / g.height), 620), Image.LANCZOS)
            self.shot, self.shot_pos = g, (W - g.width + 40, H - g.height + 10)
        y = self.lower_text(70, 190, 400, index=self.spec['index'], title_size=44)
        x = 70
        for i, chip in enumerate(self.spec['chips']):
            font = self.f.latin_sans(17, 'Medium') if chip != '中文' else (self.f.sans(17) if self.lang == 'zh' else ImageFont.truetype(next((p for p in CJK_FONTS if Path(p).exists()), str(FILM / 'fonts/BeVietnamPro-Medium.ttf')), 17))
            tw = int(font.getlength(chip))
            pill = Image.new('RGBA', (tw + 36, 40), (0, 0, 0, 0))
            d = ImageDraw.Draw(pill)
            d.rounded_rectangle((0, 0, pill.width - 1, 39), 20, fill=(255, 255, 255, 28), outline=GOLD + (200,))
            d.text((18, 8), chip, font=font, fill=CREAM)
            self.add(pill, x, y + 14, 1.3 + i * .25)
            x += pill.width + 12

    def setup_tickets(self):
        self.src = backdrop()
        self.overlays = []
        a, b = framed(load(self.spec['image']), 360, 12), framed(load(self.spec['image2']), 360, 12)
        self.cards = [(a, (W - 2 * a.width + 70, 110), .5), (b, (W - b.width - 10, 170), 1.1)]
        self.lower_text(70, 190, 380, index=self.spec['index'], title_size=44)
        self.tag(INTERFACE_TAG[self.lang])

    def render(self, t, dur):
        p = min(max(t / (dur + XFADE), 0), 1)
        kind = self.spec['kind']
        if kind in ('title', 'photo'):
            frame = ken_burns(self.src, p, self.spec['move'])
        else:
            frame = ken_burns(self.src, p, ((.5, .5, 1.06), (.5, .5, 1.0)))
        for o in self.overlays:
            frame.alpha_composite(o)
        if kind in ('screen', 'guide'):
            a = ease((t - .2) / .9)
            s = 1 + .035 * p if kind == 'screen' else 1
            shot = self.shot if s == 1 else self.shot.resize((round(self.shot.width * s), round(self.shot.height * s)), Image.BILINEAR)
            x = self.shot_pos[0] - (shot.width - self.shot.width) // 2 + int((1 - a) * 60)
            y = self.shot_pos[1] - (shot.height - self.shot.height) // 2
            frame.alpha_composite(with_alpha(shot, a), (x, y))
        if kind == 'tickets':
            for img, (x, y), delay in self.cards:
                a = ease((t - delay) / .9)
                frame.alpha_composite(with_alpha(img, a), (x, y + int((1 - a) * 40) - int(10 * p)))
        for lay, x, y, delay in self.items:
            a = ease((t - delay) / .8)
            if a > 0:
                frame.alpha_composite(with_alpha(lay, a), (x, y + int((1 - a) * 18)))
        if hasattr(self, 'rule'):
            a = ease((t - .9) / 1.0)
            if a > 0:
                d = ImageDraw.Draw(frame)
                if len(self.rule) == 3:
                    half = int(60 * a)
                    d.line((self.rule[0] - half, self.rule[1], self.rule[0] + half, self.rule[1]), fill=GOLD + (230,), width=2)
                else:
                    d.line((self.rule[0], self.rule[1], self.rule[0] + int(90 * a), self.rule[1]), fill=GOLD + (230,), width=2)
        return frame


# ---------- audio ----------
def synth_voice(text, lang, voice_dir, path):
    model = voice_dir / (MODELS[lang] + '.onnx')
    subprocess.run([sys.executable, '-m', 'piper', '-m', str(model), '-f', str(path)], input=text, text=True,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(str(path)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        rate = w.getframerate()
    # Resample to the music rate (linear is fine for speech at 22.05 kHz -> 44.1 kHz).
    n = int(len(data) * SR / rate)
    return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data)


def load_bg_audio(path, total):
    with wave.open(str(path)) as w:
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        data = raw.reshape(-1, 2)
    else:
        data = np.repeat(raw[:, None], 2, axis=1)
    target = int(total * SR)
    if len(data) < target:
        pad = np.zeros((target - len(data), 2), np.float32)
        data = np.vstack([data, pad])
    else:
        data = data[:target].copy()
    fade = min(int(2.0 * SR), len(data))
    data[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    return data


def build(lang, voice, temp, ffmpeg, preview=False, bg_audio=None):
    fonts = Fonts(lang)
    voices = {}
    if voice:
        for i, spec in enumerate(SCENES):
            voices[i] = synth_voice(spec['say'][lang], lang, voice, temp / f'{lang}-{i}.wav')
    starts, t = [], 1.0 if voice else 0.0
    durations = []
    for i, spec in enumerate(SCENES):
        dur = spec['seconds']
        if i in voices:
            dur = max(dur, len(voices[i]) / SR + 1.6)
        starts.append(t)
        durations.append(dur)
        t += dur
    total = t + 1.0
    scenes = [Scene(spec, lang, fonts) for spec in SCENES]

    # Audio: existing background track (if provided) or synthesised score + optional narration.
    if bg_audio and Path(bg_audio).exists():
        music = load_bg_audio(bg_audio, total)
    else:
        lift = (starts[7], starts[-1])
        music = compose(total, accents=(0.4, starts[7] - .3), lift=lift, outro=starts[-1])
    narration = np.zeros(len(music), np.float32)
    for i, v in voices.items():
        at = int((starts[i] + .5) * SR)
        narration[at:at + len(v)] += v[:len(narration) - at] * .95
    if voices:
        env = np.convolve(np.abs(narration) > .01, np.ones(int(.4 * SR)) / int(.4 * SR), 'same')
        duck = 1 - .55 * np.clip(env * 3, 0, 1)
        music = music * duck[:, None]
    mix = np.clip(music * (.55 if voices else 1.0 if bg_audio else .9) + narration[:, None], -1, 1)
    wav_path = temp / f'mix-{lang}.wav'
    with wave.open(str(wav_path), 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    out = OUT / f'welcome-{lang}.mp4' if not preview else temp / f'preview-{lang}.mp4'
    cmd = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
           '-r', str(FPS), '-i', '-', '-i', str(wav_path), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'fast',
           '-crf', '24', '-tune', 'film', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', str(out)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(total * FPS)
    for k in range(frames):
        now = k / FPS
        i = max(j for j in range(len(SCENES)) if starts[j] - XFADE / 2 <= now or j == 0)
        frame = scenes[i].render(now - starts[i], durations[i])
        boundary = starts[i] + durations[i]
        if i + 1 < len(SCENES) and now > boundary - XFADE / 2:
            nxt = scenes[i + 1].render(now - starts[i + 1], durations[i + 1])
            frame = Image.blend(frame, nxt, ease((now - (boundary - XFADE / 2)) / XFADE))
        fade = min(1, (total - now) / 1.2)
        rgb = frame.convert('RGB')
        if fade < 1:
            rgb = Image.blend(Image.new('RGB', (W, H)), rgb, max(fade, 0))
        enc.stdin.write(rgb.tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit('ffmpeg failed')

    def stamp(sec):
        return f'{int(sec // 60):02}:{sec % 60:06.3f}'
    cues = [f'{i + 1}\n{stamp(starts[i] + .4)} --> {stamp(starts[i] + durations[i] - .1)}\n{spec["say"][lang]}'
            for i, spec in enumerate(SCENES)]
    if not preview:
        (OUT / f'welcome-{lang}.vtt').write_text('WEBVTT\n\n' + '\n\n'.join(cues) + '\n', encoding='utf-8')
    return {'duration_seconds': round(total, 2), 'narrated': bool(voices), 'file': out.name, 'scene_starts': [round(s, 2) for s in starts]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--lang', choices=list(MODELS), action='append')
    ap.add_argument('--voice-dir', type=Path, default=VOICE_DIR)
    ap.add_argument('--no-voice', action='store_true', help='music and captions only')
    ap.add_argument('--bg-audio', type=Path, default=FILM / 'bg-music.wav', help='optional stereo 44.1kHz wav background music')
    ap.add_argument('--preview', action='store_true', help='write to a temp folder and print the path')
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ffmpeg = ffmpeg_exe()
    langs = args.lang or list(MODELS)
    results = {}
    bg_audio = args.bg_audio if args.bg_audio and args.bg_audio.exists() else None
    with tempfile.TemporaryDirectory(prefix='museum-intro-') as temp:
        temp = Path(temp)
        for lang in langs:
            voice = None
            if not args.no_voice and (args.voice_dir / (MODELS[lang] + '.onnx')).exists():
                voice = args.voice_dir
            elif not args.no_voice:
                print(f'[{lang}] Piper model not found in {args.voice_dir}; building with music and captions only')
            results[lang] = build(lang, voice, temp, ffmpeg, args.preview, bg_audio=bg_audio)
            if args.preview:
                keep = Path(tempfile.gettempdir()) / results[lang]['file']
                shutil.copy(temp / results[lang]['file'], keep)
                results[lang]['file'] = str(keep)
            print(lang, json.dumps(results[lang], ensure_ascii=False))
    if not args.preview:
        manifest_path = OUT / 'manifest.json'
        old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        films = {**old.get('films', {}), **results}
        manifest = {'fps': FPS, 'resolution': [W, H], 'films': films,
                    'scenes': [{'kind': s['kind'], 'image': s['image'], 'say': s['say']} for s in SCENES],
                    'audio_models': MODELS, 'music': 'Original score synthesised by intro_film/music.py (no third-party audio).',
                    'description': 'Edited introduction using project illustrations and app screenshots; not archival film.'}
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
