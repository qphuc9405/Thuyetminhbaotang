"""Kiểm tra Ollama Cloud: số dư, model, một câu trả lời và một lần gọi tool. Tốn chưa tới 0,001 USD.

    cd museum-guide/backend && ../../.venv/bin/python ../scripts/check_ollama_cloud.py
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import Settings  # noqa: E402
from app.core.exceptions import AppError  # noqa: E402
from app.services.llm_service import LLMService  # noqa: E402


async def main() -> int:
    s = Settings()
    if s.llm_provider != "ollama_cloud":
        print(f"LLM_PROVIDER đang là {s.llm_provider!r}; đổi thành ollama_cloud trong museum-guide/backend/.env.")
        return 1
    key = s.ollama_api_key.get_secret_value()
    if not key:
        print("Chưa có OLLAMA_API_KEY trong museum-guide/backend/.env.")
        return 1
    if s.llm_gpu_host.strip():
        print("Lưu ý: LLM_GPU_HOST còn giá trị nên máy GPU được gọi trước. Để trống nếu máy đã hết hạn.")
    root = s.ollama_cloud_base_url.rstrip("/").removesuffix("/v1")
    async with httpx.AsyncClient(timeout=20, headers={"Authorization": f"Bearer {key}"}) as c:
        try:
            r = await c.get(root + "/api/balance")
            print("Số dư:", json.dumps(r.json(), ensure_ascii=False) if r.status_code == 200 else f"không đọc được (mã {r.status_code})")
            r = await c.get(root + "/api/tags")
            names = {m["name"] for m in r.json().get("models", [])} if r.status_code == 200 else set()
            if names:
                print("Model", s.ollama_cloud_model, "có trong danh sách" if s.ollama_cloud_model in names else f"KHÔNG có. Danh sách: {sorted(names)}")
        except (httpx.HTTPError, ValueError) as e:
            print("Không kết nối được ollama.com:", type(e).__name__)
            return 1
    # Chỉ thử Ollama Cloud, không cho nhảy sang nguồn dự phòng.
    llm = LLMService(s.model_copy(update={"llm_cloud_failover": False, "llm_gpu_host": "", "llm_local_fallback_model": ""}))
    try:
        res = await llm.chat([{"role": "user", "content": 'Cầu Hiền Lương bắc qua sông nào? Trả về JSON {"answer": "..."}'}],
                             max_tokens=200, reasoning_effort="low")
        print(f"Trả lời ({res.elapsed_ms} ms, {res.usage}):", res.content)
        tool = {"type": "function", "function": {"name": "tim_tu_lieu", "description": "Tìm tư liệu trong kho bảo tàng",
                "parameters": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]}}}
        res = await llm.chat_with_tools([{"role": "user", "content": "Dùng công cụ để tìm tư liệu về cột cờ Hiền Lương."}], [tool], timeout_s=30)
        calls = (res.message or {}).get("tool_calls") or []
        print("Gọi tool:", "được" if calls else "model không gọi tool (agent có thể kém hơn)")
    except AppError as e:
        print("LỖI:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
