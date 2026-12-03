#!/usr/bin/env python3
"""Local gallery, review page and player.

    python3 serve.py [--port 4186]

Open http://127.0.0.1:4186. The gallery shows every design in designs/ with its
play-ready status from tracker/play-ready.json (run scripts/play_ready.py to
refresh it). Opening a puzzle shows its rules, checklist, hints and recorded
solve; "Play" opens the player. Standard library only; it listens on this
machine alone and writes nothing.
"""
import argparse
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "playtest"))
from lab import engine  # noqa: E402
import play_steps as ps  # noqa: E402

WEB = ROOT / "web"
SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,90}\Z")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml"}


def read(path):
    return json.loads(Path(path).read_text())


def design(pid):
    path = ROOT / "designs" / f"{pid}.json"
    return read(path) if SAFE_ID.fullmatch(pid) and path.exists() else None


def tracker():
    path = ROOT / "tracker/play-ready.json"
    return read(path) if path.exists() else {"summary": None, "puzzles": []}


def catalog():
    data = tracker()
    rows = {row["id"]: row for row in data["puzzles"]}
    puzzles = []
    for path in sorted((ROOT / "designs").glob("*.json")):
        p = read(path)
        puzzles.append({"design": p, "status": rows.get(p["id"])})
    order = {row["id"]: n for n, row in enumerate(data["puzzles"])}
    puzzles.sort(key=lambda item: order.get(item["design"]["id"], len(order)))
    return {"summary": data["summary"], "puzzles": puzzles}


def review(pid):
    """Hints and the reviewed route. Never the solution grid."""
    row = next((r for r in tracker()["puzzles"] if r["id"] == pid), None)
    out = {"id": pid, "status": row, "hints": None, "route": None}
    hints = ROOT / "hints" / f"{pid}.json"
    if hints.exists():
        h = read(hints)
        out["hints"] = {"items": h["items"], "verdict": (h.get("review") or {}).get("verdict"),
                        "summary": (h.get("review") or {}).get("summary"), "current": bool(row) and h.get("designSha256") == row["designSha256"]}
    run = row and row.get("reviewedRun")
    if run and (ROOT / run / "state.json").exists():
        state = read(ROOT / run / "state.json")
        final = (state.get("review") or {}).get("final") or {}
        steps = []
        for kind, item, board in ps.replay(state):
            if kind == "step":
                steps.append({"kind": "step", "n": item["n"], "filled": len(board), "cells": item["cells"],
                              "text": " ".join(ps.step_prose(ps.reviewed_step_record(state, item)))})
            elif kind == "fill":
                steps.append({"kind": "fill", "filled": len(board), "cells": item["cells"], "text": "Plain sudoku singles."})
            else:
                proof = ((state.get("review") or {}).get("reveals") or {}).get(item["cell"]) or {}
                steps.append({"kind": "reveal", "filled": len(board), "cells": {item["cell"]: item["digit"]},
                              "text": proof.get("reason") or "The solver was stuck and this digit was revealed."})
        out["route"] = {"run": run, "solver": state.get("tester"), "reveals": state.get("reveals"), "wrong": state.get("wrong"),
                        "editor": final.get("reviewer"), "difficultyReasons": final.get("difficultyReasons"),
                        "techniques": final.get("techniques"), "readinessReasons": final.get("readinessReasons"), "steps": steps}
    return out


def solution(pid):
    """Spoiler. Served only when the review page asks for it explicitly."""
    row = next((r for r in tracker()["puzzles"] if r["id"] == pid), None)
    run = row and row.get("reviewedRun")
    if run and (ROOT / run / "state.json").exists():
        board = read(ROOT / run / "state.json")["solution"]
        return {"id": pid, "grid": ["".join(str(board[f"r{r}c{c}"]) for c in range(1, 10)) for r in range(1, 10)]}
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path == "/api/catalog":
            return self.send_json(catalog())
        for prefix, load in (("/api/puzzle/", design), ("/api/review/", review), ("/api/solution/", solution)):
            if path.startswith(prefix):
                key = path[len(prefix):]
                found = load(key) if SAFE_ID.fullmatch(key) and design(key) else None
                return self.send_json(found if found else {"error": "Not found"}, 200 if found else 404)
        if path in ("/player", "/player/"):
            path = "/player/index.html"
        target = (WEB / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if WEB.resolve() not in target.parents or not target.is_file():
            self.send_response(404)
            self.end_headers()
            return
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(target.suffix, "application/octet-stream"))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/analyze":
            return self.send_json({"error": "Not found"}, 404)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= 1_000_000:
                raise ValueError("Request body must be between 1 byte and 1 MB")
            data = json.loads(self.rfile.read(length))
            seconds = min(float(data.get("seconds", 5)), 10)
            result = engine.analyze(data["puzzle"], seconds=seconds)
            result.pop("solutions", None)
            result.pop("solution", None)
            return self.send_json(result)
        except (ValueError, KeyError, TypeError, engine.InvalidPuzzle) as exc:
            return self.send_json({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=4186)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Sudoku Workshop at http://127.0.0.1:{args.port}  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
