"""Thin Gemini wrapper: JSON output, bounded retry/backoff, on-disk cache (resumable), usage/latency logging.
Failures raise; nothing is ever replaced by dummy output and failures are never cached.
CLI: python -m src.llm_client --list | --check"""
import hashlib, json, re, time, argparse
from datetime import datetime, timezone
from pathlib import Path
import config


class LLMError(RuntimeError):
    pass


def parse_json(text: str) -> dict:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        raise LLMError(f"invalid JSON: {e}") from e
    if not isinstance(obj, dict):
        raise LLMError("JSON root is not an object")
    return obj


def _gen_config(temperature, seed, timeout_s, thinking_budget=None):
    from google.genai import types
    kw = dict(temperature=temperature, seed=seed, response_mime_type="application/json",
              http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
    if thinking_budget is not None:
        kw["thinking_config"] = types.ThinkingConfig(thinking_budget=thinking_budget)
    return types.GenerateContentConfig(**kw)


def _gemini_backend(model: str, api_key: str, temperature: float, seed: int, timeout_s: int):
    from google import genai
    client = genai.Client(api_key=api_key)
    cfg = _gen_config(temperature, seed, timeout_s, config.THINKING_BUDGET)

    def call(prompt: str) -> dict:
        r = client.models.generate_content(model=model, contents=prompt, config=cfg)
        u = getattr(r, "usage_metadata", None)
        return {"text": r.text, "prompt_tokens": getattr(u, "prompt_token_count", None),
                "output_tokens": getattr(u, "candidates_token_count", None),
                "thought_tokens": getattr(u, "thoughts_token_count", None)}
    return call


class LLMClient:
    def __init__(self, model: str = "", api_key: str = "", cache_dir: Path | None = None, backend=None,
                 prompt_version: str = config.PROMPT_VERSION, temperature: float = config.TEMPERATURE,
                 max_retries: int = config.MAX_RETRIES, sleep=time.sleep, purpose="unspecified", logs=None):
        """backend: optional callable(prompt)->{'text',...}; only for explicit mock tests."""
        self.model, self.pv, self.temp = model or config.GEN_MODEL, prompt_version, temperature
        self.max_retries, self.sleep = max_retries, sleep
        self.cache_dir = Path(cache_dir or config.CACHE)
        self.is_mock = backend is not None
        self.purpose = purpose
        self.logs = Path(logs or (self.cache_dir / "mock_logs" if self.is_mock else config.LOGS))
        if backend is not None:
            self.cache_dir = self.cache_dir / "explicit_mock"
        self.calls, self._last_call = 0, 0.0  # real backend invocations (for cache tests / cost tracking)
        self._secrets = [x for x in (api_key, config.API_KEY) if x]
        if backend is None:
            if not self.model:
                raise LLMError("model not set: export GEMINI_MODEL / EVAL_MODEL (check with --list)")
            key = api_key or config.API_KEY
            if not key:
                raise LLMError("GEMINI_API_KEY not set")
            backend = _gemini_backend(self.model, key, temperature, config.SEED, config.TIMEOUT_S)
        self.backend = backend

    def _redact(self, msg: str) -> str:
        for k in self._secrets:
            msg = msg.replace(k, "***")
        return msg

    def _throttle(self):
        wait = config.MIN_INTERVAL_S - (time.monotonic() - self._last_call)
        if wait > 0:
            self.sleep(wait)
        self._last_call = time.monotonic()

    def _path(self, prompt: str) -> Path:
        h = hashlib.sha256(f"{self.model}|{self.pv}|{self.temp}|{config.SEED}|{config.THINKING_BUDGET}|{prompt}".encode()).hexdigest()
        return self.cache_dir / re.sub(r"[^\w.-]", "_", self.model or "mock") / f"{h}.json"

    def _record(self, status, raw=None, latency=0, error=''):
        raw=raw or {}
        rec={'ts':datetime.now(timezone.utc).isoformat(),'model':self.model,'purpose':self.purpose,'mock':self.is_mock,'status':status,'latency_s':round(latency,3),'error':self._redact(error)[:300]}
        for k in ('prompt_tokens','output_tokens','thought_tokens'): rec[k]=raw.get(k)
        self.logs.mkdir(parents=True,exist_ok=True)
        with (self.logs/'api_attempts.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(rec,ensure_ascii=False)+'\n')

    def generate_json(self, prompt: str, validate=None) -> dict:
        """Return {'data': parsed JSON, 'meta': {...}}; served from cache when available.
        validate(data) may raise to reject a response; rejected responses count as failed attempts and are never cached.
        A cached record that no longer passes validate() is ignored and regenerated."""
        if not prompt.strip():
            raise LLMError("empty prompt")
        p = self._path(prompt)
        if p.exists():
            try:
                rec = json.loads(p.read_text(encoding="utf-8"))
                if validate:
                    validate(rec["data"])
                rec["meta"]["cached"] = True
                self._record("cached")
                return rec
            except Exception:
                pass  # stale/invalid cache entry: regenerate
        last = None
        for attempt in range(self.max_retries):
            t0 = time.time(); raw = None
            try:
                self.calls += 1
                self._throttle()
                raw = self.backend(prompt)
                data = parse_json(raw["text"])
                if validate:
                    validate(data)
                meta = {"model": self.model, "prompt_version": self.pv, "temperature": self.temp,
                        "latency_s": round(time.time() - t0, 3), "prompt_tokens": raw.get("prompt_tokens"),
                        "output_tokens": raw.get("output_tokens"), "thought_tokens": raw.get("thought_tokens"), "attempts": attempt + 1, "cached": False,
                        "timestamp": datetime.now(timezone.utc).isoformat()}
                rec = {"data": data, "meta": meta}
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
                self._record("ok",raw,time.time()-t0)
                return rec
            except Exception as e:  # API/transport/JSON errors -> backoff and retry
                last = e
                self._record("failed",raw,time.time()-t0,str(e))
                if attempt < self.max_retries - 1:
                    limited = any(t in str(e) for t in ("429", "RESOURCE_EXHAUSTED", "quota"))
                    self.sleep(15 * 2 ** attempt if limited else 2 ** attempt)
        raise LLMError(self._redact(f"failed after {self.max_retries} attempts: {last}"))


_BAD = ("pro", "image", "tts", "embed", "live", "audio", "vision", "imagen", "veo", "aqa", "robotics", "computer", "gemma", "learnlm", "native")


def pick_models(names: list[str]) -> dict:
    """Heuristic by NAME ONLY (pricing is not checked): newest stable flash-lite for generation, a different
    newest flash (else another lite) for evaluation. Verify pricing/quota yourself."""
    def ver(n):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return float(m.group(1)) if m else 0.0
    base = [n.replace("models/", "") for n in names]
    base = [n for n in base if n.startswith("gemini") and not any(b in n for b in _BAD)]
    pools = [[n for n in base if not any(x in n for x in ("preview", "exp", "thinking"))], base]  # stable first
    for pool in pools:
        lite = sorted([n for n in pool if "flash-lite" in n], key=lambda n: (-ver(n), n))
        flash = sorted([n for n in pool if "flash" in n and "lite" not in n], key=lambda n: (-ver(n), n))
        if lite or flash:
            gen = (lite or flash)[0]
            others = [n for n in flash + lite if n != gen]
            ev = others[0] if others else gen
            note = "" if ev != gen else "only one suitable model found: generation and evaluation share it (documented limitation)"
            return {"gen": gen, "eval": ev, "note": note}
    return {"gen": "", "eval": "", "note": "no suitable gemini flash/flash-lite model found; set models manually"}


def list_models(api_key: str = "") -> list[str]:
    from google import genai
    client = genai.Client(api_key=api_key or config.API_KEY)
    return sorted(m.name for m in client.models.list()
                  if "generateContent" in (getattr(m, "supported_actions", None) or []))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", action="store_true", help="one tiny call to GEMINI_MODEL and EVAL_MODEL")
    ap.add_argument("--pick", action="store_true", help="print suggested GEMINI_MODEL / EVAL_MODEL from the models your key can use")
    a = ap.parse_args()
    if a.list:
        print("\n".join(list_models()))
    if a.pick:
        print(json.dumps(pick_models(list_models())))
    if a.check:
        for m in filter(None, {config.GEN_MODEL, config.EVAL_MODEL}):
            r = LLMClient(model=m).generate_json('Return JSON {"ok": true}')
            print(m, r["data"], r["meta"]["latency_s"], "s")
