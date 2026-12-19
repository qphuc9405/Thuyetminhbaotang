"""TTS-01..TTS-10 (mock ElevenLabs): chia đoạn, cache, lỗi/quota không làm chatbot chết."""
import pytest

from app.services.narration_service import clean_for_speech, split_for_tts
from tests.conftest import llm_json


def gen(client, text, lang="vi", **kw):
    return client.post("/api/narration/generate", json={"text": text, "language": lang, **kw})


@pytest.mark.parametrize("lang", ["vi", "en", "zh"])
def test_tts01_03_languages(client, lang):
    r = gen(client, f"Văn bản thử {lang}.", lang)
    assert r.status_code == 200 and r.json()["status"] == "ready"
    call = client.fake.tts_calls[-1]
    assert call["body"]["model_id"] == "eleven_flash_v2_5" and call["body"]["language_code"] == lang
    assert call["headers"]["xi-api-key"] == "test-eleven-key-123456" and "mp3" in call["url"]
    a = client.get(r.json()["audio_url"])
    assert a.status_code == 200 and a.headers["content-type"] == "audio/mpeg" and a.content.startswith(b"ID3")


def test_tts04_long_text_split():
    text = " ".join(f"Câu số {i} nói về cột cờ Hiền Lương và cây cầu hai màu." for i in range(60))
    segs = split_for_tts(text, 900)
    assert len(segs) > 1 and all(len(s) <= 900 for s in segs) and " ".join(segs).replace("  ", " ") == " ".join(text.split())
    long_one = "a " * 1500
    assert all(len(s) <= 900 for s in split_for_tts(long_one, 900))


def test_tts04_endpoint_segments(client):
    import io
    import wave

    text = " ".join(f"Câu số {i} nói về cột cờ Hiền Lương." for i in range(80))
    j = gen(client, text).json()
    assert j["segments"] == len(client.fake.tts_calls) and j["segments"] > 1
    audio = client.get(j["audio_url"])
    assert audio.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(audio.content)) as wav:
        assert wav.getframerate() == 24000 and wav.getnframes() == j["segments"] * 120


def test_tts05_cache(client):
    a = gen(client, "Nội dung giống hệt để kiểm tra cache.").json()
    n = len(client.fake.tts_calls)
    b = gen(client, "Nội dung giống hệt để kiểm tra cache.").json()
    assert a["audio_id"] == b["audio_id"] and b["cached"] is True and len(client.fake.tts_calls) == n
    c = gen(client, "Nội dung giống hệt để kiểm tra cache.", "en").json()
    assert c["audio_id"] != a["audio_id"]


def test_tts_citation_markers_not_spoken(client):
    assert clean_for_speech("Cột cờ cao 12 m [S1][S2]. Xem [I1].") == "Cột cờ cao 12 m . Xem ."


def test_tts06_api_error_message(client):
    client.fake.tts_status = 500
    r = gen(client, "Văn bản lỗi riêng biệt 500.")
    assert r.status_code == 503 and r.json()["error"]["code"] == "tts_failed"


def test_tts07_quota_chatbot_still_works(client):
    client.fake.tts_status = 401
    r = gen(client, "Văn bản hết quota riêng biệt.")
    assert r.status_code == 503 and r.json()["error"]["code"] == "tts_quota_exceeded"
    client.fake.llm_script.append(llm_json("Cột cờ cao 12 m [S1]."))
    c = client.post("/api/chat", json={"message": "Ngày 8-10-1954 phía Bắc dựng cột cờ đầu tiên cao bao nhiêu mét?", "language": "vi"})
    assert c.status_code == 200 and c.json()["mode"] == "llm"


def test_api10_tts_key_missing(settings, fake):
    from fastapi.testclient import TestClient
    from pydantic import SecretStr
    from app.main import create_app
    s = settings.model_copy(update={"elevenlabs_api_key": SecretStr("")})
    with TestClient(create_app(s)) as c:
        r = c.post("/api/narration/generate", json={"text": "Xin chào", "language": "vi"})
        assert r.status_code == 503 and r.json()["error"]["code"] == "elevenlabs_key_missing"
        assert c.get("/api/health").json()["tts"]["configured"] is False


def test_audio_id_validation(client):
    assert client.get("/api/narration/..%2f..%2fetc%2fpasswd").status_code in (404, 422)
    assert client.get("/api/narration/" + "a" * 40).status_code == 404
    assert client.get("/api/narration/not-hex").status_code == 404


def test_language_code_fallback_on_422(client):
    calls = {"n": 0}
    import httpx
    def h(req):
        calls["n"] += 1
        import json
        if "language_code" in json.loads(req.content):
            return httpx.Response(422, json={"detail": "bad"})
        return httpx.Response(200, content=b"ID3OK")
    from app.services.tts_service import TTSService
    import asyncio
    t = TTSService(client.app.state.settings, transport=httpx.MockTransport(h))
    assert asyncio.run(t.synthesize("x", "vi")) == b"ID3OK" and calls["n"] == 2


def test_offline_never_calls_elevenlabs(settings):
    import httpx
    from app.core.exceptions import ConfigError
    from app.services.tts_service import TTSService

    provider = TTSService(settings.model_copy(update={"offline_mode": True}),
                          transport=httpx.MockTransport(lambda _: pytest.fail("Gọi Cloud")))
    with pytest.raises(ConfigError, match="offline"):
        provider.resolve_voice("vi", None)


def test_kokoro_language_and_loopback(settings):
    import asyncio
    import httpx
    from app.core.exceptions import TTSUnavailable
    from app.services.tts_service import TTSService

    def handler(req):
        assert req.url.host == "127.0.0.1" and req.url.path == "/v1/audio/speech"
        assert b"zf_xiaobei" in req.content and b'"response_format":"wav"' in req.content
        return httpx.Response(200, content=b"test")
    tts = TTSService(settings.model_copy(update={"offline_mode": True, "tts_provider": "kokoro"}),
                     transport=httpx.MockTransport(handler))
    assert asyncio.run(tts.synthesize("你好", "zh")) == b"test"
    with pytest.raises(TTSUnavailable):
        tts.resolve_voice("zh", "af_sarah")


def test_voice_follows_narrator_gender(settings):
    """Chú bộ đội gửi "male", nữ chiến sĩ gửi "female"; voice_id ElevenLabs cũ vẫn hiểu đúng giới tính."""
    from app.services.tts_service import ELEVEN_FEMALE, ELEVEN_MALE, TTSService

    edge = TTSService(settings.model_copy(update={"tts_provider": "edge"}))
    assert edge.resolve_voice("vi", "male").voice_id == "vi-VN-NamMinhNeural"
    assert edge.resolve_voice("vi", ELEVEN_MALE).voice_id == "vi-VN-NamMinhNeural"
    assert edge.resolve_voice("vi", "female").voice_id == "vi-VN-HoaiMyNeural"
    assert edge.resolve_voice("en", "male").voice_id == "en-US-GuyNeural"
    assert edge.resolve_voice("zh", "male").voice_id == "zh-CN-YunxiNeural"
    assert edge.resolve_voice("zh", None).voice_id == "zh-CN-XiaoxiaoNeural"
    assert edge.resolve_voice("vi", ELEVEN_FEMALE).provider == "edge"
    eleven = TTSService(settings)
    assert eleven.resolve_voice("vi", "male").voice_id == ELEVEN_MALE
    assert eleven.resolve_voice("vi", "female").voice_id == ELEVEN_FEMALE


def test_edge_offline_uses_piper(settings, tmp_path):
    from app.services.tts_service import TTSService

    voices = tmp_path / "piper"
    voices.mkdir()
    for suffix in (".onnx", ".onnx.json"):
        (voices / f"vi_VN-vais1000-medium{suffix}").write_bytes(b"x")
    tts = TTSService(settings.model_copy(update={"tts_provider": "edge", "offline_mode": True, "tts_voice_dir": voices}))
    voice = tts.resolve_voice("vi", "male")
    assert voice.provider == "piper" and voice.voice_id == "vi_VN-vais1000-medium"


def test_edge_failure_falls_back_to_piper(client, monkeypatch):
    """Edge chập chờn (đóng kết nối 1006): thử lại rồi vẫn phát được bằng Piper thay vì báo lỗi."""
    import io
    import wave
    from app.core.exceptions import TTSUnavailable
    from app.services.tts_service import Voice

    tts = client.app.state.tts
    monkeypatch.setattr(tts.s, "tts_provider", "edge")
    calls = []

    def resolve(language, voice_id, provider=None):
        calls.append((provider, voice_id))
        if provider == "piper":
            return Voice("piper", "piper-onnx", "vi_VN-vais1000-medium", "r1")
        return Voice("edge", "edge-tts", "vi-VN-NamMinhNeural", "rate+0%")

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        if voice.provider == "edge":
            raise TTSUnavailable("down", code="tts_network_error")
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 50)
        return out.getvalue()

    monkeypatch.setattr(tts, "resolve_voice", resolve)
    monkeypatch.setattr(tts, "synthesize", synthesize)
    r = gen(client, "Chú bộ đội kể chuyện cầu Hiền Lương.", voice_id="male")
    assert r.status_code == 200 and r.json()["provider"] == "piper"
    assert calls == [(None, "male"), ("piper", "male")]


def test_edge_retries_then_cools_down(settings, monkeypatch):
    import asyncio
    import edge_tts
    from app.core.exceptions import TTSUnavailable
    from app.services.tts_service import TTSService

    attempts = []

    class Flaky:
        def __init__(self, text, voice, rate):
            attempts.append(voice)

        async def stream(self):
            if len(attempts) == 1:
                raise ConnectionError("1006")
            yield {"type": "audio", "data": b"\xff\xf3mp3"}

    monkeypatch.setattr(edge_tts, "Communicate", Flaky)
    tts = TTSService(settings.model_copy(update={"tts_provider": "edge"}))
    voice = tts.resolve_voice("vi", "male")
    assert asyncio.run(tts.synthesize("Xin chào", "vi", voice=voice)) == b"\xff\xf3mp3" and len(attempts) == 2

    class Down(Flaky):
        async def stream(self):
            raise ConnectionError("1006")
            yield {}

    monkeypatch.setattr(edge_tts, "Communicate", Down)
    attempts.clear()
    with pytest.raises(TTSUnavailable):
        asyncio.run(tts.synthesize("Câu khác", "vi", voice=voice))
    n = len(attempts)
    with pytest.raises(TTSUnavailable):  # trong thời gian nghỉ: không gọi mạng, Narration chuyển sang Piper ngay
        asyncio.run(tts.synthesize("Câu nữa", "vi", voice=voice))
    assert n == settings.edge_retries and len(attempts) == n


def test_edge_long_text_is_split_and_joined_in_order(client, monkeypatch):
    """Đo 14/12: Edge chậm, bài thuyết minh dài một lượt quá hạn chờ rồi rơi sang Piper (giọng nữ) dù nhân vật nam.
    Bài dài được chia đoạn, gọi song song và nối MP3 đúng thứ tự, vẫn là giọng nam của Edge."""
    import asyncio
    from app.services.tts_service import Voice

    tts = client.app.state.tts
    monkeypatch.setattr(tts.s, "tts_provider", "edge")
    monkeypatch.setattr(tts.s, "edge_chunk_chars", 80)
    monkeypatch.setattr(tts, "resolve_voice",
                        lambda language, voice_id, provider=None: Voice("edge", "edge-tts", "vi-VN-NamMinhNeural", "rate+0%"))
    seen, active, peak = [], 0, 0

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        nonlocal active, peak
        active += 1; peak = max(peak, active)
        seen.append(text)
        # conftest thay asyncio.sleep bằng no-op; chờ thật bằng future để các đoạn chạy chồng nhau, đoạn sau có thể xong trước.
        done = asyncio.get_running_loop().create_future()
        asyncio.get_running_loop().call_later(0.01 * (5 - len(seen) % 5), done.set_result, None)
        await done
        active -= 1
        return b"\xff\xf3" + text.encode()

    monkeypatch.setattr(tts, "synthesize", synthesize)
    text = " ".join(f"Câu thứ {i} kể về cầu Hiền Lương bắc qua sông Bến Hải." for i in range(8))
    r = gen(client, text, voice_id="male")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["provider"] == "edge" and body["voice_id"] == "vi-VN-NamMinhNeural" and body["segments"] >= 4
    audio = client.get(body["audio_url"]).content
    assert peak > 1, (peak, seen)
    assert [int(n) for n in __import__("re").findall(r"Câu thứ (\d+)", audio.decode(errors="ignore"))] == list(range(8))


# --- Azure AI Speech (REST chính thức) -------------------------------------------------------------

AZURE_MP3 = b"\xff\xf3azure"


def azure_settings(settings, **extra):
    from pydantic import SecretStr
    return settings.model_copy(update={"tts_provider": "azure", "azure_speech_key": SecretStr("test-azure-key-123456"),
                                       "azure_speech_region": "southeastasia", **extra})


def test_azure_ssml_headers_and_voice_by_gender(settings):
    import asyncio
    import httpx
    from app.services.tts_service import TTSService

    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(200, content=AZURE_MP3)

    tts = TTSService(azure_settings(settings), transport=httpx.MockTransport(handler))
    male = tts.resolve_voice("vi", "male")
    assert (male.provider, male.model, male.voice_id) == ("azure", "azure-speech", "vi-VN-NamMinhNeural")
    assert tts.resolve_voice("vi", "female").voice_id == "vi-VN-HoaiMyNeural"
    assert tts.resolve_voice("zh", "male").voice_id == "zh-CN-YunxiNeural"
    assert tts.resolve_voice("en", None).voice_id == "en-US-JennyNeural"
    assert asyncio.run(tts.synthesize("Cầu <Hiền Lương> & 'sông' Bến Hải", "vi", "male")) == AZURE_MP3
    req = seen[0]
    assert str(req.url) == "https://southeastasia.tts.speech.microsoft.com/cognitiveservices/v1" and req.method == "POST"
    assert req.headers["Ocp-Apim-Subscription-Key"] == "test-azure-key-123456"
    assert req.headers["Content-Type"] == "application/ssml+xml"
    assert req.headers["X-Microsoft-OutputFormat"] == "audio-24khz-48kbitrate-mono-mp3"
    assert req.headers["User-Agent"] == "museum-guide"
    body = req.content.decode()
    assert "xml:lang=\"vi-VN\"" in body and "name=\"vi-VN-NamMinhNeural\"" in body and "rate=\"+0%\"" in body
    # Văn bản được thoát XML: không chèn được thẻ SSML từ nội dung.
    assert "Cầu &lt;Hiền Lương&gt; &amp; 'sông' Bến Hải" in body and "<Hiền" not in body
    import xml.etree.ElementTree as ET
    assert ET.fromstring(body).itertext().__next__() == "Cầu <Hiền Lương> & 'sông' Bến Hải"


def test_azure_config_missing_and_offline(settings):
    from pydantic import SecretStr
    from app.core.exceptions import ConfigError
    from app.services.tts_service import TTSService

    no_key = TTSService(azure_settings(settings, azure_speech_key=SecretStr("")))
    with pytest.raises(ConfigError) as err:
        no_key.resolve_voice("vi", "male")
    assert err.value.code == "tts_voice_unavailable" and no_key.languages == {"vi": False, "en": False, "zh": False}
    bad_region = TTSService(azure_settings(settings, azure_speech_region="evil.example.com/x"))
    with pytest.raises(ConfigError):
        bad_region.resolve_voice("vi", "male")
    with pytest.raises(ConfigError):
        TTSService(azure_settings(settings, azure_output_format="riff-24khz-16bit-mono-pcm")).resolve_voice("vi", None)
    assert TTSService(azure_settings(settings)).available()


def test_azure_offline_uses_piper(settings, tmp_path):
    from app.services.tts_service import TTSService

    voices = tmp_path / "piper"
    voices.mkdir()
    for suffix in (".onnx", ".onnx.json"):
        (voices / f"vi_VN-vais1000-medium{suffix}").write_bytes(b"x")
    tts = TTSService(azure_settings(settings, offline_mode=True, tts_voice_dir=voices))
    assert tts.resolve_voice("vi", "male").provider == "piper"


def test_azure_retries_429_then_succeeds(settings, monkeypatch):
    import asyncio
    import httpx
    from app.services import tts_service

    waits, calls = [], []

    async def fake_sleep(delay):
        waits.append(delay)
    monkeypatch.setattr(tts_service.asyncio, "sleep", fake_sleep)

    def handler(req):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        if len(calls) == 2:
            return httpx.Response(503)
        return httpx.Response(200, content=b"ID3azure")
    tts = tts_service.TTSService(azure_settings(settings), transport=httpx.MockTransport(handler))
    assert asyncio.run(tts.synthesize("Xin chào", "vi", "male")) == b"ID3azure"
    assert len(calls) == 3 and waits[0] == 2.0


def test_azure_errors(settings, monkeypatch):
    import asyncio
    import httpx
    from app.core.exceptions import TTSUnavailable
    from app.services import tts_service

    async def fake_sleep(_):
        return None
    monkeypatch.setattr(tts_service.asyncio, "sleep", fake_sleep)

    def run(handler):
        tts = tts_service.TTSService(azure_settings(settings), transport=httpx.MockTransport(handler))
        with pytest.raises(TTSUnavailable) as err:
            asyncio.run(tts.synthesize("Xin chào", "vi", "female"))
        return err.value.code

    calls = []

    def unauthorized(req):
        calls.append(1)
        return httpx.Response(401)
    assert run(unauthorized) == "tts_auth_error" and len(calls) == 1  # khoá sai: không thử lại
    assert run(lambda req: httpx.Response(429)) == "tts_quota_exceeded"
    calls.clear()

    def long_wait(req):
        calls.append(1)
        return httpx.Response(429, headers={"Retry-After": "60"})
    assert run(long_wait) == "tts_quota_exceeded" and len(calls) == 1
    assert run(lambda req: httpx.Response(200, content=b"<html>not audio</html>")) == "tts_invalid_audio"

    def down(req):
        raise httpx.ConnectError("down")
    assert run(down) == "tts_network_error"


def test_azure_failure_falls_back_to_piper(client, monkeypatch):
    """Azure 401 (khoá sai) → Narration vẫn phát được bằng Piper cục bộ."""
    import io
    import wave
    import httpx
    from app.services.tts_service import TTSService, Voice

    s = azure_settings(client.app.state.settings)
    tts = TTSService(s, transport=httpx.MockTransport(lambda req: httpx.Response(401)))
    real_resolve = tts.resolve_voice

    def resolve(language, voice_id, provider=None):
        if provider == "piper":
            return Voice("piper", "piper-onnx", "vi_VN-vais1000-medium", "r1")
        return real_resolve(language, voice_id, provider)

    real_synth = tts.synthesize

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        if voice.provider == "azure":
            return await real_synth(text, language, voice_id, voice=voice, pcm=pcm)
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 50)
        return out.getvalue()

    monkeypatch.setattr(tts, "resolve_voice", resolve)
    monkeypatch.setattr(tts, "synthesize", synthesize)
    client.app.state.narration.tts = tts
    r = gen(client, "Chú bộ đội kể chuyện cầu Hiền Lương, bản Azure.", voice_id="male")
    assert r.status_code == 200 and r.json()["provider"] == "piper"


def test_azure_long_text_split_parallel_and_joined(client, monkeypatch):
    import asyncio
    import re
    import httpx
    from app.services.tts_service import TTSService

    monkeypatch.setattr(client.app.state.settings, "azure_chunk_chars", 80)
    active = peak = 0
    bodies = []

    async def handler(req):
        nonlocal active, peak
        active += 1; peak = max(peak, active)
        text = re.search(r"<prosody[^>]*>(.*)</prosody>", req.content.decode()).group(1)
        bodies.append(text)
        done = asyncio.get_running_loop().create_future()
        asyncio.get_running_loop().call_later(0.01 * (5 - len(bodies) % 5), done.set_result, None)
        await done
        active -= 1
        # Mỗi đoạn có thẻ ID3 riêng; khi nối chỉ giữ thẻ của đoạn đầu.
        return httpx.Response(200, content=b"ID3\x04\x00\x00\x00\x00\x00\x02xx" + b"\xff\xf3" + text.encode())

    s = azure_settings(client.app.state.settings)
    client.app.state.narration.tts = TTSService(s, transport=httpx.MockTransport(handler))
    text = " ".join(f"Câu thứ {i} kể về cầu Hiền Lương bắc qua sông Bến Hải." for i in range(8))
    r = gen(client, text, voice_id="male")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["provider"] == "azure" and body["voice_id"] == "vi-VN-NamMinhNeural" and body["segments"] >= 4
    audio = client.get(body["audio_url"]).content
    assert audio.startswith(b"ID3") and audio.count(b"ID3") == 1 and peak == 2
    assert [int(n) for n in re.findall(r"Câu thứ (\d+)", audio.decode(errors="ignore"))] == list(range(8))
    again = gen(client, text, voice_id="male").json()
    assert again["cached"] is True and again["audio_id"] == body["audio_id"]


def test_health_reports_azure(settings):
    from fastapi.testclient import TestClient
    from app.main import create_app

    with TestClient(create_app(azure_settings(settings))) as c:
        tts = c.get("/api/health").json()["tts"]
    assert tts["provider"] == "azure" and tts["model"] == "azure-speech" and tts["configured"] is True


def test_narration_reads_unit_symbols_as_words(client, monkeypatch):
    """Văn bản gửi tới giọng đọc tiếng Việt đã đổi m, m², % thành chữ; tiếng Anh giữ nguyên."""
    import io
    import wave
    from app.services.tts_service import Voice

    tts = client.app.state.tts
    spoken = []
    monkeypatch.setattr(tts, "resolve_voice", lambda language, voice_id, provider=None: Voice("piper", "piper-onnx", "vi_VN-test", "r-units"))

    async def synthesize(text, language, voice_id=None, *, voice=None, pcm=False):
        spoken.append(text)
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed")); w.writeframes(b"\0\0" * 50)
        return out.getvalue()

    monkeypatch.setattr(tts, "synthesize", synthesize)
    assert gen(client, "Cột cờ cao 32 m, lá cờ rộng 108 m², chiếm 19,5%.").status_code == 200
    assert " ".join(spoken) == "Cột cờ cao 32 mét, lá cờ rộng 108 mét vuông, chiếm 19,5 phần trăm."
    spoken.clear()
    assert gen(client, "The flagpole is 32 m tall.", lang="en").status_code == 200
    assert " ".join(spoken) == "The flagpole is 32 m tall."
