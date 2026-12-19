"""Passage-ranking bench: given the pages, do the passages chosen hold the answer? No model key, no network
when measuring. Every variant runs retriever's own `evidence.select_passages` with a few settings
changed, so a row measures exactly what a run would choose.

Build a pool once (network), then measure (offline):

    uv run python evals/passage_bench.py build-crag --out evals/fixtures/passage/crag.jsonl --questions 700
    uv run python evals/passage_bench.py build-pages --dumps evals/round_inputs/heldout evals/round_inputs/old \\
        --out evals/fixtures/passage/wiki.jsonl --only-host en.wikipedia.org
    uv run python evals/passage_bench.py build-pages --dumps evals/round_inputs/old --out evals/fixtures/passage/older48.jsonl
    uv run python evals/passage_bench.py run evals/fixtures/passage/crag.jsonl --variants before defaults

Pools (JSON lines: question, expected_any, aliases, pages with their text; kept in evals/fixtures, outside git):

- crag: CRAG task 1 (Meta, KDD Cup 2024; CC BY-NC 4.0, so never committed): each question with the 5 web
  pages a search returned, as HTML, turned into text by retriever's own `fetch.html_to_text`. Messy real
  pages: stats tables, news, shops. Answers that are yes or no are left out (any page says "yes").
- build-pages: the pages a saved run read (`evals/round_inputs/<set>/*.json`, the pages marked read, and with
  --search-results every search result too), fetched again now. From a cloud container most sites refuse;
  --only-host keeps one site (en.wikipedia.org reads from anywhere). On your own PC, leave it out.

What is counted, per variant: the questions where some passage of the pool states the answer (so a row
measures choosing, not searching), and among them how often a chosen passage states it at place 1, in
the first 3 and in all 8 (evals/answer_match.states). The table also gives seconds a question for the
choice (split, BM25 and meaning, cross-encoder, cut) and a sign test against the first variant: the
questions where one puts the answer higher than the other, and the chance of such a split if they were
equal.

Variants: a name from VARIANTS, or name=key:value,key:value with settings fields (models as
owner/repo or owner/repo@commit, a local folder works too). --threads N gives each ONNX model N CPU
threads (results do not change; speeds do).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states

MINILM = {"rerank_onnx_model": "cross-encoder/ms-marco-MiniLM-L6-v2", "rerank_onnx_file": "onnx/model_quint8_avx2.onnx"}
JINA = {"rerank_onnx_model": "jinaai/jina-reranker-v1-turbo-en", "rerank_onnx_file": "onnx/model_int8.onnx"}
GTE = "Alibaba-NLP/gte-reranker-modernbert-base"
VARIANTS: dict[str, dict] = {
    "defaults": {},  # the settings as they are
    # the defaults before 2026-12-19: jina turbo against the joined query, no titles, reference lists as ranked
    "before": {**JINA, "rerank_query": "joined", "passage_titles": False, "reference_lists": "keep"},
    "today": {**JINA, "rerank_query": "joined", "passage_titles": False, "reference_lists": "keep"},
    "jina-q": {**JINA, "rerank_query": "question", "passage_titles": False, "reference_lists": "keep"},
    "minilm-q": {**MINILM, "rerank_query": "question", "passage_titles": False, "reference_lists": "keep"},
    "minilm-joined": {**MINILM, "rerank_query": "joined", "passage_titles": False, "reference_lists": "keep"},
    "minilm12-q": {"rerank_onnx_model": "cross-encoder/ms-marco-MiniLM-L12-v2", "rerank_onnx_file": "onnx/model_quint8_avx2.onnx",
                   "rerank_query": "question"},
    "gte-q": {"rerank_onnx_model": GTE, "rerank_onnx_file": "onnx/model.onnx", "rerank_query": "question"},
    "gte-int8-q": {"rerank_onnx_model": GTE, "rerank_onnx_file": "onnx/model_int8.onnx", "rerank_query": "question"},
    "minilm-gte10": {**MINILM, "rerank_query": "question", "second_rerank": "onnx", "second_rerank_top": 10},
    "minilm-gte15": {**MINILM, "rerank_query": "question", "second_rerank": "onnx", "second_rerank_top": 15},
    "minilm-titles": {**MINILM, "rerank_query": "question", "passage_titles": True},
    "minilm-splits": {**MINILM, "rerank_query": "question", "heading_splits": True},
    "minilm-refs3": {**MINILM, "rerank_query": "question", "reference_lists": "below3"},
    "minilm-context": {**MINILM, "rerank_query": "question", "passage_titles": True, "heading_splits": True,
                       "reference_lists": "below3"},
    "bm25": {"rerank": "off"},
}
# every variant but "defaults" starts from the settings before 2026-12-19 for what it does not name, so
# each changes one thing against that: no page titles for the cross-encoder, reference lists as ranked
for _name, _changes in VARIANTS.items():
    if _name != "defaults":
        _changes.setdefault("passage_titles", False)
        _changes.setdefault("reference_lists", "keep")
YES_NO = {"yes", "no", "true", "false"}


# ---------------------------------------------------------------- pools

def build_crag(out: Path, questions: int, source: str) -> None:
    """Stream the first `questions` lines of CRAG task 1 dev and keep those with a short answer."""
    import bz2
    from concurrent.futures import ProcessPoolExecutor

    import httpx

    kept = []
    with httpx.stream("GET", source, follow_redirects=True, timeout=120) as resp:
        resp.raise_for_status()
        decomp, buf, n = bz2.BZ2Decompressor(), b"", 0
        for chunk in resp.iter_bytes():
            buf += decomp.decompress(chunk)
            *lines, buf = buf.split(b"\n")
            for line in lines:
                n += 1
                d = json.loads(line)
                answer = str(d.get("answer") if d.get("answer") is not None else "").strip()
                if answer.lower() in ("invalid question", "i don't know", "") or len(answer.split()) > 8:
                    continue
                expected = [a for a in [answer, *map(str, d.get("alt_ans") or [])] if a and a.lower() not in YES_NO]
                if expected:
                    kept.append((d, expected))
            if n >= questions:
                break
    jobs = [(r["page_url"], r.get("page_result") or "") for d, _ in kept for r in d["search_results"]]
    with ProcessPoolExecutor() as pool:
        texts = list(pool.map(_extract, jobs, chunksize=4))
    out.parent.mkdir(parents=True, exist_ok=True)
    k = 0
    with out.open("w", encoding="utf-8") as f:
        for d, expected in kept:
            pages = []
            for r in d["search_results"]:
                text, title = texts[k]
                k += 1
                pages.append({"url": r["page_url"], "title": title or r.get("page_name", ""), "text": text})
            f.write(json.dumps({"id": d["interaction_id"], "question": d["query"], "expected_any": expected,
                                "aliases": [], "pages": pages}) + "\n")
    print(f"{len(kept)} questions written to {out}")


def _extract(job: tuple[str, str]) -> tuple[str, str]:
    from retriever.fetch import html_to_text

    url, html = job
    try:
        return html_to_text(html, url)
    except Exception:  # a page trafilatura cannot read is an empty page
        return "", ""


def build_pages(dumps: list[Path], questions: list[Path], out: Path, only_host: str, search_results: bool,
                gap: float) -> None:
    """Fetch again the pages saved runs read, for the questions with an expected answer."""
    import httpx

    from retriever.fetch import html_to_text

    qs = load_questions(questions)
    urls: dict[str, list[str]] = {}
    for folder in dumps:
        for path in sorted(folder.glob("*.json")):
            d = json.loads(path.read_text(encoding="utf-8"))
            if d["id"] not in qs:
                continue
            found = [p["url"] for p in d.get("pages", []) if p.get("verdict") == "read"]
            if search_results:
                found += [r["url"] for res in d.get("search_results", {}).values() for r in res]
            for u in found:
                u = u.split("#")[0]
                if (not only_host or f"://{only_host}/" in u) and u not in urls.setdefault(d["id"], []):
                    urls[d["id"]].append(u)
    texts: dict[str, tuple[str, str]] = {}
    client = httpx.Client(headers={"User-Agent": "retriever-passage-bench (https://github.com/Pranjal-IIT-Delhi/retriever)"},
                          timeout=20, follow_redirects=True)
    every = sorted({u for us in urls.values() for u in us})
    for i, u in enumerate(every):
        try:
            r = client.get(u)
            texts[u] = html_to_text(r.text, u) if r.status_code == 200 else ("", "")
        except httpx.HTTPError:
            texts[u] = ("", "")
        if i % 50 == 0:
            print(f"{i}/{len(every)} pages", flush=True)
        time.sleep(gap)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for qid, us in urls.items():
            q = qs[qid]
            pages = [{"url": u, "title": texts[u][1], "text": texts[u][0]} for u in us if texts[u][0]]
            if pages:
                f.write(json.dumps({"id": qid, "question": q["question"], "expected_any": q["expected_any"],
                                    "aliases": q.get("aliases") or [], "pages": pages}) + "\n")
    print(f"{sum(1 for t in texts.values() if t[0])} of {len(every)} pages read; written to {out}")


def load_questions(paths: list[Path]) -> dict[str, dict]:
    qs = {}
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            q = json.loads(line)
            if q.get("expected_any"):
                qs[q["id"]] = q
    return qs


def load_pool(path: Path, min_chars: int = 200) -> list[dict]:
    from retriever.models import Document

    pool = []
    for line in path.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        docs = [Document(url=p["url"], title=p.get("title", ""), text=p["text"]) for p in d["pages"]
                if len(p["text"]) >= min_chars]
        if docs:
            pool.append({**d, "docs": docs})
    return pool


# ---------------------------------------------------------------- measuring

def limit_threads(n: int) -> None:
    """Give every ONNX session `n` intra-op threads (several bench processes can then share the CPU)."""
    import onnxruntime

    original = onnxruntime.SessionOptions

    class Options(original):  # type: ignore[misc, valid-type]
        def __init__(self):
            super().__init__()
            self.intra_op_num_threads = n

    onnxruntime.SessionOptions = Options


def queries(question: str) -> tuple[str, str]:
    """What a run's round 1 gives the rankers (rounds._passages): BM25 and meaning read the question
    and its search query joined (round 1 searches the question as written, so it is there twice);
    the cross-encoder reads that or the question alone (rerank_query)."""
    return f"{question} {question}", question


def stated(text: str, q: dict) -> bool:
    return states(text, q["expected_any"], q.get("aliases"))


def measure(pool: list[dict], changes: dict) -> list[dict]:
    from retriever import evidence as ev
    from retriever.config import Settings

    s = Settings(**changes)
    ruler = ev.table_ruler(s)
    rows = []
    for q in pool:
        passages = [p for d in q["docs"] for p in ev._split(d, s, ruler)]
        if not any(stated(ev.passage_text(p), q) for p in passages):
            continue
        focus, question = queries(q["question"])
        rerank_query = question if s.rerank_query == "question" else focus
        began = time.perf_counter()
        chosen = asyncio.run(ev.select_passages(focus, q["docs"], s, rerank_query=rerank_query))
        seconds = time.perf_counter() - began
        hits = [i for i, p in enumerate(chosen, 1) if stated(ev.passage_text(p), q)]
        rows.append({"id": q["id"], "first": hits[0] if hits else None, "with_answer": len(hits),
                     "words": sum(len(p.text.split()) for p in chosen), "seconds": seconds})
    return rows


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    firsts = [r["first"] for r in rows]

    def share(k: int) -> float:
        return sum(1 for f in firsts if f and f <= k) / n if n else 0.0

    return {"questions": n, "place 1": share(1), "top 3": share(3), "top 8": share(8),
            "mrr": sum(1 / f for f in firsts if f) / n if n else 0.0,
            "seconds": statistics.median(r["seconds"] for r in rows) if rows else 0.0}


def sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if not n:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n)


def compare(a: list[dict], b: list[dict], k: int) -> tuple[int, int, float]:
    """Questions where `a` has the answer within the first k and `b` not, the reverse, and the sign test."""
    hit_b = {r["id"]: bool(r["first"] and r["first"] <= k) for r in b}
    wins = sum(1 for r in a if r["id"] in hit_b and bool(r["first"] and r["first"] <= k) and not hit_b[r["id"]])
    losses = sum(1 for r in a if r["id"] in hit_b and not (r["first"] and r["first"] <= k) and hit_b[r["id"]])
    return wins, losses, sign_test(wins, losses)


def parse_variant(spec: str) -> tuple[str, dict]:
    if spec in VARIANTS:
        return spec, VARIANTS[spec]
    name, _, rest = spec.partition("=")
    if not rest:
        raise SystemExit(f"unknown variant {spec!r}: one of {', '.join(VARIANTS)} or name=key:value,...")
    changes = {}
    for item in rest.split(","):
        key, _, value = item.partition(":")
        changes[key] = {"true": True, "false": False}.get(value.lower(), int(value) if value.isdigit() else value)
    return name, changes


def run(pool_path: Path, specs: list[str], out: Path | None) -> None:
    pool = load_pool(pool_path)
    results: dict[str, list[dict]] = {}
    for spec in specs:
        name, changes = parse_variant(spec)
        results[name] = measure(pool, changes)
        if out:
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{name}.json").write_text(json.dumps(results[name]), encoding="utf-8")
        print(f"{name}: done", file=sys.stderr, flush=True)
    base = next(iter(results))
    print(f"{pool_path.name}: questions where a passage of the pool states the answer: {len(results[base])}")
    print(f"{'variant':16} {'place 1':>8} {'top 3':>6} {'top 8':>6} {'MRR':>5} {'s/q':>5}  vs {base}: place 1, top 3, top 8 (wins-losses p)")
    for name, rows in results.items():
        s = summary(rows)
        vs = "" if name == base else "  " + "; ".join(
            f"{w}-{lo} p={p:.3f}" for w, lo, p in (compare(rows, results[base], k) for k in (1, 3, 8)))
        print(f"{name:16} {s['place 1']:8.1%} {s['top 3']:6.1%} {s['top 8']:6.1%} {s['mrr']:5.3f} {s['seconds']:5.2f}{vs}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("build-crag")
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--questions", type=int, default=700)
    c.add_argument("--source", default="https://huggingface.co/datasets/Rickyoung0221/crag/resolve/main/"
                   "crag_task_1_dev_v4_release.jsonl.bz2")
    p = sub.add_parser("build-pages")
    p.add_argument("--dumps", type=Path, nargs="+", required=True)
    p.add_argument("--questions", type=Path, nargs="+",
                   default=[Path("evals/verified_questions.jsonl"), Path("evals/older48_questions.jsonl")])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--only-host", default="")
    p.add_argument("--search-results", action="store_true")
    p.add_argument("--gap", type=float, default=0.4, help="seconds between page downloads")
    r = sub.add_parser("run")
    r.add_argument("pool", type=Path)
    r.add_argument("--variants", nargs="+", default=["before", "defaults"])
    r.add_argument("--out", type=Path, help="folder for each variant's per-question rows")
    r.add_argument("--threads", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "build-crag":
        build_crag(a.out, a.questions, a.source)
    elif a.cmd == "build-pages":
        build_pages(a.dumps, a.questions, a.out, a.only_host, a.search_results, a.gap)
    else:
        if a.threads:
            limit_threads(a.threads)
        run(a.pool, a.variants, a.out)


if __name__ == "__main__":
    main()
