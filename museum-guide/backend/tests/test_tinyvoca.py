"""TTS_PROVIDER=tinyvoca: giọng nữ tiếng Việt đọc bằng TinyVoca, giọng nam và tiếng Anh/Trung đọc bằng Piper."""
import io
import wave
from pathlib import Path

import pytest

from app.core.exceptions import TTSUnavailable
from app.services.tts_service import TTSService, Voice, spell_dates, tinyvoca_chunks, tinyvoca_g2p, tinyvoca_wav


def piper_dir(tmp_path: Path, *names: str) -> Path:
    voices = tmp_path / "piper"
    voices.mkdir(exist_ok=True)
    for name in names:
        for suffix in (".onnx", ".onnx.json"):
            (voices / f"{name}{suffix}").write_bytes(b"x")
    return voices


def fake_tinyvoca(tmp_path: Path) -> Path:
    """Repo TinyVoca giả: models/tiny-voca-v0.2.2.onnx + src/tiny_voca_vi/{__init__,g2p,lexicon}.py."""
    root = tmp_path / "tiny-voca-vi"
    (root / "models").mkdir(parents=True)
    (root / "models/tiny-voca-v0.2.2.onnx").write_bytes(b"onnx")
    pkg = root / "src/tiny_voca_vi"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("raise RuntimeError('không được chạy __init__ (kéo torch)')\n")
    (pkg / "lexicon.py").write_text("WORD = 'x'\n")
    (pkg / "g2p.py").write_text(
        "from dataclasses import dataclass\n"
        "from .lexicon import WORD\n"
        "def normalize_text(t):\n    return ' '.join(t.split())\n"
        "@dataclass\nclass U:\n    phoneme_ids: list\n    tone_ids: list\n    syl_pos: list\n"
        "def phonemize(t):\n    n = len(t.split()) + 2\n    return U([1] * n, [0] * n, [3] * n)\n"
        "def stress_features(u):\n    return [[1.0, 0.0, 0.0]] * len(u.phoneme_ids)\n")
    return root


def tiny_settings(settings, tmp_path, **kw):
    root = fake_tinyvoca(tmp_path)
    return settings.model_copy(update={"tts_provider": "tinyvoca", "offline_mode": True,
                                       "tinyvoca_model": root / "models/tiny-voca-v0.2.2.onnx",
                                       "tts_voice_dir": piper_dir(tmp_path, "vi_VN-vais1000-medium", "en_US-lessac-medium",
                                                                  "zh_CN-huayan-medium", "vi_VN-nam"), **kw})


def test_female_vi_uses_tinyvoca_male_and_other_languages_use_piper(settings, tmp_path):
    tts = TTSService(tiny_settings(settings, tmp_path))
    female = tts.resolve_voice("vi", "female")
    assert female.provider == "tinyvoca" and female.voice_id == "tinyvoca-0" and female.model == "tiny-voca-v0.2.2"
    assert tts.resolve_voice("vi", None).provider == "tinyvoca"  # mặc định (không chọn nhân vật) là giọng nữ
    male = tts.resolve_voice("vi", "male")
    assert male.provider == "piper" and male.voice_id == "vi_VN-vais1000-medium"
    for lang in ("en", "zh"):
        assert tts.resolve_voice(lang, "female").provider == "piper"
    assert tts.languages == {"vi": True, "en": True, "zh": True}


def test_male_vi_can_use_its_own_piper_voice(settings, tmp_path):
    tts = TTSService(tiny_settings(settings, tmp_path, tts_voice_vi_male="vi_VN-nam"))
    assert tts.resolve_voice("vi", "male").voice_id == "vi_VN-nam"
    assert tts.resolve_voice("vi", "female").provider == "tinyvoca"


def test_voice_settings_change_cache_key(settings, tmp_path):
    s = tiny_settings(settings, tmp_path)
    a = TTSService(s).resolve_voice("vi", "female")
    b = TTSService(s.model_copy(update={"tinyvoca_speed": 1.2})).resolve_voice("vi", "female")
    c = TTSService(s.model_copy(update={"tinyvoca_voice_id": 2})).resolve_voice("vi", "female")
    assert a.revision != b.revision and c.voice_id == "tinyvoca-2"


def test_missing_model_is_reported(settings, tmp_path):
    s = tiny_settings(settings, tmp_path, tinyvoca_model=tmp_path / "khong-co.onnx")
    with pytest.raises(TTSUnavailable):
        TTSService(s).resolve_voice("vi", "female")


def test_g2p_loaded_without_package_init(settings, tmp_path):
    root = fake_tinyvoca(tmp_path)
    g2p = tinyvoca_g2p(str(root / "src"))
    assert g2p.phonemize("xin chào").phoneme_ids == [1, 1, 1, 1]


def test_chunks_keep_sentences_and_split_long_clauses():
    class G:
        @staticmethod
        def normalize_text(t):
            return " ".join(t.split())
    long = ", ".join(["một hai ba bốn năm sáu bảy tám chín mười"] * 6)
    out = tinyvoca_chunks(G, f"Câu một. Câu hai! {long}")
    assert out[:2] == ["Câu một.", "Câu hai!"]
    assert all(len(c.split()) <= 38 for c in out) and out[-1].endswith(".")


def test_wav_from_onnx(tmp_path):
    """Chạy ONNX thật (model giả cùng tên đầu vào với TinyVoca v0.2.2) và kiểm WAV 24 kHz mono 16-bit."""
    onnx = pytest.importorskip("onnx")
    from onnx import TensorProto as T, helper as h

    root = fake_tinyvoca(tmp_path)
    ins = [h.make_tensor_value_info(n, T.INT64, [1, None]) for n in ("phoneme_ids", "tone_ids", "syl_pos")]
    ins += [h.make_tensor_value_info("voice_id", T.INT64, [1])]
    ins += [h.make_tensor_value_info(n, T.FLOAT, [1]) for n in ("speed", "pitch_shift", "pause")]
    ins += [h.make_tensor_value_info("stress", T.FLOAT, [1, None, 3])]
    nodes = [h.make_node("Cast", ["phoneme_ids"], ["f"], to=T.FLOAT),
             h.make_node("Constant", [], ["r"], value=h.make_tensor("r", T.INT64, [2], [1, 600])),
             h.make_node("Tile", ["f", "r"], ["audio"])]  # biên độ 1.0 > 0.98: phải được hạ xuống
    model = h.make_model(h.make_graph(nodes, "fake", ins, [h.make_tensor_value_info("audio", T.FLOAT, [1, None])]),
                         opset_imports=[h.make_opsetid("", 17)])
    model.ir_version = 8
    path = root / "models/tiny-voca-v0.2.2.onnx"
    onnx.save(model, str(path))
    audio = tinyvoca_wav(path, root / "src", "r-test", "Câu một. Câu hai.", 1, 1.0, 0.0, 1.0)
    with wave.open(io.BytesIO(audio)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 24000)
        frames = w.getnframes()
    # 2 câu × (4 token × 600 mẫu) + khoảng lặng 0,25 s giữa hai câu
    assert frames == 2 * 4 * 600 + 6000


def test_missing_tinyvoca_falls_back_to_piper(client, monkeypatch):
    tts = client.app.state.tts
    monkeypatch.setattr(tts.s, "tts_provider", "tinyvoca")
    calls = []

    def resolve(language, voice_id, provider=None):
        calls.append(provider)
        if provider == "piper":
            return Voice("piper", "piper-onnx", "vi_VN-vais1000-medium", "r1")
        raise TTSUnavailable("thiếu model", code="tts_voice_unavailable")

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 50)
        return out.getvalue()

    monkeypatch.setattr(tts, "resolve_voice", resolve)
    monkeypatch.setattr(tts, "synthesize", synthesize)
    r = client.post("/api/narration/generate", json={"text": "Nữ chiến sĩ kể chuyện.", "language": "vi", "voice_id": "female"})
    assert r.status_code == 200 and r.json()["provider"] == "piper"
    assert calls == [None, "piper"]


def test_tinyvoca_runtime_error_falls_back_to_piper(client, monkeypatch):
    tts = client.app.state.tts
    monkeypatch.setattr(tts.s, "tts_provider", "tinyvoca")

    def resolve(language, voice_id, provider=None):
        if provider == "piper":
            return Voice("piper", "piper-onnx", "vi_VN-vais1000-medium", "r1")
        return Voice("tinyvoca", "tiny-voca-v0.2.2", "tinyvoca-1", "r2")

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        if voice.provider == "tinyvoca":
            raise TTSUnavailable("hỏng", code="tts_failed")
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 50)
        return out.getvalue()

    monkeypatch.setattr(tts, "resolve_voice", resolve)
    monkeypatch.setattr(tts, "synthesize", synthesize)
    r = client.post("/api/narration/generate", json={"text": "Nữ chiến sĩ kể chuyện tiếp.", "language": "vi", "voice_id": "female"})
    assert r.status_code == 200 and r.json()["provider"] == "piper"


def test_dates_are_spelled_for_g2p():
    assert spell_dates("Ngày 9-11-1958, đội sơn cầu") == "Ngày 9 tháng 11 năm 1958, đội sơn cầu"
    assert spell_dates("cầu bị đánh sập tháng 9-1966") == "cầu bị đánh sập tháng 9 năm 1966"
    assert spell_dates("giai đoạn 1954-1967 và mã 12-34-5678") == "giai đoạn 1954-1967 và mã 12-34-5678"


def test_male_vi_uses_tinyvoca_male_model_when_set(settings, tmp_path):
    s = tiny_settings(settings, tmp_path)
    male_model = tmp_path / "tiny-voca-vi-v0.2.4.onnx"
    male_model.write_bytes(b"onnx-nam")
    tts = TTSService(s.model_copy(update={"tinyvoca_model_male": str(male_model)}))
    male = tts.resolve_voice("vi", "male")
    assert male.provider == "tinyvoca" and male.voice_id == "tinyvoca-nam-0" and male.model == "tiny-voca-vi-v0.2.4"
    assert tts.resolve_voice("vi", "female").voice_id == "tinyvoca-0"
    assert tts.resolve_voice("en", "male").provider == "piper"
    # model nam ghi sai đường dẫn: báo lỗi để NarrationService chuyển sang Piper
    bad = TTSService(s.model_copy(update={"tinyvoca_model_male": str(tmp_path / "khong-co.onnx")}))
    with pytest.raises(TTSUnavailable):
        bad.resolve_voice("vi", "male")


def test_languages_reports_vi_ready_via_piper_fallback_when_tinyvoca_missing(settings, tmp_path):
    s = tiny_settings(settings, tmp_path, tinyvoca_model=tmp_path / "khong-co.onnx")
    assert TTSService(s).languages == {"vi": True, "en": True, "zh": True}
