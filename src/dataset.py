"""Dataset pipeline: XL-Sum loading -> filtered seeded sampling -> dev/test split -> LLM code-mixed variants
-> annotation templates -> import of HUMAN annotations -> assembled dataset.csv.
Every step writes its own artifact and re-running is cheap (LLM calls are cached).
Usage: python -m src.dataset {sample|codemix|suggest-keyfacts|romanize|templates|assemble|import-keyfacts-review F|import-validation F|import-keyfacts F}"""
import argparse, json, random, tarfile, io, hashlib
from datetime import datetime, timezone
import pandas as pd
import config
from src.preprocessing import (normalize_text, word_count, cmi, safe_cmi, extract_numbers, comparison_form, format_numbered,
                               number_sentences, validate_evidence)

SCHEMA = ["document_id", "pair_id", "language", "language_type", "original_document", "input_document",
          "reference_summary", "annotated_key_facts", "code_mixing_index", "split", "source", "validation_status"]
P = config.PROCESSED
F_ORIG, F_CM, F_DS = P / "originals.csv", P / "codemix_variants.csv", P / "dataset.csv"
F_KF, F_VAL = config.ANNOT / "key_facts.json", config.ANNOT / "cm_validation.json"
F_SUPP = P / "supplementary_romanized.csv"
DECISION_STATUS = {"approve": "human_valid", "reject": "human_invalid", "correct": "human_corrected", "uncertain": "human_uncertain"}
VAL_COL = "decision(approve/reject/correct/uncertain)"
LANG_TYPE = {"orig": "monolingual", "cm": "code_mixed"}


# ---------- loading / sampling ----------
def load_xlsum(code: str, split: str = config.XLSUM_SPLIT) -> tuple[pd.DataFrame, str]:
    """Download one XL-Sum split from the Hugging Face Hub (parquet, then original tarball fallback)."""
    from huggingface_hub import hf_hub_download
    name = config.SUPPORTED_LANGS[code][0]
    errs = []
    try:
        fn = f"{name}/xlsum-{split}.parquet"
        df = pd.read_parquet(hf_hub_download(config.XLSUM_REPO, fn, repo_type="dataset", revision=config.XLSUM_REVISION))
        used = fn
    except Exception as e:
        errs.append(f"parquet: {e}")
        try:
            fn = f"data/{name}_XLSum_v2.0.tar.bz2"
            tf = tarfile.open(hf_hub_download(config.XLSUM_REPO, fn, repo_type="dataset", revision=config.XLSUM_REVISION), "r:bz2")
            part = "val" if split == "validation" else split
            m = next(x for x in tf.getmembers() if x.name.endswith(f"{name}_{part}.jsonl"))
            df = pd.read_json(io.BytesIO(tf.extractfile(m).read()), lines=True)
            used = f"{fn}::{m.name}"
        except Exception as e2:
            errs.append(f"tarball: {e2}")
            raise RuntimeError("XL-Sum download failed: " + " | ".join(errs))
    missing = {"id", "text", "summary"} - set(df.columns)
    if missing:
        raise RuntimeError(f"unexpected XL-Sum columns, missing {missing}: {list(df.columns)}")
    df["id"] = df["id"].astype(str)
    return df, used


def filter_articles(df: pd.DataFrame, words=config.ARTICLE_WORDS) -> pd.DataFrame:
    wc = df["text"].map(word_count)
    return df[(wc >= words[0]) & (wc <= words[1]) & (df["summary"].str.strip() != "")].drop_duplicates("id").copy()


def sample_originals(df: pd.DataFrame, lang: str, n: int, n_dev: int, seed: int = config.SEED) -> pd.DataFrame:
    """Uniform random sample (no selection on content or model behaviour); first n_dev -> dev, rest -> test."""
    ids = sorted(df["id"])
    if len(ids) < n:
        raise ValueError(f"{lang}: only {len(ids)} articles after filtering, need {n}")
    pick = random.Random(f"{seed}:{lang}").sample(ids, n)
    out = df.set_index("id").loc[pick].reset_index()
    out["split"] = ["dev"] * n_dev + ["test"] * (n - n_dev)
    out["language"] = lang
    out["pair_id"] = [f"{lang}_{i}" for i in out["id"]]
    return out


def cmd_sample():
    if F_ORIG.exists():
        print("Original sample already exists. Reusing it to preserve annotations and splits."); return
    rows, log = [], {"seed": config.SEED, "article_words": config.ARTICLE_WORDS, "split_pool": config.XLSUM_SPLIT,
                     "repo": config.XLSUM_REPO, "revision":config.XLSUM_REVISION, "license": "CC BY-NC-SA 4.0",
                     "timestamp": datetime.now(timezone.utc).isoformat(), "languages": {}}
    for lang in config.LANGS:
        df, used = load_xlsum(lang)
        flt = filter_articles(df)
        s = sample_originals(flt, lang, config.N_ORIGINALS_PER_LANG, config.N_DEV_PER_LANG)
        rows.append(s)
        log["languages"][lang] = {"file": used, "pool": len(df), "after_filter": len(flt),
                                  "dev_ids": list(s[s.split == "dev"]["id"]), "test_ids": list(s[s.split == "test"]["id"])}
    P.mkdir(parents=True, exist_ok=True)
    cols = [c for c in ["pair_id", "language", "split", "id", "url", "title", "text", "summary"] if c in rows[0].columns]
    pd.concat(rows)[cols].to_csv(F_ORIG, index=False, encoding="utf-8")
    (P / "sampling_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: (v["pool"], v["after_filter"]) for k, v in log["languages"].items()}, "-> originals.csv")


# ---------- code-mixed variants ----------
def check_variant(orig: str, var: str, cmi_range=config.CMI_TARGET, len_ratio=config.CODEMIX_LEN_RATIO) -> dict:
    """Deterministic sanity checks only; they do NOT establish meaning equivalence (human validation does)."""
    failed = []
    if not var.strip():
        failed.append("empty")
    else:
        o, v = extract_numbers(orig), extract_numbers(var)
        if o - v:
            failed.append(f"numbers_missing:{sorted((o - v).elements())}")
        if v - o:
            failed.append(f"numbers_added:{sorted((v - o).elements())}")
        if cmi_range is not None:  # None for Romanized supplementary input (script-based CMI invalid)
            c = cmi(var)["cmi"]
            if c is None or not (cmi_range[0] <= c <= cmi_range[1]):
                failed.append(f"cmi_out_of_range:{None if c is None else round(c, 1)}")
        r = word_count(var) / max(1, word_count(orig))
        if not (len_ratio[0] <= r <= len_ratio[1]):
            failed.append(f"length_ratio:{r:.2f}")
        if comparison_form(var) == comparison_form(orig):
            failed.append("identical_to_original")
    return {"ok": not failed, "failed": failed}


def _validate_variant(d):
    if not isinstance(d.get('code_mixed'),str) or not d['code_mixed'].strip(): raise ValueError('code_mixed must be nonempty text')


def generate_variant(client, orig: str, language_name: str, attempts=config.CODEMIX_ATTEMPTS) -> dict:
    tpl = (config.PROMPTS / "codemix.txt").read_text(encoding="utf-8")
    feedback, var, chk, meta = "", "", {"ok": False, "failed": ["not_run"]}, {}
    for a in range(1, attempts + 1):
        prompt = tpl.format(language=language_name, cmi_lo=config.CMI_TARGET[0], cmi_hi=config.CMI_TARGET[1],
                            feedback=feedback, article=orig)
        rec = client.generate_json(prompt, validate=lambda d: _validate_variant(d))
        var, meta = normalize_text(str(rec["data"].get("code_mixed", ""))), rec["meta"]
        chk = check_variant(orig, var)
        if chk["ok"]:
            break
        feedback = "- A previous attempt had these problems, fix them: " + "; ".join(chk["failed"]) + "\n"
    return {"code_mixed": var, "auto_ok": chk["ok"], "auto_failed": ";".join(chk["failed"]), "attempts": a,
            "model": meta.get("model"), "cmi": cmi(var)["cmi"], "error": ""}


def _select(orig: pd.DataFrame, split=None, per_lang=None) -> pd.DataFrame:
    if split:
        orig = orig[orig.split == split]
    if per_lang is not None:
        orig = orig.groupby("language", sort=False).head(per_lang)
    return orig


def cmd_codemix(client=None, split=None, per_lang=None):
    """Generate variants for the selected originals (e.g. --split dev --per-lang 2 for the pilot); merges into
    the existing codemix_variants.csv, and cached calls are never repeated."""
    from src.llm_client import LLMClient, LLMError
    client = client or LLMClient(purpose="codemix")
    orig = pd.read_csv(F_ORIG, dtype=str, keep_default_na=False)
    existing = {r["pair_id"]: r for r in pd.read_csv(F_CM, dtype=str, keep_default_na=False).to_dict("records")} if F_CM.exists() else {}
    out = []
    for _, r in _select(orig, split, per_lang).iterrows():
        try:
            rec = generate_variant(client, normalize_text(r["text"]), config.SUPPORTED_LANGS[r["language"]][1])
        except LLMError as e:
            rec = {"code_mixed": "", "auto_ok": False, "auto_failed": "generation_failed", "attempts": 0,
                   "model": client.model, "cmi": None, "error": str(e)[:300]}
        out.append({"pair_id": r["pair_id"], **rec})
    existing.update({o["pair_id"]: o for o in out})
    order = {p: i for i, p in enumerate(orig.pair_id)}
    pd.DataFrame(sorted(existing.values(), key=lambda x: order.get(x["pair_id"], 0))).to_csv(F_CM, index=False, encoding="utf-8")
    print(pd.DataFrame(out)["auto_failed"].map(lambda x: x or "ok").value_counts().to_dict() if out else "No selected articles")
    cmd_assemble()


# ---------- human annotation I/O ----------
def _load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def cmd_templates():
    o = pd.read_csv(F_ORIG, dtype=str, keep_default_na=False)
    config.ANNOT.mkdir(parents=True, exist_ok=True)
    rows = []
    for _, r in o.iterrows():
        for k in range(1, config.KEY_FACT_SLOTS + 1):
            rows.append({"pair_id": r["pair_id"], "language": r["language"], "split": r["split"], "fact_id": f"F{k}",
                         "fact_text": "", "evidence_ids": "", "annotator_id": "",
                         "review_complete(yes)": "", "source_numbered": format_numbered(r["text"]) if k == 1 else ""})
    pd.DataFrame(rows).to_csv(config.ANNOT / "key_facts_template.csv", index=False, encoding="utf-8-sig")
    if F_DS.exists():
        d = pd.read_csv(F_DS, dtype=str, keep_default_na=False)
        cm, og = d[d.language_type == "code_mixed"], d[d.language_type == "monolingual"].set_index("pair_id")
        v = pd.DataFrame({"pair_id": cm.pair_id, "language": cm.language, "split": cm.split,
                          "original_document": cm.pair_id.map(og.original_document), "code_mixed": cm.input_document,
                          "auto_status": cm.validation_status, VAL_COL: "", "corrected_text": "", "reviewer_id": "", "notes": ""})
        v.to_csv(config.ANNOT / "codemix_validation_template.csv", index=False, encoding="utf-8-sig")
    print("templates written to", config.ANNOT)


def _article_texts():
    return pd.read_csv(F_ORIG,dtype=str,keep_default_na=False).set_index('pair_id')['text'].to_dict()


def _complete(group):
    return group['review_complete(yes)'].str.strip().str.lower().eq('yes').any()


def _checked_facts(pid, facts, texts):
    if pid not in texts: raise ValueError(f'Unknown pair: {pid}')
    ids={s['id'] for s in number_sentences(texts[pid])}
    if not facts: raise ValueError(f'{pid}: completed review requires at least one key fact')
    if len({f['fact_id'] for f in facts}) != len(facts): raise ValueError(f'{pid}: duplicate fact IDs')
    for f in facts:
        if not f['text'].strip() or not f['annotator_id'].strip() or not f['evidence_ids'] or not set(f['evidence_ids'])<=ids:
            raise ValueError(f'{pid}: missing text, reviewer or valid original evidence IDs')
    return {'complete':True,'source_hash':hashlib.sha256(normalize_text(texts[pid]).encode()).hexdigest(),'facts':facts}


def cmd_import_keyfacts(path):
    df=pd.read_csv(path,dtype=str,keep_default_na=False); kf=_load(F_KF); texts=_article_texts()
    for pid,g in df.groupby('pair_id'):
        if not _complete(g): continue
        if format_numbered(texts[pid]) not in set(g.source_numbered): raise ValueError(f'{pid}: stale source review')
        facts=[{'fact_id':r.fact_id,'text':r.fact_text,'evidence_ids':[e.strip() for e in r.evidence_ids.split(',') if e.strip()], 'annotator_id':r.annotator_id} for r in g.itertuples() if r.fact_text.strip()]
        kf[pid]=_checked_facts(pid,facts,texts)
    F_KF.write_text(json.dumps(kf,ensure_ascii=False,indent=1),encoding='utf-8'); cmd_assemble()


def cmd_import_validation(path):
    """Import HUMAN reviewer decisions: approve / reject / correct (needs corrected_text) / uncertain."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df[df[VAL_COL].str.strip() != ""]
    dec = df[VAL_COL].str.strip().str.lower()
    bad = set(dec) - set(DECISION_STATUS)
    if bad or (df["reviewer_id"].str.strip() == "").any():
        raise ValueError(f"bad decisions {bad} or missing reviewer_id")
    if ((dec == "correct") & (df["corrected_text"].str.strip() == "")).any():
        raise ValueError("decision 'correct' requires corrected_text")
    val = _load(F_VAL)
    originals=_article_texts(); variants=pd.read_csv(F_CM,dtype=str,keep_default_na=False).set_index("pair_id").code_mixed.to_dict()
    for r, dd in zip(df.to_dict("records"), dec):
        pid=r["pair_id"]
        if pid not in variants or normalize_text(r["code_mixed"])!=normalize_text(variants[pid]) or normalize_text(r["original_document"])!=normalize_text(originals[pid]): raise ValueError(f"{pid}: stale variant/source review")
        if dd in ("approve","correct") and not normalize_text(r["corrected_text"] if dd=="correct" else variants[pid]): raise ValueError(f"{pid}: empty variant")
        val[r["pair_id"]] = {"decision": dd, "reviewer_id": r["reviewer_id"], "corrected_text": normalize_text(r["corrected_text"]) if dd == "correct" else "", "source_hash":hashlib.sha256(normalize_text(originals[pid]).encode()).hexdigest(), "variant_hash": hashlib.sha256(normalize_text(r["code_mixed"]).encode()).hexdigest()}
    F_VAL.write_text(json.dumps(val, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"imported {len(val)} validation decisions")
    cmd_assemble()


# ---------- key-fact suggestions (UNVALIDATED until a human approves/edits) ----------
def suggest_facts(client, text: str) -> list[dict]:
    sents = number_sentences(text)
    tpl = (config.PROMPTS / "keyfacts.txt").read_text(encoding="utf-8")

    def val(d):
        if not isinstance(d.get("facts"), list) or not d["facts"] or any(not str(f.get("text", "")).strip() for f in d["facts"]):
            raise ValueError("facts malformed")
    rec = client.generate_json(tpl.format(source="\n".join(f"[{s['id']}] {s['text']}" for s in sents)), validate=val)
    out = []
    for f in rec["data"]["facts"][:8]:
        ids = [str(i) for i in (f.get("evidence_ids") or [])]
        ok, _ = validate_evidence(sents, ids, str(f.get("evidence_quote") or ""))
        out.append({"text": str(f["text"]).strip(), "evidence_ids": ids, "evidence_quote": str(f.get("evidence_quote") or ""), "evidence_ok": ok})
    return out


def cmd_suggest_keyfacts(client=None, n_blank=2, split=None, per_lang=None):
    """Writes key_facts_review.csv: reviewers only approve / reject / edit suggestions (or add). Suggestions are LLM output."""
    from src.llm_client import LLMClient, LLMError
    client = client or LLMClient(purpose="keyfacts")
    o = _select(pd.read_csv(F_ORIG, dtype=str, keep_default_na=False), split, per_lang)
    rows, failed = [], []
    for _, r in o.iterrows():
        try:
            facts = suggest_facts(client, normalize_text(r["text"]))
        except LLMError as e:
            facts, failed = [], failed + [r["pair_id"]]
        k, start = 0, len(rows)
        for k, f in enumerate(facts, 1):
            rows.append({"pair_id": r["pair_id"], "language": r["language"], "split": r["split"], "fact_id": f"F{k}",
                         "suggested_text": f["text"], "evidence_ids": ",".join(f["evidence_ids"]), "evidence_ok": f["evidence_ok"],
                         "status": "UNVALIDATED_LLM_SUGGESTION", "decision(approve/reject/edit/add)": "", "edited_text": "",
                         "reviewer_id": "", "review_complete(yes)": "", "source_numbered": ""})
        for j in range(1, n_blank + 1):
            rows.append({"pair_id": r["pair_id"], "language": r["language"], "split": r["split"], "fact_id": f"F{k + j}", "suggested_text": "",
                         "evidence_ids": "", "evidence_ok": "", "status": "blank_for_additions", "decision(approve/reject/edit/add)": "",
                         "edited_text": "", "reviewer_id": "", "review_complete(yes)": "", "source_numbered": ""})
        rows[start]["source_numbered"] = format_numbered(r["text"])
    config.ANNOT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(config.ANNOT / "key_facts_review.csv", index=False, encoding="utf-8-sig")
    print(f"review sheet written; suggestion failures: {failed}")


def cmd_import_keyfacts_review(path):
    """Only explicitly completed article reviews with all suggestions decided are eligible."""
    df=pd.read_csv(path,dtype=str,keep_default_na=False); dcol='decision(approve/reject/edit/add)'
    kf=_load(F_KF); texts=_article_texts()
    for pid,g in df.groupby('pair_id'):
        if not _complete(g): continue
        if pid not in texts or format_numbered(texts[pid]) not in set(g.source_numbered): raise ValueError(f'{pid}: stale source review')
        dec=g[dcol].str.strip().str.lower()
        if (g.suggested_text.str.strip().ne('') & ~dec.isin(['approve','reject','edit'])).any(): raise ValueError(f'{pid}: decide every suggested fact before marking complete')
        facts=[]
        for r,d in zip(g.to_dict('records'),dec):
            if not d: continue
            if d not in ('approve','reject','edit','add') or not r['reviewer_id'].strip(): raise ValueError(f'{pid}: invalid review decision or missing reviewer')
            if d=='reject': continue
            facts.append({'fact_id':r['fact_id'],'text':r['suggested_text'] if d=='approve' else r['edited_text'],'annotator_id':r['reviewer_id'],'evidence_ids':[e.strip() for e in r['evidence_ids'].split(',') if e.strip()], 'origin':{'approve':'llm_suggested_human_approved','edit':'llm_suggested_human_edited','add':'human_added'}[d]})
        kf[pid]=_checked_facts(pid,facts,texts)
    F_KF.write_text(json.dumps(kf,ensure_ascii=False,indent=1),encoding='utf-8'); cmd_assemble()


# ---------- supplementary Romanized Hinglish (dev pairs only) ----------
def _val_rom(d: dict):
    if not str(d.get("romanized", "")).strip():
        raise ValueError("romanized text empty")


def cmd_romanize(client=None):
    """Supplementary only: Romanized rewrite of dev code-mixed variants. Script-based CMI is NOT valid here (left undefined)."""
    from src.llm_client import LLMClient, LLMError
    client = client or LLMClient(purpose="romanize")
    d = assemble()
    rows = []
    for lang in config.LANGS:
        cm = d[(d.language == lang) & (d.split == "dev") & (d.language_type == "code_mixed") & (d.input_document != "")
               & (~d.validation_status.isin(["generation_failed", "human_invalid"]))].head(config.ROMANIZED_N)
        for r in cm.itertuples():
            tpl = (config.PROMPTS / "romanize.txt").read_text(encoding="utf-8")
            try:
                rec = client.generate_json(tpl.format(language=config.SUPPORTED_LANGS[lang][1], text=r.input_document), validate=_val_rom)
                txt = normalize_text(str(rec["data"]["romanized"]))
                chk = check_variant(r.original_document, txt, cmi_range=None)
                rows.append({"pair_id": r.pair_id, "romanized": txt, "auto_ok": chk["ok"], "auto_failed": ";".join(chk["failed"]), "model": client.model})
            except LLMError as e:
                rows.append({"pair_id": r.pair_id, "romanized": "", "auto_ok": False, "auto_failed": "generation_failed", "model": client.model})
    pd.DataFrame(rows).to_csv(F_SUPP, index=False, encoding="utf-8")
    print(len(rows), "supplementary Romanized examples; script-based CMI undefined for these")
    cmd_assemble()


# ---------- assemble ----------
def assemble() -> pd.DataFrame:
    o = pd.read_csv(F_ORIG, dtype=str, keep_default_na=False)
    cm = pd.read_csv(F_CM, dtype=str, keep_default_na=False).set_index("pair_id") if F_CM.exists() else None
    sp = pd.read_csv(F_SUPP, dtype=str, keep_default_na=False).set_index("pair_id") if F_SUPP.exists() else None
    kf, val, rows = _load(F_KF), _load(F_VAL), []
    for r in o.itertuples():
        text = normalize_text(r.text)
        review=kf.get(r.pair_id,{})
        reviewed=review.get("facts",[]) if isinstance(review,dict) and review.get("complete") and review.get("source_hash")==hashlib.sha256(text.encode()).hexdigest() else []
        base = dict(pair_id=r.pair_id, language=r.language, split=r.split, original_document=text,
                    reference_summary=normalize_text(r.summary), source=f"xlsum/{r.id}",
                    annotated_key_facts=json.dumps(reviewed, ensure_ascii=False) if reviewed else "")
        c = cmi(text)["cmi"]
        rows.append({**base, "document_id": f"{r.pair_id}_orig", "language_type": "monolingual", "input_document": text,
                     "code_mixing_index": "" if c is None else round(c, 2), "validation_status": "original"})
        if cm is not None and r.pair_id in cm.index:
            v, text_cm, cmi_v = cm.loc[r.pair_id], cm.loc[r.pair_id]["code_mixed"], cm.loc[r.pair_id]["cmi"]
            if r.pair_id in val and val[r.pair_id].get("source_hash")==hashlib.sha256(text.encode()).hexdigest() and val[r.pair_id].get("variant_hash") == hashlib.sha256(normalize_text(text_cm).encode()).hexdigest():
                dd = val[r.pair_id]["decision"]
                status = DECISION_STATUS[dd]
                if dd == "correct":
                    text_cm = val[r.pair_id]["corrected_text"]
                    c2 = cmi(text_cm)["cmi"]
                    cmi_v = "" if c2 is None else round(c2, 2)
            elif v["auto_failed"] == "generation_failed":
                status = "generation_failed"
            else:
                status = "pending_human_validation" if v["auto_ok"] == "True" else "auto_check_failed"
            rows.append({**base, "document_id": f"{r.pair_id}_cm", "language_type": "code_mixed",
                         "input_document": text_cm, "code_mixing_index": cmi_v, "validation_status": status})
        if sp is not None and r.pair_id in sp.index and sp.loc[r.pair_id]["romanized"]:
            v = sp.loc[r.pair_id]
            rows.append({**base, "document_id": f"{r.pair_id}_rom", "language_type": "romanized_code_mixed", "split": "supplementary",
                         "input_document": v["romanized"], "code_mixing_index": "",  # script-based CMI undefined for Romanized text
                         "validation_status": "supplementary_unvalidated" if v["auto_ok"] == "True" else "auto_check_failed"})
    df = pd.DataFrame(rows)[SCHEMA]
    df.to_csv(F_DS, index=False, encoding="utf-8")
    return df


def cmd_assemble():
    df = assemble()
    print(df.groupby(["split", "language_type", "validation_status"]).size().to_string())


def confirmatory_pairs(df: pd.DataFrame) -> list[str]:
    """Pairs usable for confirmatory analysis: code-mixed variant human-approved or human-corrected."""
    return sorted(df[(df.language_type == "code_mixed") & df.validation_status.isin(["human_valid", "human_corrected"])].pair_id)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "codemix", "templates", "import-keyfacts", "import-validation", "assemble", "suggest-keyfacts", "import-keyfacts-review", "romanize"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--split", default=None)
    ap.add_argument("--per-lang", type=int, default=None)
    a = ap.parse_args()
    {"sample": cmd_sample, "codemix": lambda: cmd_codemix(split=a.split, per_lang=a.per_lang), "templates": cmd_templates, "assemble": cmd_assemble,
     "import-keyfacts": lambda: cmd_import_keyfacts(a.file), "suggest-keyfacts": lambda: cmd_suggest_keyfacts(split=a.split, per_lang=a.per_lang),
     "import-keyfacts-review": lambda: cmd_import_keyfacts_review(a.file), "romanize": cmd_romanize, "import-validation": lambda: cmd_import_validation(a.file)}[a.cmd]()
