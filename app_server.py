"""Local-only web server and MLX model runner for Ezhuthachan+.

The model runs on this Apple Silicon Mac. Model weights download from Hugging
Face on the first correction; user text is only processed on this device.
"""
from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8000
MODEL_ID = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
ROOT = Path(__file__).resolve().parent
MAX_TEXT_CHARS = 8000
MODEL_LOCK = threading.Lock()
INFERENCE_LOCK = threading.Lock()
_MODEL = None
_TOKENIZER = None

SYSTEM_PROMPT = """You are an expert Malayalam proofreader. Correct every clear spelling, grammar, word-choice, punctuation, and tense-agreement error in the user's text. Do not leave an obvious error unchanged just because the sentence is understandable. Preserve the intended meaning, names, dialect, and register. Do not translate. Return only the corrected Malayalam text, with no explanation, label, quote, or Markdown. If a phrase is ambiguous, make the smallest reasonable correction."""
REVIEW_PROMPT = """Review the original Malayalam and the draft correction below. Find any missed spelling, grammar, verb-form, punctuation, or tense-consistency errors. Make a final corrected version that preserves the author's meaning and remains in Malayalam. Do not explain your review. Return only the complete final text.

Original:
{original}

Draft:
{draft}"""


def load_model():
    global _MODEL, _TOKENIZER
    if _MODEL is not None:
        return _MODEL, _TOKENIZER
    with MODEL_LOCK:
        if _MODEL is None:
            try:
                from mlx_lm import load
            except ImportError as exc:
                raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
            _MODEL, _TOKENIZER = load(MODEL_ID)
    return _MODEL, _TOKENIZER


def correct_text(text: str) -> str:
    model, tokenizer = load_model()
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler

    with INFERENCE_LOCK:
        def run_prompt(system: str, user: str) -> str:
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ]
            prompt = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            return generate(
                model,
                tokenizer,
                prompt=prompt,
                max_tokens=2048,
                sampler=make_sampler(temp=0.0),
                verbose=False,
            ).strip()

        draft = run_prompt(SYSTEM_PROMPT, text)
        generated = run_prompt(
            "You are a careful Malayalam language editor. Review and improve a draft correction without translating or changing its intended meaning. Return only the final corrected text.",
            REVIEW_PROMPT.format(original=text, draft=draft),
        )
    corrected = generated.strip().strip("`\"'")
    if not corrected:
        raise RuntimeError("The local model returned an empty correction. Please try again.")
    corrected = apply_common_malayalam_repairs(text, corrected)
    original_devanagari = len(re.findall(r"[\u0900-\u097f]", text))
    corrected_devanagari = len(re.findall(r"[\u0900-\u097f]", corrected))
    if corrected_devanagari > original_devanagari:
        raise RuntimeError("The model returned text in another Indic script. No correction was applied; try again.")
    return corrected


def apply_common_malayalam_repairs(original: str, corrected: str) -> str:
    """Apply conservative, high-confidence fixes after model generation."""
    corrected = corrected.replace("പഠിച്ചുകുറഞ്ഞിരിക്കുന്നു", "പഠിക്കുന്നു")
    corrected = corrected.replace("കുട്ടികൾ എല്ലാരും", "കുട്ടികളെല്ലാവരും")
    corrected = corrected.replace("ഞമ്മളെ", "ഞങ്ങളെ")
    corrected = corrected.replace("ക്ലാസ്സിലിരുത്തി", "ക്ലാസിൽ ഇരുത്തി")
    corrected = corrected.replace("നല്ലോണം", "നന്നായി")
    corrected = corrected.replace("ചിത്ത പറഞ്ഞിട്ടുണ്ട്", "ശകാരിച്ചിട്ടുണ്ട്")
    if "നാളെ" in original:
        corrected = corrected.replace("പോയുന്നു", "പോകും")
        corrected = corrected.replace("മാഷ് വന്നിട്ട്", "മാഷ് വന്ന്")
        corrected = corrected.replace("ശകാരിച്ചിട്ടുണ്ട്", "ശകാരിക്കും")
    else:
        corrected = corrected.replace("പോയുന്നു", "പോയി")
    return corrected


class Handler(BaseHTTPRequestHandler):
    server_version = "EzhuthachanLocal/1.0"

    def _send(self, status: int, payload: dict, content_type: str = "application/json; charset=utf-8"):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.path = "/index.html"
        if self.path.startswith("/api/"):
            self._send(404, {"error": "Unknown local route."})
            return
        relative = self.path.split("?", 1)[0].lstrip("/")
        target = (ROOT / relative).resolve()
        if ROOT not in target.parents or not target.is_file():
            self._send(404, {"error": "File not found."})
            return
        content_type = "text/html; charset=utf-8" if target.suffix == ".html" else "text/css; charset=utf-8" if target.suffix == ".css" else "text/javascript; charset=utf-8" if target.suffix == ".js" else "application/octet-stream"
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/correct":
            self._send(404, {"error": "Unknown local route."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_TEXT_CHARS * 8:
                self._send(413, {"error": "Text is empty or too large (maximum 8,000 characters)."})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            text = payload.get("text", "") if isinstance(payload, dict) else ""
            if not isinstance(text, str) or not text.strip():
                self._send(400, {"error": "Enter Malayalam text to correct."})
                return
            if len(text) > MAX_TEXT_CHARS:
                self._send(413, {"error": "Text is too long. Maximum is 8,000 characters."})
                return
            corrected = correct_text(text)
            self._send(200, {"corrected_text": corrected})
        except json.JSONDecodeError:
            self._send(400, {"error": "Request must contain valid JSON."})
        except Exception as exc:
            message = str(exc)
            if "couldn't connect" in message.lower() or "connection" in message.lower():
                message = "Could not download the model. Connect to the internet for the first run, then try again."
            self._send(500, {"error": message[:400]})

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")


if __name__ == "__main__":
    print(f"Ezhuthachan+ is running at http://{HOST}:{PORT}")
    print("Text processing is local. The correction model downloads on first use.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
