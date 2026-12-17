"""Handover preparation must reuse bundled models and download missing voices only."""
from types import SimpleNamespace
from unittest.mock import Mock

from app.offline import setup_models


def test_setup_reuses_bundled_models_without_downloads(tmp_path, monkeypatch):
    import huggingface_hub
    import app.offline as offline
    download = Mock()
    run = Mock()
    monkeypatch.setattr(huggingface_hub, 'hf_hub_download', download)
    monkeypatch.setattr(offline.subprocess, 'run', run)
    voice_dir = tmp_path / 'voices'
    voice_dir.mkdir()
    for suffix in ('.onnx', '.onnx.json'):
        (voice_dir / ('voice' + suffix)).write_text('fixture')
    embedding = tmp_path / 'e5'
    (embedding / 'onnx').mkdir(parents=True)
    for name in ('tokenizer.json', 'onnx/model.onnx'):
        (embedding / name).write_text('fixture')
    s = SimpleNamespace(offline_mode=False, llm_provider='groq', tts_voice_vi='voice',
                        tts_voice_en='voice', tts_voice_zh='voice', tts_voice_dir=voice_dir,
                        embedding_path=embedding, embedding_model='intfloat/multilingual-e5-small')
    setup_models(s, False)
    download.assert_not_called()
    run.assert_not_called()
    (voice_dir / 'voice.onnx.json').unlink()
    (embedding / 'onnx/model.onnx').unlink()
    setup_models(s, False)
    assert run.call_count == 1
    assert run.call_args.args[0][-1] == 'voice'
    assert download.call_count == 1
    assert download.call_args.args[1] == 'onnx/model.onnx'
