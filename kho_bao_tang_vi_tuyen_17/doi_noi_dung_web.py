"""Thay hai khối thuyết minh tĩnh của frontend, có bản sao và kiểm tra trước khi phục hồi."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent
BACKUP = ".bao_tang_kho_moi_v1"
TARGETS = (
    "frontend/src/i18n.tsx",
    "frontend/src/zoneIntros.ts",
    "frontend/src/App.tsx",
    "frontend/src/narrationTexts.ts",
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def atomically(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        f.write(content)
    try:
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def replace_once(text, pattern, replacement):
    out, n = re.subn(pattern, lambda _: replacement, text, flags=re.S | re.M)
    if n != 1:
        raise SystemExit("Không tìm thấy đúng khối nội dung trong frontend. Giữ nguyên file trên máy.")
    return out


def overlay(contents):
    data = json.loads((HERE / "content/ui-content.json").read_text(encoding="utf8"))
    zones = json.dumps(data["zones"],ensure_ascii=False,indent=2)
    home = json.dumps(data["home"],ensure_ascii=False)
    descriptions = {z: value["description"] for z,value in data["zones"].items()}
    intro = json.dumps(descriptions,ensure_ascii=False,indent=2)
    i18n = contents[0].decode()
    i18n = replace_once(i18n, r"^  homeIntroText: \{[^\n]*\n.*?^  \},\n", f"  homeIntroText: {home},\n")
    i18n = replace_once(i18n, r"^export const ZONE_TEXT: Record<ZoneId, ZoneText> = \{.*?^\};",
                        f"export const ZONE_TEXT: Record<ZoneId, ZoneText> = {zones};")
    narr = ("import type { ZoneId } from './data';\nimport type { Lang } from './i18n';\n\n"
            f"export const ZONE_INTRO: Record<ZoneId, Record<Lang, string>> = {intro};\n")
    app = contents[2].decode()
    app = replace_once(app, r"^const homeAudioSource = [^;]+;\n", "")
    app = replace_once(app, r"^import \{ getAudio, pause, playFile, resume, setMuted, stopAll, toggle \} from './audio';",
                       "import { getAudio, stopAll, toggle } from './audio';")
    button_at = app.index("function HomeNarrationButton")
    pre, tail = app[:button_at], app[button_at:]
    count = tail.count("    playFile(key, homeAudioSource);")
    if count != 1:
        raise SystemExit("Không nhận dạng được nút lời đọc trang chủ. Giữ file giao diện trên máy.")
    tail = replace_once(tail, r"^  const activate = \(\) => \{\n.*?^  \};",
                        "  const activate = () => toggle(key, homeIntroText(lang), lang, narrators.home.voice);")
    texts = contents[3].decode()
    texts = replace_once(texts, r"^export const HOME_INTRO_TTS_LANGS: Lang\[\] = .*?;",
                         "export const HOME_INTRO_TTS_LANGS: Lang[] = ['vi', 'en', 'zh'];")
    texts = texts.replace("Bài giới thiệu trang chủ. Tiếng Việt phát tệp âm thanh có sẵn (App.tsx), chỉ en/zh gọi TTS.",
                          "Bài giới thiệu trang chủ dùng chung văn bản mới ở cả ba ngôn ngữ.")
    return [i18n.encode(), narr.encode(), (pre + tail).encode(), texts.encode()]


def main():
    args = argparse.ArgumentParser()
    args.add_argument("mode",choices=("apply","restore"))
    args.add_argument("repo",type=Path)
    args = args.parse_args()
    repo = args.repo.resolve()
    files = [repo / f for f in TARGETS]
    if not all(f.is_file() for f in files):
        raise SystemExit("Không thấy file frontend. Chạy tại thư mục repo Thuyetminhbaotang.")
    state = repo / BACKUP
    journal = state / "manifest.json"
    current = [f.read_bytes() for f in files]
    if args.mode == "apply" and not journal.exists():
        new = overlay(current)
        state.mkdir(mode=0o700,exist_ok=True)
        for i, raw in enumerate(current):
            backup = state / f"{i}.original"
            if backup.exists() and backup.read_bytes() != raw:
                raise SystemExit("Có bản sao cũ chưa được xác nhận. Các file giao diện vẫn giữ nguyên.")
            atomically(backup,raw)
        atomically(journal,json.dumps({"original":[digest(x) for x in current],
                                       "overlay":[digest(x) for x in new]}).encode())
    elif not journal.exists():
        print("Chưa thay phần nội dung tĩnh trên bản repo này.")
        return
    manifest = json.loads(journal.read_text())
    original = [(state / f"{i}.original").read_bytes() for i in range(len(files))]
    for i in range(len(files)):
        if digest(original[i]) != manifest["original"][i]:
            raise SystemExit("Bản sao giao diện không khớp. Dừng để giữ nguyên dữ liệu.")
        if digest(current[i]) not in (manifest["original"][i],manifest["overlay"][i]):
            raise SystemExit(f"{TARGETS[i]} đã được sửa từ lúc thay kho. Hãy hợp nhất thủ công với {state / f'{i}.original'}.")
    result = overlay(original) if args.mode == "apply" else original
    expected = manifest["overlay" if args.mode == "apply" else "original"]
    if [digest(raw) for raw in result] != expected:
        raise SystemExit("Phiên bản nội dung mới không khớp bản sao hiện có.")
    for path, raw in zip(files,result):
        if path.read_bytes() != raw:
            atomically(path,raw)
    print("Tổng quan mới đã nạp." if args.mode == "apply" else "Đã phục hồi tổng quan cũ.")


if __name__ == "__main__":
    main()
