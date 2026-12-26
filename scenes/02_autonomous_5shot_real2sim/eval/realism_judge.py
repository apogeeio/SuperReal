#!/usr/bin/env python3
"""Minimalist, secret-free VLM Realism Judge client for Real2Sim Turing benchmarks.

Reads configuration exclusively from environment variables:
  OPENAI_BASE_URL (default: https://api.openai.com/v1)
  OPENAI_API_KEY  (required)
  OPENAI_MODEL    (required unless --model is provided)

No image preprocessing (resizing, re-encoding, luminance alignment) is ever
performed: exact native image bytes on disk are sent to the endpoint.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = ""
DEFAULT_REASONING_EFFORT = "low"

SINGLE_SYSTEM_PROMPT = (
    "You are a photography realism evaluator. "
    "This image may be either an authentic real-world photograph or a CG/3D-rendered image. "
    "Judge how photographically real the given image looks on a 1-100 scale "
    "(1 = unmistakably synthetic/CG/artificial, 100 = indistinguishable from an authentic real-world photograph). "
    "Output ONLY valid JSON with exact keys: "
    '{"realism_score": <integer 1-100>, "diagnosis": "<concise Chinese explanation: state the primary reason first, then specific visual details>"}.'
)

SINGLE_USER_PROMPT = "Evaluate the photographic realism of this image. Respond strictly in JSON."

PAIR_SYSTEM_PROMPT = (
    "You are a photography realism evaluator. "
    "Each of Image A and Image B may independently be an authentic real-world photograph or a CG/3D-rendered image "
    "(both could be real, both could be synthetic, or one of each). "
    "Compare Image A and Image B and judge which looks more photographically real on a 1-100 scale "
    "(1 = unmistakably synthetic/CG/artificial, 100 = indistinguishable from an authentic real-world photograph). "
    "Output ONLY valid JSON with exact keys: "
    '{"score_a": <integer 1-100>, "score_b": <integer 1-100>, "more_real": "A"|"B"|"tie", '
    '"diagnosis": "<concise Chinese explanation: state the primary reason first, then specific visual details>"}.'
)

PAIR_USER_PROMPT = "Compare Image A and Image B for photographic realism. Respond strictly in JSON."


class JudgeConfigError(RuntimeError):
    """Raised when required environment configuration is missing or invalid."""


class JudgeResponseError(RuntimeError):
    """Raised when the model output cannot be parsed or fails schema validation."""


def detect_mime_type(image_path: Path) -> str:
    """Infer image MIME type from raw file magic bytes, falling back to suffix."""
    header = image_path.read_bytes()[:16]
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    ext = image_path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    raise ValueError(f"Unsupported image format for {image_path}")


def encode_image_data_url(image_path: Path) -> str:
    """Encode exact native bytes from disk as a base64 data URL (zero preprocessing)."""
    raw_bytes = image_path.read_bytes()
    mime = detect_mime_type(image_path)
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def extract_json_object(text: str) -> Dict[str, Any]:
    """Extract and parse the JSON object from raw or markdown-fenced model output."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        raise JudgeResponseError(f"No JSON object found in response: {text[:300]!r}")
    try:
        obj = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise JudgeResponseError(f"Invalid JSON in response: {exc}") from exc
    if not isinstance(obj, dict):
        raise JudgeResponseError("Parsed JSON is not an object")
    return obj


def _validate_score(val: Any, key: str) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise JudgeResponseError(f"Field {key!r} must be numeric, got {val!r}")
    ival = int(round(val))
    if not (1 <= ival <= 100):
        raise JudgeResponseError(f"Field {key!r} out of [1, 100] range: {val!r}")
    return ival


def parse_single_response(text: str) -> Dict[str, Any]:
    """Validate single-image judge output schema: exact {realism_score, diagnosis}."""
    obj = extract_json_object(text)
    score = _validate_score(obj.get("realism_score"), "realism_score")
    diagnosis = str(obj.get("diagnosis", "")).strip()
    if not diagnosis:
        raise JudgeResponseError("Missing non-empty 'diagnosis'")
    return {"realism_score": score, "diagnosis": diagnosis}


def parse_pair_response(text: str) -> Dict[str, Any]:
    """Validate paired-image judge output schema: {score_a, score_b, more_real, diagnosis}."""
    obj = extract_json_object(text)
    score_a = _validate_score(obj.get("score_a"), "score_a")
    score_b = _validate_score(obj.get("score_b"), "score_b")
    more_real = str(obj.get("more_real", "")).strip()
    if more_real not in ("A", "B", "tie"):
        raise JudgeResponseError(f"Invalid 'more_real': {more_real!r}")
    diagnosis = str(obj.get("diagnosis", "")).strip()
    if not diagnosis:
        raise JudgeResponseError("Missing non-empty 'diagnosis'")
    return {
        "score_a": score_a,
        "score_b": score_b,
        "more_real": more_real,
        "diagnosis": diagnosis,
    }


def load_config(
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Load endpoint URL, API key, and model from arguments or environment variables."""
    resolved_url = (base_url or os.environ.get("OPENAI_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    resolved_key = api_key if api_key is not None else os.environ.get("OPENAI_API_KEY", "")
    resolved_key = resolved_key.strip()
    if not resolved_key:
        raise JudgeConfigError("OPENAI_API_KEY environment variable is required and must be non-empty.")
    resolved_model = (model or os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL).strip()
    if not resolved_model:
        raise JudgeConfigError(
            "OPENAI_MODEL environment variable (or --model CLI flag) is required and must be non-empty."
        )
    return resolved_url, resolved_key, resolved_model


def post_chat_completion(
    base_url: str,
    api_key: str,
    payload: Dict[str, Any],
    timeout_sec: float = 90.0,
) -> Dict[str, Any]:
    """Send OpenAI-compatible /chat/completions POST request using stdlib urllib."""
    url = f"{base_url.rstrip('/')}/chat/completions"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc


TransportFn = Callable[[str, str, Dict[str, Any], float], Dict[str, Any]]


class RealismJudgeClient:
    """Thread-safe VLM Realism Judge using native image bytes and reasoning_effort='low'."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        reasoning_effort: str = DEFAULT_REASONING_EFFORT,
        timeout_sec: float = 90.0,
        max_retries: int = 2,
        transport: Optional[TransportFn] = None,
    ) -> None:
        self.base_url, self.api_key, self.model = load_config(base_url, api_key, model)
        self.reasoning_effort = reasoning_effort
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self._transport = transport or post_chat_completion

    def _call(self, messages: List[Dict[str, Any]]) -> Tuple[str, Dict[str, Any]]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.0,
            "reasoning_effort": self.reasoning_effort,
        }
        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            t0 = time.monotonic()
            try:
                raw = self._transport(self.base_url, self.api_key, payload, self.timeout_sec)
                latency = time.monotonic() - t0
                content = raw["choices"][0]["message"]["content"]
                meta = {
                    "model_returned": raw.get("model"),
                    "usage": raw.get("usage"),
                    "latency_sec": round(latency, 3),
                }
                return content, meta
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Judge API call failed after {self.max_retries + 1} attempts: {last_exc}") from last_exc

    def judge_single(self, image_path: Path) -> Dict[str, Any]:
        """Score one image cleanly using ONLY raw bytes on disk."""
        data_url = encode_image_data_url(image_path)
        messages = [
            {"role": "system", "content": SINGLE_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": SINGLE_USER_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ]
        content, meta = self._call(messages)
        parsed = parse_single_response(content)
        return {
            **parsed,
            "image": str(image_path),
            **meta,
        }

    def judge_pair(self, image_a: Path, image_b: Path) -> Dict[str, Any]:
        """Compare Image A and Image B in a single forward call."""
        url_a = encode_image_data_url(image_a)
        url_b = encode_image_data_url(image_b)
        messages = [
            {"role": "system", "content": PAIR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": PAIR_USER_PROMPT},
                    {"type": "text", "text": "Image A:"},
                    {"type": "image_url", "image_url": {"url": url_a}},
                    {"type": "text", "text": "Image B:"},
                    {"type": "image_url", "image_url": {"url": url_b}},
                ],
            },
        ]
        content, meta = self._call(messages)
        parsed = parse_pair_response(content)
        return {
            **parsed,
            "image_a": str(image_a),
            "image_b": str(image_b),
            **meta,
        }

    def judge_pair_swapped(self, image_1: Path, image_2: Path) -> Dict[str, Any]:
        """Run both (A=1, B=2) and (A=2, B=1) to eliminate position bias."""
        fwd = self.judge_pair(image_1, image_2)
        rev = self.judge_pair(image_2, image_1)

        def map_fwd(choice: str) -> str:
            return {"A": "img1", "B": "img2", "tie": "tie"}[choice]

        def map_rev(choice: str) -> str:
            return {"A": "img2", "B": "img1", "tie": "tie"}[choice]

        w_fwd = map_fwd(fwd["more_real"])
        w_rev = map_rev(rev["more_real"])
        if w_fwd == w_rev:
            verdict = w_fwd
            consistent = True
        elif "tie" in (w_fwd, w_rev):
            verdict = w_fwd if w_rev == "tie" else w_rev
            consistent = True
        else:
            verdict = "inconsistent"
            consistent = False

        avg_1 = round((fwd["score_a"] + rev["score_b"]) / 2.0, 2)
        avg_2 = round((fwd["score_b"] + rev["score_a"]) / 2.0, 2)
        return {
            "image_1": str(image_1),
            "image_2": str(image_2),
            "verdict": verdict,
            "position_consistent": consistent,
            "avg_score_1": avg_1,
            "avg_score_2": avg_2,
            "forward": fwd,
            "reverse": rev,
        }


def run_batch_tasks(
    items: List[Dict[str, Any]],
    worker_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    out_jsonl: Path,
    id_key: str = "task_id",
    workers: int = 4,
) -> List[Dict[str, Any]]:
    """Run judge tasks concurrently with resumable JSONL checkpointing."""
    completed: Dict[str, Dict[str, Any]] = {}
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    if out_jsonl.exists():
        for line in out_jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if id_key in rec:
                completed[str(rec[id_key])] = rec

    pending = [it for it in items if str(it[id_key]) not in completed]
    if pending:
        with out_jsonl.open("a", encoding="utf-8") as fh:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {pool.submit(worker_fn, it): it for it in pending}
                for fut in as_completed(futs):
                    rec = fut.result()
                    completed[str(rec[id_key])] = rec
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()

    return [completed[str(it[id_key])] for it in items]


def _load_manifest_paths(manifest_path: Path, count: Optional[int] = None) -> List[Path]:
    root = manifest_path.parent
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    items = data.get("items", data) if isinstance(data, dict) else data
    paths = [root / it["file_relpath"] if "file_relpath" in it else Path(it) for it in items]
    return paths[:count] if count else paths


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous 5-Shot Minimalist VLM Realism Judge")
    parser.add_argument("--base-url", default=None, help="OpenAI-compatible API base URL (overrides OPENAI_BASE_URL)")
    parser.add_argument("--model", default=None, help="Vision model ID (overrides OPENAI_MODEL)")
    parser.add_argument("--reasoning-effort", default=DEFAULT_REASONING_EFFORT, help="Reasoning effort hint sent in payload")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_single = sub.add_parser("single", help="Score a single image")
    p_single.add_argument("image", type=Path)

    p_pair = sub.add_parser("pair", help="Compare two images with AB/BA position swap")
    p_pair.add_argument("image1", type=Path)
    p_pair.add_argument("image2", type=Path)
    p_pair.add_argument("--no-swap", action="store_true", help="Run single forward call only")

    p_bench = sub.add_parser("benchmark", help="Run single or paired arm on manifest lists")
    p_bench.add_argument("--mode", choices=["single", "real_vs_sim", "real_vs_real", "sim_vs_sim"], required=True)
    p_bench.add_argument("--real-manifest", type=Path)
    p_bench.add_argument("--sim-dir", type=Path)
    p_bench.add_argument("--limit", type=int, default=None)
    p_bench.add_argument("--workers", type=int, default=4)
    p_bench.add_argument("--out", type=Path, required=True)

    args = parser.parse_args(argv)
    client = RealismJudgeClient(
        base_url=args.base_url,
        model=args.model,
        reasoning_effort=args.reasoning_effort,
    )

    if args.cmd == "single":
        res = client.judge_single(args.image)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "pair":
        res = client.judge_pair(args.image1, args.image2) if args.no_swap else client.judge_pair_swapped(args.image1, args.image2)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "benchmark":
        if args.mode == "single":
            if not args.real_manifest:
                raise SystemExit("--real-manifest required for single mode")
            paths = _load_manifest_paths(args.real_manifest, args.limit)
            items = [{"task_id": f"single_{i:04d}", "path": p} for i, p in enumerate(paths)]
            run_batch_tasks(
                items,
                lambda it: {"task_id": it["task_id"], **client.judge_single(it["path"])},
                args.out,
                workers=args.workers,
            )
            return 0

        if args.mode == "real_vs_sim":
            if not (args.real_manifest and args.sim_dir):
                raise SystemExit("--real-manifest and --sim-dir required for real_vs_sim")
            reals = _load_manifest_paths(args.real_manifest, args.limit)
            sims = sorted([p for p in args.sim_dir.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")])
            n = min(len(reals), len(sims))
            items = [{"task_id": f"rvs_{i:04d}", "p1": reals[i], "p2": sims[i]} for i in range(n)]
            run_batch_tasks(
                items,
                lambda it: {"task_id": it["task_id"], **client.judge_pair_swapped(it["p1"], it["p2"])},
                args.out,
                workers=args.workers,
            )
            return 0

        if args.mode == "real_vs_real":
            if not args.real_manifest:
                raise SystemExit("--real-manifest required for real_vs_real")
            reals = _load_manifest_paths(args.real_manifest, args.limit)
            n = len(reals) // 2
            items = [{"task_id": f"rvr_{i:04d}", "p1": reals[2 * i], "p2": reals[2 * i + 1]} for i in range(n)]
            run_batch_tasks(
                items,
                lambda it: {"task_id": it["task_id"], **client.judge_pair_swapped(it["p1"], it["p2"])},
                args.out,
                workers=args.workers,
            )
            return 0

        if args.mode == "sim_vs_sim":
            if not args.sim_dir:
                raise SystemExit("--sim-dir required for sim_vs_sim")
            sims = sorted([p for p in args.sim_dir.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")])
            if args.limit:
                sims = sims[: args.limit]
            n = len(sims) // 2
            items = [{"task_id": f"svs_{i:04d}", "p1": sims[2 * i], "p2": sims[2 * i + 1]} for i in range(n)]
            run_batch_tasks(
                items,
                lambda it: {"task_id": it["task_id"], **client.judge_pair_swapped(it["p1"], it["p2"])},
                args.out,
                workers=args.workers,
            )
            return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
