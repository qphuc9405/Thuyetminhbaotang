"""precompute-audio: tạo trước đúng văn bản frontend gửi (manifest), ghi cùng runtime DB/cache với backend."""
from __future__ import annotations

import io
import json
import re
import wave

import httpx
import pytest
from pydantic import SecretStr

from app import offline
from app.services.narration_service import NarrationService
from app.services.tts_service import TTSService, Voice

MANIFEST_ITEMS = [
    {"key": "bridge/intro", "text": "Chú bộ đội kể: cầu Hiền Lương bắc qua sông Bến Hải [S1].", "language": "vi", "voice_id": "male"},
    {"key": "flag/intro", "text": "Nữ chiến sĩ kể về cột cờ Hiền Lương.", "language": "vi", "voice_id": "female"},
    {"key": "flag/intro-en", "text": "The flag tower at Hien Luong.", "language": "en", "voice_id": "female"},
    {"key": "bridge/dup", "text": "Chú bộ đội kể: cầu Hiền Lương bắc qua sông Bến Hải [S1].", "language": "vi", "voice_id": "male"},
    {"key": "union/zh", "text": "联合会馆。", "language": "zh", "voice_id": "female"},
]


@pytest.fixture
def run_settings(settings, tmp_path):
    return settings.model_copy(update={
        "tts_provider": "azure", "azure_speech_key": SecretStr("test-azure-key-123456"), "azure_speech_region": "southeastasia",
        "runtime_db_path": tmp_path / "runtime/state.db", "audio_cache_dir": str(tmp_path / "audio")})


@pytest.fixture
def manifest(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"items": MANIFEST_ITEMS}, ensure_ascii=False), encoding="utf-8")
    return path


def azure_tts(s, calls, status=200):
    def handler(req):
        body = req.content.decode()
        calls.append((re.search(r"voice name=\"([^\"]+)\"", body).group(1), re.search(r"<prosody[^>]*>(.*)</prosody>", body).group(1)))
        return httpx.Response(status, content=b"\xff\xf3mp3" if status == 200 else b"")
    return TTSService(s, transport=httpx.MockTransport(handler))


def test_precompute_from_manifest_then_server_reuses_cache(run_settings, manifest, capsys):
    calls = []
    tts = azure_tts(run_settings, calls)
    assert offline.precompute_audio(run_settings, ["vi", "en"], manifest, tts=tts) is True
    out = capsys.readouterr().out
    assert "vi: tạo 2, lấy cache 0" in out and "en: tạo 1, lấy cache 0" in out
    # Bản trùng bị gộp; zh bị lọc theo --languages; [S1] không bị đọc.
    assert sorted(calls) == sorted([("vi-VN-NamMinhNeural", "Chú bộ đội kể: cầu Hiền Lương bắc qua sông Bến Hải ."),
                                    ("vi-VN-HoaiMyNeural", "Nữ chiến sĩ kể về cột cờ Hiền Lương."),
                                    ("en-US-JennyNeural", "The flag tower at Hien Luong.")])
    assert offline.precompute_audio(run_settings, ["vi", "en"], manifest, tts=tts) is True
    assert "vi: tạo 0, lấy cache 2" in capsys.readouterr().out and len(calls) == 3

    # Backend thật (cùng runtime DB + thư mục cache) nhận đúng văn bản frontend gửi → lấy cache, không gọi Azure.
    from app.database.database import get_engine, runtime_sessions, runtime_url
    sessions = runtime_sessions(run_settings.runtime_db_path, get_engine(run_settings.database_url), runtime_url(run_settings))
    import asyncio
    with sessions() as db:
        result = asyncio.run(NarrationService(run_settings, tts).generate(db, MANIFEST_ITEMS[0]["text"], "vi", "male"))
    assert result["cached"] is True and result["provider"] == "azure" and len(calls) == 3


def test_precompute_counts_piper_fallback_as_failure(run_settings, manifest, capsys):
    class Stub:
        def resolve_voice(self, language, voice_id, provider=None):
            if provider == "piper":
                return Voice("piper", "piper-onnx", "vi_VN-vais1000-medium", "r1")
            return Voice("azure", "azure-speech", "vi-VN-NamMinhNeural", "fmt:rate+0%")

        async def synthesize(self, text, language, voice_id=None, *, voice=None, pcm=False):
            from app.core.exceptions import TTSUnavailable
            if voice.provider == "azure":
                raise TTSUnavailable("401", code="tts_auth_error")
            out = io.BytesIO()
            with wave.open(out, "wb") as w:
                w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 10)
            return out.getvalue()

    assert offline.precompute_audio(run_settings, ["vi"], manifest, tts=Stub()) is False
    captured = capsys.readouterr()
    assert "vi: tạo 0, lấy cache 0, chuyển sang giọng dự phòng 2, lỗi 0" in captured.out
    assert "vi/bridge/intro (male): azure lỗi, đã chuyển sang piper" in captured.err


def test_precompute_reports_errors(run_settings, tmp_path, capsys):
    path = tmp_path / "m.json"
    path.write_text(json.dumps({"items": [
        {"key": "long", "text": "a " * 4100, "language": "vi", "voice_id": "male"},
        {"key": "ok", "text": "Xin chào.", "language": "vi", "voice_id": "male"}]}), encoding="utf-8")
    no_key = run_settings.model_copy(update={"azure_speech_key": SecretStr("")})
    assert offline.precompute_audio(no_key, ["vi"], path, tts=azure_tts(no_key, [])) is False
    captured = capsys.readouterr()
    assert "vi: tạo 0, lấy cache 0, chuyển sang giọng dự phòng 0, lỗi 2" in captured.out
    assert "tts_voice_unavailable" in captured.err and "test-azure-key" not in captured.err + captured.out


def test_precompute_requires_cache_and_runtime_db(run_settings, manifest):
    with pytest.raises(ValueError, match="TTS_CACHE_ENABLED"):
        offline.precompute_audio(run_settings.model_copy(update={"tts_cache_enabled": False}), ["vi"], manifest)
    with pytest.raises(ValueError, match="RUNTIME_DB_PATH"):
        offline.precompute_audio(run_settings.model_copy(update={"runtime_db_path": None, "operations_database_url": None}),
                                 ["vi"], manifest,
                                 tts=azure_tts(run_settings, []))


@pytest.mark.parametrize("bad", [{"items": "x"}, {"items": [{"key": "a", "text": "b", "language": "fr", "voice_id": "male"}]},
                                 {"items": [{"key": "a", "text": "b", "language": "vi", "voice_id": "JBFqnCBsd6RMkjVDRZzb"}]}])
def test_manifest_validation(tmp_path, bad):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError):
        offline.load_manifest(path, ["vi"])


def test_dump_api_data_matches_frontend_endpoints(run_settings, tmp_path):
    from pydantic import SecretStr
    # Địa chỉ PostgreSQL không tồn tại: dump vẫn chạy vì chỉ dùng SQLite tạm, không mở CSDL nghiệp vụ.
    s = run_settings.model_copy(update={"require_ticket_access": True,
                                        "operations_database_url": SecretStr("postgresql+psycopg://x:y@127.0.0.1:1/none")})
    out = tmp_path / "api.json"
    offline.dump_api_data(s, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data["zones"]) == {"bridge", "flag", "museum", "monument", "union", "donbienphong"}
    assert data["zones"]["bridge"]["zone_id"] == "bridge" and data["anecdotes"]["items"]
    assert not run_settings.runtime_db_path.exists()  # không tạo runtime DB thật khi chỉ đọc dữ liệu


def test_build_manifest_runs_frontend_script(tmp_path, monkeypatch):
    frontend = tmp_path / "frontend"
    with pytest.raises(FileNotFoundError):
        offline.build_manifest(tmp_path / "api.json", tmp_path / "m.json", frontend)
    (frontend / "scripts").mkdir(parents=True)
    (frontend / "scripts/narrationManifest.ts").write_text("")
    (frontend / "node_modules/.bin").mkdir(parents=True)
    (frontend / "node_modules/.bin/vite-node").write_text("")
    seen = {}

    def run(command, cwd, check):
        seen.update(command=command, cwd=cwd, check=check)
    monkeypatch.setattr(offline.subprocess, "run", run)
    offline.build_manifest(tmp_path / "api.json", tmp_path / "m.json", frontend)
    assert seen == {"command": [str(frontend / "node_modules/.bin/vite-node"), "scripts/narrationManifest.ts",
                                str(tmp_path / "api.json"), str(tmp_path / "m.json")], "cwd": frontend, "check": True}


def test_cli_with_manifest(run_settings, manifest, monkeypatch):
    calls = []
    monkeypatch.setattr(offline, "settings", lambda: run_settings)
    monkeypatch.setattr(offline, "TTSService", lambda s: azure_tts(s, calls))
    monkeypatch.setattr("sys.argv", ["offline", "precompute-audio", "--manifest", str(manifest), "--languages", "en"])
    assert offline.main() == 0 and calls == [("en-US-JennyNeural", "The flag tower at Hien Luong.")]
