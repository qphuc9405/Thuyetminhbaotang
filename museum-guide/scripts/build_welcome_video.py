"""Build an introductory film from existing project illustrations and Piper voices.

Optional build dependency: imageio-ffmpeg. No cloud calls or new historical imagery.
"""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from imageio_ffmpeg import get_ffmpeg_exe

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'frontend/public'
OUT = PUBLIC / 'intro'
TEXT = {
    'vi': 'Xin chào bạn! Chào mừng bạn đến với không gian di sản số Vĩ tuyến mười bảy, đôi bờ Hiền Lương, Bến Hải. Mời bạn ghé nhà trưng bày, khám phá từng khu vực và lắng nghe những câu chuyện từ tư liệu. Hãy chọn điểm đến trên bản đồ để bắt đầu hành trình.',
    'en': 'Welcome to the digital heritage experience of the seventeenth parallel, Hien Luong and Ben Hai. Begin at the exhibition hall, explore the different areas, and listen to stories grounded in the museum documents. Choose a destination on the map and start your own journey.',
    'zh': '您好，欢迎来到十七度线贤良桥与边海河数字遗产空间。请先走进展厅，再探索各个区域，聆听文献中的故事。选择地图上的目的地，开始您的参观之旅。',
}
MODELS = {'vi': 'vi_VN-vais1000-medium', 'en': 'en_US-lessac-medium', 'zh': 'zh_CN-huayan-medium'}
ASSETS = ['home-map-clean-toolbar.png', 'museum-room.webp', 'flag-3d.png', 'bridge-3d.png', 'union-reference.png', 'monument-3d.png']


def run(args, **kw):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, **kw)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='museum-intro-') as temp:
        temp = Path(temp)
        seconds = {}
        for lang, model in MODELS.items():
            wav = temp / f'{lang}.wav'
            run([sys.executable, '-m', 'piper', '-m', str(ROOT / 'museum-guide/data/models/piper' / (model + '.onnx')),
                 '-f', str(wav)], input=TEXT[lang], text=True)
            with wave.open(str(wav)) as audio:
                seconds[lang] = audio.getnframes() / audio.getframerate()
        duration = max(24, math.ceil((max(seconds.values()) + 1) / 6) * 6)
        scene_duration = duration / len(ASSETS)
        for i, asset in enumerate(ASSETS):
            # The existing map includes old UI at its top/bottom. Crop those
            # strips out of the film rather than presenting buttons as scenery.
            crop_ui = 'crop=iw:trunc(ih*0.72/2)*2:0:trunc(ih*0.16/2)*2,' if i == 0 else ''
            filters = crop_ui + ("scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
                       "zoompan=z='min(zoom+0.00035,1.045)':d=1:s=1280x720:fps=24,"
                       f"trim=duration={scene_duration},setpts=PTS-STARTPTS,"
                       f"fade=t=in:st=0:d=0.3,fade=t=out:st={scene_duration-.3}:d=0.3,format=yuv420p")
            run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-framerate', '24',
                 '-i', str(PUBLIC / asset), '-vf', filters, '-t', str(scene_duration), '-an',
                 '-c:v', 'libx264', '-preset', 'fast', '-crf', '24', '-threads', '2', str(temp / f'scene-{i}.mp4')])
        concat = temp / 'scenes.txt'
        concat.write_text('\n'.join(f"file '{temp / f'scene-{i}.mp4'}'" for i in range(len(ASSETS))))
        run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat),
             '-c', 'copy', str(temp / 'visual.mp4')])
        for lang in TEXT:
            run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-i', str(temp / 'visual.mp4'),
                 '-i', str(temp / f'{lang}.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                 '-c:a', 'aac', '-b:a', '96k', '-af', 'apad,afade=t=in:d=0.2', '-t', str(duration),
                 '-movflags', '+faststart', str(OUT / f'welcome-{lang}.mp4')])
            # The full greeting remains available as captions throughout the film.
            (OUT / f'welcome-{lang}.vtt').write_text(f'WEBVTT\n\n00:00.000 --> 00:{duration:02}.000\n{TEXT[lang]}\n')
        manifest = {'duration_seconds': duration, 'fps': 24, 'resolution': [1280, 720], 'illustrations': ASSETS,
                    'audio_models': MODELS, 'narration_seconds': seconds, 'transcripts': TEXT,
                    'description': 'Edited introduction using existing digital illustrations; not archival film.'}
        (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        print(json.dumps({'duration_seconds': duration, 'files': [p.name for p in OUT.glob('*.mp4')]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
