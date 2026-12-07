#!/usr/bin/env python3
"""Ralph Kanban board — lê .phases/state e serve em 127.0.0.1."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
HTML = HERE / "ralph-board.html"


def fmt_dur(seconds: int | None) -> str:
    if seconds is None or seconds < 0:
        return "—"
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m {s:02d}s"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


def fmt_clock(epoch: int | None) -> str:
    if epoch is None:
        return "—"
    return time.strftime("%d/%m %H:%M:%S", time.localtime(int(epoch)))


def pid_alive(pid: str) -> bool:
    if not str(pid).isdigit():
        return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


WHY_LABEL = {
    "implementacao": "implementação",
    "correcao": "correção",
    "verificador": "verificador",
    "retomada": "retomada após limite",
}


def _agent_row(at: int, phase, cycle, mode: str, why: str, ended: int | None = None) -> dict:
    try:
        phase_n = int(phase)
    except (TypeError, ValueError):
        phase_n = phase
    try:
        cycle_n = int(cycle)
    except (TypeError, ValueError):
        cycle_n = cycle
    return {
        "at": int(at),
        "clock": fmt_clock(int(at)),
        "phase": phase_n,
        "cycle": cycle_n,
        "mode": mode,
        "why": why,
        "label": WHY_LABEL.get(why, why or mode or "agente"),
        "ended": ended,
    }


def read_agents_tsv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = raw.split("\t")
        if len(parts) < 5 or not parts[0].isdigit():
            continue
        rows.append(_agent_row(int(parts[0]), parts[1], parts[2], parts[3], parts[4]))
    return rows


_LOG_AGENT = re.compile(r"phase-(\d+)\.(cycle|verify)-(\d+)\.log$")


def agents_from_logs(repo: Path) -> list[dict]:
    log_dir = repo / ".phases" / "logs"
    if not log_dir.is_dir():
        return []
    rows = []
    for path in log_dir.glob("phase-*.log"):
        match = _LOG_AGENT.search(path.name)
        if not match:
            continue
        st = path.stat()
        born = int(getattr(st, "st_birthtime", st.st_ctime))
        kind, cycle = match.group(2), int(match.group(3))
        if kind == "verify":
            why, mode = "verificador", "verify"
        elif cycle > 1:
            why, mode = "correcao", "impl"
        else:
            why, mode = "implementacao", "impl"
        rows.append(_agent_row(born, int(match.group(1)), cycle, mode, why, int(st.st_mtime)))
    rows.sort(key=lambda row: row["at"])
    return rows


def run_motion(status: str, alive: bool) -> str:
    if status == "finished":
        return "done"
    if status in ("failed", "waiting"):
        return "stopped"
    if status == "running":
        return "running" if alive else "stopped"
    return "running" if alive else "stopped"


def phase_visual(status: str, motion: str) -> str:
    if status == "done":
        return "done"
    if status in ("failed", "incomplete"):
        return "stopped"
    if status == "running":
        return "running" if motion == "running" else "stopped"
    return status


def spec_stop_reason(phases: list) -> str:
    done = [p["num"] for p in phases if p.get("status") == "done"]
    nxt = next((p["num"] for p in phases if p.get("status") not in ("done", "skipped")), None)
    if not done:
        return "registro do ralph parado"
    last = done[-1]
    if nxt is None:
        return f"spec concluiu até a fase {last}. Nenhum ralph no ar."
    return f"spec já concluiu até a fase {last}. Próxima é a fase {nxt}. Nenhum ralph no ar."


def stop_reason(meta: dict, alive: bool, phase_status: str) -> str:
    if phase_status == "failed":
        err = (meta.get("last_error") or "").strip()
        if err:
            return "fase falhou — " + err[:110]
        return "fase falhou"
    if phase_status == "incomplete":
        return "fase incompleta"
    if meta.get("status") == "waiting":
        return meta.get("activity") or "parado no limite de uso"
    if meta.get("status") == "running" and not alive:
        return "parado — o processo do ralph não está mais no ar"
    if meta.get("status") == "failed":
        err = (meta.get("last_error") or "").strip()
        if err:
            return "parado — " + err[:110]
        return "run parou com falha"
    return "parado"


def parse_tsv(path: Path) -> dict:
    meta: dict[str, str] = {}
    phases: dict[str, dict] = {}
    order: list[str] = []
    if not path.is_file():
        return {"meta": meta, "phases": phases, "order": order}
    text = path.read_text(encoding="utf-8", errors="replace")
    for raw in text.splitlines():
        if not raw.strip():
            continue
        parts = raw.split("\t")
        kind = parts[0]
        if kind == "META" and len(parts) >= 3:
            meta[parts[1]] = parts[2]
        elif kind == "PHASE" and len(parts) >= 6:
            num = parts[1]
            if num not in phases:
                order.append(num)
            phases[num] = {
                "num": int(num) if num.isdigit() else num,
                "status": parts[2],
                "attempt": parts[3],
                "gates": parts[4].split(),
                "title": parts[5],
                "tasks": [],
            }
        elif kind == "TASK" and len(parts) >= 5:
            num = parts[1]
            phases.setdefault(
                num,
                {"num": int(num) if num.isdigit() else num, "status": "pending",
                 "attempt": "0", "gates": [], "title": f"Phase {num}", "tasks": []},
            )
            if num not in order:
                order.append(num)
            phases[num]["tasks"].append(
                {"i": int(parts[2]) if parts[2].isdigit() else parts[2],
                 "status": parts[3], "title": parts[4]}
            )
        elif kind == "LIVE" and len(parts) >= 3:
            pass
    return {"meta": meta, "phases": phases, "order": order}


def merge_live(data: dict, live_path: Path) -> None:
    if not live_path.is_file():
        return
    cur = None
    activity = None
    live_tasks: dict[str, str] = {}
    for raw in live_path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = raw.split("\t")
        if not parts:
            continue
        if parts[0] == "PHASE" and len(parts) > 1:
            cur = parts[1]
        elif parts[0] == "ACTIVITY" and len(parts) > 1:
            activity = parts[1]
        elif parts[0] == "LIVE" and len(parts) >= 3:
            live_tasks[parts[1]] = parts[2]
    if activity:
        data["meta"]["activity"] = activity
    if cur and cur in data["phases"]:
        data["meta"]["phase_cur"] = cur
        for task in data["phases"][cur]["tasks"]:
            key = str(task["i"])
            if key in live_tasks and task["status"] != "done":
                task["status"] = live_tasks[key]


def enrich_from_phases_dir(repo: Path, data: dict) -> None:
    phases_dir = repo / ".phases"
    if not phases_dir.is_dir():
        return
    by_num: dict[str, Path] = {}
    man = phases_dir / "manifest.txt"
    if man.is_file():
        for line in man.read_text(encoding="utf-8", errors="replace").splitlines():
            # file|num|title
            bits = line.split("|")
            if len(bits) >= 2:
                by_num[bits[1].strip()] = phases_dir / bits[0].strip()
    if not by_num:
        for p in sorted(phases_dir.glob("*.md")):
            m = re.search(r"(\d+)", p.stem)
            if m:
                by_num[str(int(m.group(1)))] = p

    for num, phase in data["phases"].items():
        path = by_num.get(str(num))
        if not path or not path.is_file():
            continue
        body = path.read_text(encoding="utf-8", errors="replace")
        desc = []
        for line in body.splitlines():
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("- [") or s.startswith("<!--"):
                if desc:
                    break
                continue
            if s.lower().startswith("arquivos"):
                break
            desc.append(s)
            if len(" ".join(desc)) > 220:
                break
        phase["description"] = " ".join(desc)[:280]
        files = []
        for m in re.finditer(r"`([^`]+\.[A-Za-z0-9]+)`", body):
            f = m.group(1)
            if f not in files:
                files.append(f)
            if len(files) >= 6:
                break
        phase["files"] = files
        declared = []
        for m in re.finditer(r"`([^`]*\/[^`]*)`", body):
            f = m.group(1)
            if f not in declared:
                declared.append(f)
        phase["declared"] = declared
        blocks = re.split(r"(?m)^- \[[ xX]\] ", body)[1:]
        for i, task in enumerate(phase["tasks"]):
            if i >= len(blocks):
                break
            task["files"] = []
            for m in re.finditer(r"`([^`]*\/[^`]*)`", blocks[i]):
                f = m.group(1)
                if f not in task["files"]:
                    task["files"].append(f)


_PHASE_HEAD = re.compile(r"^##\s+Phase\s+(\d+)\b", re.I)
_TASK_BOX = re.compile(r"^- \[([ xX])\]\s+")
# Commit do proprio ralph (`feat(phase-N): titulo`) ou commit feito a mao que
# termina em `fase N)`. `wip(phase-N)` fica de fora: e fase incompleta.
_GIT_PHASE = re.compile(r"^feat\(phase-(\d+)\):|fase\s+(\d+)\)\s*$", re.I)


def spec_task_checks(repo: Path, input_rel: str) -> dict[str, list[bool]]:
    if not input_rel or input_rel.startswith(("/", "\\")) or ".." in Path(input_rel).parts:
        return {}
    path = (repo / input_rel).resolve()
    try:
        path.relative_to(repo.resolve())
    except ValueError:
        return {}
    if not path.is_file():
        return {}
    current: str | None = None
    out: dict[str, list[bool]] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        head = _PHASE_HEAD.match(line.strip())
        if head:
            current = str(int(head.group(1)))
            out.setdefault(current, [])
            continue
        box = _TASK_BOX.match(line.strip())
        if box and current is not None:
            out[current].append(box.group(1).lower() == "x")
    return out


def git_phase_spans(repo: Path) -> dict[str, tuple[int, int]]:
    """Começo e fim de cada fase pelo git. O fim é o commit da fase:
    `feat(phase-N): ...` do ralph ou um commit terminado em `fase N)`.
    O começo é o fim da fase anterior — não o relógio do run que morreu."""
    try:
        out = subprocess.check_output(
            ["git", "log", "--format=%ct\t%H\t%s"],
            cwd=repo,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return {}
    ends: dict[str, tuple[int, str]] = {}
    for line in out.splitlines():
        ts, _, rest = line.partition("\t")
        sha, _, subject = rest.partition("\t")
        match = _GIT_PHASE.search(subject.strip())
        if not match or not ts.isdigit() or not sha:
            continue
        ends.setdefault(str(int(match.group(1) or match.group(2))), (int(ts), sha))
    if not ends:
        return {}
    order = sorted(ends, key=lambda n: int(n))
    first_sha = ends[order[0]][1]
    try:
        parent = subprocess.check_output(
            ["git", "log", "-1", "--format=%ct", f"{first_sha}^"],
            cwd=repo,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        first_start = int(parent) if parent.isdigit() else ends[order[0]][0]
    except (subprocess.CalledProcessError, FileNotFoundError, OSError, ValueError):
        first_start = ends[order[0]][0]
    spans: dict[str, tuple[int, int]] = {}
    prev_end = first_start
    for num in order:
        end = ends[num][0]
        start = prev_end if prev_end <= end else end
        spans[num] = (start, end)
        prev_end = end
    return spans


def apply_spec_progress(repo: Path, data: dict) -> dict[str, tuple[int, int]]:
    """Quando o processo do ralph morreu, o run.tsv fica parado no último
    ciclo. O spec (caixas [x]) e o git é que dizem até onde o trabalho foi."""
    meta = data["meta"]
    checks = spec_task_checks(repo, meta.get("input", ""))
    spans = git_phase_spans(repo)
    if not checks:
        return spans
    moved = False
    for num, phase in data["phases"].items():
        key = str(int(num)) if str(num).isdigit() else str(num)
        flags = checks.get(key) or []
        if not flags:
            continue
        for i, task in enumerate(phase.get("tasks") or []):
            if i < len(flags) and flags[i]:
                if task["status"] != "done":
                    moved = True
                task["status"] = "done"
        if all(flags):
            if phase["status"] != "done":
                moved = True
            phase["status"] = "done"
            phase["gates"] = ["pass", "pass", "pass", "pass"]
        elif phase["status"] == "failed":
            phase["status"] = "pending"
            moved = True
    if moved:
        meta["spec_ahead"] = "1"
    return spans


def dirty_paths(repo: Path) -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=repo,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return []
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        paths.append(path)
    return paths


def _path_hit(declared: str, dirty: str) -> bool:
    left = declared.replace("\\", "/").lstrip("./")
    right = dirty.replace("\\", "/").lstrip("./")
    return left == right or right.endswith("/" + left) or left.endswith("/" + right)


def mark_running_from_tree(data: dict, dirty: list[str]) -> str | None:
    """A fase aberta cujos arquivos estão sujos está em execução, mesmo
    sem o processo do ralph (o run.tsv antigo não vê esse trabalho)."""
    if not dirty:
        return None
    for num in data["order"]:
        phase = data["phases"][num]
        if phase.get("status") in ("done", "skipped"):
            continue
        declared = phase.get("declared") or []
        if not any(_path_hit(f, d) for f in declared for d in dirty):
            continue
        phase["status"] = "running"
        for task in phase.get("tasks") or []:
            files = task.get("files") or []
            if files and any(_path_hit(f, d) for f in files for d in dirty):
                if task.get("status") != "done":
                    task["status"] = "running"
        return str(int(num)) if str(num).isdigit() else str(num)
    return None


def build_state(repo: Path) -> dict:
    run = repo / ".phases" / "state" / "run.tsv"
    live = repo / ".phases" / "state" / "live.tsv"
    if not run.is_file():
        return {"ok": True, "idle": True, "phases": [], "agents": [], "counts": {
            "done_phases": 0, "total_phases": 0, "done_tasks": 0, "total_tasks": 0, "pct": 0
        }, "meta": {}, "run": {"motion": "idle"}}
    data = parse_tsv(run)
    merge_live(data, live)
    enrich_from_phases_dir(repo, data)
    now = int(time.time())
    meta = data["meta"]
    started = int(meta["started"]) if meta.get("started", "").isdigit() else None
    ended = int(meta["ended"]) if meta.get("ended", "").isdigit() else None
    alive = pid_alive(meta.get("pid", ""))
    motion = run_motion(meta.get("status", ""), alive)
    spans: dict[str, tuple[int, int]] = {}
    if not alive:
        spans = apply_spec_progress(repo, data)
    tree_phase = mark_running_from_tree(data, dirty_paths(repo))
    tree_start = None
    if tree_phase:
        motion = "running"
        meta["tree_phase"] = tree_phase
        meta["activity"] = f"fase {tree_phase} na árvore de trabalho"
        prevs = [int(n) for n in spans if n.isdigit() and int(n) < int(tree_phase)]
        if prevs:
            tree_start = spans[str(max(prevs))][1]
    if motion == "stopped" and ended is None:
        ended = int(run.stat().st_mtime)
    agents = [] if meta.get("spec_ahead") else read_agents_tsv(repo / ".phases" / "state" / "agents.tsv")
    if not meta.get("spec_ahead") and not agents:
        agents = agents_from_logs(repo)
    by_phase: dict[str, list[dict]] = {}
    for agent in agents:
        by_phase.setdefault(str(agent["phase"]), []).append(agent)
    fresh_cutoff = now - 20
    last_agent = agents[-1] if agents else None
    if last_agent is not None:
        last_agent = dict(last_agent)
        last_agent["fresh"] = motion == "running" and last_agent["at"] >= fresh_cutoff

    phases = []
    done_p = done_t = total_t = 0
    for num in data["order"]:
        p = data["phases"][num]
        total_t += len(p["tasks"])
        done_t += sum(1 for t in p["tasks"] if t["status"] == "done")
        if p["status"] == "done":
            done_p += 1
        tkey = f"tdur_{num}"
        skey = f"tstart_{num}"
        t0 = int(meta[skey]) if meta.get(skey, "").isdigit() else None
        if meta.get(tkey, "").isdigit():
            dur = int(meta[tkey])
            t1 = (t0 + dur) if t0 is not None else None
        elif p["status"] == "running" and t0 is not None and motion == "running":
            dur = now - t0
            t1 = None
        elif p["status"] == "running" and t0 is not None:
            dur = (ended or now) - t0
            t1 = ended
        elif p["status"] == "running" and started is not None:
            dur = now - started
            t0 = started
            t1 = None if motion == "running" else ended
        else:
            dur = None
            t1 = None
        key = str(int(num)) if str(num).isdigit() else str(num)
        span = spans.get(key)
        if meta.get("spec_ahead") and p["status"] == "done" and span:
            t0, t1 = span
            dur = max(0, t1 - t0)
        if tree_phase and key == tree_phase:
            t0 = tree_start if tree_start is not None else now
            t1 = None
            dur = max(0, now - t0)
            p["tree"] = True
        visual = phase_visual(p["status"], motion)
        p["visual"] = visual
        p["duration"] = fmt_dur(dur)
        p["duration_s"] = dur
        p["t0"] = t0
        p["t1"] = t1
        p["started_clock"] = fmt_clock(t0) if t0 is not None else None
        phase_agents = by_phase.get(str(num), [])
        p["agents"] = phase_agents
        p["agent_count"] = len(phase_agents)
        if phase_agents:
            p["last_agent"] = phase_agents[-1]
        if visual == "stopped":
            p["stop_reason"] = stop_reason(meta, alive, p["status"])
        if str(meta.get("phase_cur")) == str(num):
            p["activity"] = meta.get("activity") or ""
        phases.append(p)
    total_p = len(phases) or 1
    pct = round(100 * done_t / total_t) if total_t else round(100 * done_p / total_p)
    run_t0 = started if started is not None else now
    if motion == "running":
        run_t1 = None
    else:
        run_t1 = ended
    if meta.get("spec_ahead") and not tree_phase:
        timed = [p for p in phases if p.get("t0") and p.get("t1")]
        if timed:
            run_t0 = timed[0]["t0"]
            run_t1 = timed[-1]["t1"]
    if tree_phase:
        active = next((p for p in phases if p.get("tree")), None)
        if active and active.get("t0"):
            run_t0 = active["t0"]
            run_t1 = None
    return {
        "ok": True,
        "idle": False,
        "now": now,
        "meta": meta,
        "phases": phases,
        "agents": agents[-8:],
        "run": {
            "motion": motion,
            "alive": alive,
            "tree_phase": tree_phase or "",
            "status": meta.get("status") or "",
            "started": run_t0,
            "started_clock": fmt_clock(run_t0),
            "ended": run_t1,
            "ended_clock": fmt_clock(run_t1) if run_t1 else None,
            "agents_total": len(agents),
            "last_agent": last_agent,
            "stop_reason": (
                spec_stop_reason(phases)
                if meta.get("spec_ahead") and motion == "stopped"
                else (stop_reason(meta, alive, "") if motion == "stopped" else "")
            ),
        },
        "counts": {
            "done_phases": done_p,
            "total_phases": len(phases),
            "done_tasks": done_t,
            "total_tasks": total_t,
            "pct": pct,
        },
    }


def make_handler(repo: Path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                self._send(200, HTML.read_bytes(), "text/html; charset=utf-8")
                return
            if path == "/state.json":
                payload = json.dumps(build_state(repo), ensure_ascii=False).encode("utf-8")
                self._send(200, payload, "application/json; charset=utf-8")
                return
            self._send(404, b"not found", "text/plain")

    return Handler


def main() -> int:
    ap = argparse.ArgumentParser(description="Ralph Kanban board (127.0.0.1)")
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--port", type=int, default=int(os.environ.get("RALPH_BOARD_PORT", "3847")))
    ap.add_argument("--once", action="store_true", help="imprime state.json e sai")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if args.once:
        print(json.dumps(build_state(repo), ensure_ascii=False, indent=2))
        return 0
    if not HTML.is_file():
        raise SystemExit(f"faltando {HTML}")
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(repo))
    print(f"RALPH board  http://127.0.0.1:{args.port}  repo={repo}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
