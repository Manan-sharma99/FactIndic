"""Resumable batch runner: M0 -> M1 -> M2 per input (M2 reuses the exact M1 summary), with call/error logs and a
freeze guard for held-out runs. Failed stages are recorded as failures (never replaced by dummy output)."""
import hashlib, json, time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import config
from src.llm_client import LLMError
from src.preprocessing import number_sentences, word_count
from src.summarizer import run_m0, run_m1
from src.verifier import run_m2

STAGES = ("m0", "m1", "m2")


def _now():
    return datetime.now(timezone.utc).isoformat()


def log_jsonl(path: Path, rec: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": _now(), **rec}, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if Path(path).exists() else []


def client_redact(kw, msg):
    c = kw.get("client")
    return c._redact(msg) if c is not None and hasattr(c, "_redact") else msg


def _stage(fn, stage: str, doc_id: str, model: str, logs: Path, **kw) -> dict:
    t0 = time.perf_counter()
    try:
        r = fn(**kw)
    except (LLMError, ValueError, KeyError, TypeError) as e:
        log_jsonl(logs / "errors.jsonl", {"stage": stage, "document_id": doc_id, "model": model, "error": client_redact(kw, str(e))[:500]})
        return {"status": "failed", "summary": "", "error": client_redact(kw, str(e))[:300], "wall_s": round(time.perf_counter() - t0, 3)}
    m = r["meta"]
    log_jsonl(logs / "calls.jsonl", {"stage": stage, "document_id": doc_id, "model": m.get("model"), "prompt_version": m.get("prompt_version"),
                                     "prompt_tokens": m.get("prompt_tokens"), "output_tokens": m.get("output_tokens"), "thought_tokens": m.get("thought_tokens"),
                                     "latency_s": m.get("latency_s"), "attempts": m.get("attempts"), "cached": m.get("cached")})
    r["latency_s"], r["wall_s"] = m.get("latency_s"), round(time.perf_counter() - t0, 3)
    return r


def run_document(client, row: dict, words=config.TARGET_WORDS, logs: Path = config.LOGS) -> dict:
    """row: dataset.csv record. Hindi pairs -> Hindi summaries, Marathi -> Marathi (output language = pair language)."""
    lang_name = config.SUPPORTED_LANGS[row["language"]][1]
    doc_id, text = row["document_id"], row["input_document"]
    sents = number_sentences(text)
    out = {"document_id": doc_id, "pair_id": row["pair_id"], "language": row["language"], "language_type": row["language_type"],
           "split": row["split"], "validation_status": row["validation_status"], "source_words": word_count(text), "input_hash": hashlib.sha256(text.encode()).hexdigest(),
           "prompt_hashes": _hashes(), "run": {"model": client.model, "prompt_version": client.pv, "temperature": client.temp, "target_words": list(words)}}
    out["m0"] = _stage(run_m0, "m0", doc_id, client.model, logs, client=client, document=text, lang_name=lang_name, words=words)
    out["m1"] = _stage(run_m1, "m1", doc_id, client.model, logs, client=client, sentences=sents, lang_name=lang_name, words=words)
    if out["m1"]["status"] in ("ok", "ok_with_flags"):
        out["m2"] = _stage(run_m2, "m2", doc_id, client.model, logs, client=client, sentences=sents, m1=out["m1"], lang_name=lang_name, words=words)
        if out["m2"]["status"] != "failed":  # incremental vs full standalone time (M2 standalone = M1 + M2)
            out["m2"]["latency_total_s"] = round((out["m1"]["latency_s"] or 0) + (out["m2"]["latency_s"] or 0), 3)
    else:
        out["m2"] = {"status": "skipped_m1_failed", "summary": ""}
    return out


def is_complete(rec: dict) -> bool:
    return all(rec.get(s, {}).get("status") in ("ok", "ok_with_flags") for s in STAGES)


# ---------- freeze guard ----------
def _hashes() -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(config.PROMPTS.glob("*.txt"))}


def _settings() -> dict:
    return {"prompt_hashes": _hashes(), "prompt_version": config.PROMPT_VERSION, "gen_model": config.GEN_MODEL,
            "eval_model": config.EVAL_MODEL, "target_words": list(config.TARGET_WORDS), "temperature": config.TEMPERATURE,
            "seed": config.SEED, "thinking_budget": config.THINKING_BUDGET, "languages": config.LANGS, "cmi_target": list(config.CMI_TARGET), "article_words": list(config.ARTICLE_WORDS)}


def freeze(path: Path | None = None) -> dict:
    path = path or config.RESULTS / "freeze.json"
    s = {**_settings(), "frozen_at": _now()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(s, indent=1), encoding="utf-8")
    return s


def assert_frozen(path: Path | None = None):
    path = path or config.RESULTS / "freeze.json"
    if not path.exists():
        raise RuntimeError("held-out run blocked: run `freeze` after the dev pilot")
    saved, cur = json.loads(path.read_text(encoding="utf-8")), _settings()
    diff = [k for k in cur if saved.get(k) != cur[k]]
    if diff:
        raise RuntimeError(f"held-out run blocked: settings changed since freeze: {diff}")


# ---------- batch ----------
def select_rows(ds: pd.DataFrame, split: str, limit_pairs: int | None = None, require_human_valid: bool = False,
                per_lang: int | None = None, langs: list[str] | None = None, paired_only: bool = False) -> pd.DataFrame:
    """per_lang: first N pairs of each language (nested: N=2 contains N=1). paired_only: need original AND code-mixed input."""
    d = ds[(ds.split == split) & (ds.input_document.str.strip() != "") & (ds.validation_status != "generation_failed")]
    if langs:
        d = d[d.language.isin(langs)]
    if require_human_valid:
        ok = set(d[d.validation_status.isin(["human_valid", "human_corrected"])].pair_id)
        d = d[d.pair_id.isin(ok)]
    if paired_only:
        has = d.groupby("pair_id").language_type.apply(lambda x: {"monolingual", "code_mixed"} <= set(x))
        d = d[d.pair_id.isin(has[has].index)]
    pairs = list(dict.fromkeys(d.pair_id))
    if per_lang:
        lang_of, cnt, keep = dict(zip(d.pair_id, d.language)), {}, []
        for p_ in pairs:
            cnt[lang_of[p_]] = cnt.get(lang_of[p_], 0) + 1
            if cnt[lang_of[p_]] <= per_lang:
                keep.append(p_)
        pairs = keep
    if limit_pairs:
        pairs = pairs[:limit_pairs]
    return d[d.pair_id.isin(pairs)]


def run_batch(client, ds: pd.DataFrame, split: str, out_name: str, limit_pairs=None, require_human_valid=False,
              per_lang=None, langs=None, paired_only=False, words=config.TARGET_WORDS, logs: Path = config.LOGS, pred_dir: Path = config.PRED) -> dict:
    if split == "test":
        assert_frozen()
    path = pred_dir / f"{out_name}.jsonl"
    done = {r["document_id"]: r for r in read_jsonl(path)}
    rows = select_rows(ds, split, limit_pairs, require_human_valid, per_lang, langs, paired_only)
    expected = {r["document_id"]: hashlib.sha256(r["input_document"].encode()).hexdigest() for r in rows.to_dict("records")}
    run = {"model": client.model, "prompt_version": client.pv, "temperature": client.temp, "target_words": list(words)}
    keep = {k: r for k, r in done.items() if is_complete(r) and k in expected and r.get("input_hash") == expected[k] and r.get("run") == run and r.get("prompt_hashes") == _hashes()}
    todo = [r for r in rows.to_dict("records") if r["document_id"] not in keep]
    n_fail = 0
    for r in todo:  # failed docs are re-run (successful stages come from cache)
        rec = run_document(client, r, words, logs)
        keep[r["document_id"]] = rec
        n_fail += not is_complete(rec)
        _rewrite(path, keep)  # checkpoint after every document
    return {"inputs": len(rows), "skipped_complete": len(rows) - len(todo), "run": len(todo), "incomplete": n_fail, "file": str(path)}


def _rewrite(path: Path, recs: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs.values()), encoding="utf-8")
    tmp.replace(path)


def usage_summary(logs: Path = config.LOGS) -> pd.DataFrame:
    """Real API usage from calls.jsonl: cached hits are listed separately and cost nothing."""
    c = read_jsonl(logs / "calls.jsonl")
    if not c:
        return pd.DataFrame(columns=["stage", "model", "calls_api", "calls_cached", "prompt_tokens", "output_tokens", "thought_tokens", "latency_s"])
    df = pd.DataFrame(c)
    df["cached"] = df["cached"].fillna(False).astype(bool)
    live = df[~df.cached]
    if "thought_tokens" not in live:
        live = live.assign(thought_tokens=0)
    g = live.groupby(["stage", "model"]).agg(calls_api=("stage", "size"), prompt_tokens=("prompt_tokens", "sum"),
                                              output_tokens=("output_tokens", "sum"), thought_tokens=("thought_tokens", "sum"),
                                              latency_s=("latency_s", "sum"))
    g["calls_cached"] = df[df.cached].groupby(["stage", "model"]).size().reindex(g.index).fillna(0).astype(int)
    return g.reset_index()
