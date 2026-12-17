"""DAG Board with sidecar flock + SHA-256 CAS + atomic replace, plus lock-free Maildir inbox."""

import fcntl
import hashlib
import json
import os
import tempfile
import time
import uuid

from .contracts import ToolResult, resolve_state_dir, validate_message_envelope


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fsync_dir(path: str) -> None:
    try:
        dfd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass


def _atomic_write(path: str, content: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent, prefix=f".{os.path.basename(path)}.tmp.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        _fsync_dir(parent)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _parse_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for l in lines:
        if (
            l.startswith("|")
            and not l.startswith("| TaskID")
            and not l.startswith("| :---")
        ):
            rows.append([c.strip() for c in l.strip().strip("|").split("|")])
    return rows


def board_op(
    repo_root: str, sub: str, args: list[str], expected_hash: str | None = None
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    board_path = os.path.join(state_dir, "board.md")
    if not os.path.exists(board_path):
        return ToolResult(
            ok=False, error_code="BOARD_MISSING", data=f"{board_path} not found"
        )

    lock_path = os.path.join(state_dir, ".board.lock")
    with open(lock_path, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        with open(board_path, "rb") as bf:
            raw = bf.read()
        cur_hash = _sha256_bytes(raw)
        if expected_hash and expected_hash != cur_hash:
            return ToolResult(
                ok=False,
                error_code="CAS_CONFLICT",
                retryable=True,
                data={"expected": expected_hash, "actual": cur_hash},
            )

        lines = raw.decode("utf-8").splitlines()
        if sub == "hash":
            return ToolResult(ok=True, data={"hash": cur_hash})

        if sub == "list":
            return ToolResult(
                ok=True, data={"hash": cur_hash, "rows": _parse_rows(lines)}
            )

        if sub == "ready":
            rows = _parse_rows(lines)
            done_ids = {
                r[0].strip("`")
                for r in rows
                if len(r) >= 10 and r[9].strip("`") == "done"
            }
            ready = []
            for r in rows:
                if len(r) < 10 or r[9].strip("`") not in {
                    "todo",
                    "pending",
                }:
                    continue
                deps_col = r[13] if len(r) >= 14 else ""
                deps = [
                    d.strip()
                    for d in deps_col.split(",")
                    if d.strip() and d.strip() != "-"
                ]
                if all(d in done_ids for d in deps):
                    ready.append(r[0].strip("`"))
            return ToolResult(ok=True, data={"ready": ready, "hash": cur_hash})

        if sub == "add":
            if len(args) < 5:
                return ToolResult(
                    ok=False,
                    error_code="INVALID_ARGS",
                    data="Usage: board add <TaskID> <Owner> <Tier> <Objective> <AcceptanceCriteria> [depends_on]",
                )
            tid, owner, tier, obj, crit = [
                " ".join(a.replace("|", "/").splitlines()).strip() for a in args[:5]
            ]
            existing_ids = {r[0].strip("`") for r in _parse_rows(lines) if r}
            if tid in existing_ids:
                return ToolResult(ok=False, error_code="DUPLICATE_TASK_ID", data=tid)
            deps = (
                " ".join(args[5].replace("|", "/").splitlines()).strip()
                if len(args) > 5
                else "-"
            )
            # Ensure header has DependsOn if new board
            hdr_idx = next(
                (i for i, ln in enumerate(lines) if ln.startswith("| TaskID")), None
            )
            if hdr_idx is not None and "DependsOn" not in lines[hdr_idx]:
                lines[hdr_idx] = lines[hdr_idx].rstrip() + " DependsOn |"
                if hdr_idx + 1 < len(lines):
                    lines[hdr_idx + 1] = lines[hdr_idx + 1].rstrip() + " :--- |"
            row = f"| `{tid}` | {owner} | {tier} | Cloud | {obj} | Plan -> Do -> Check | 15 | Acceptance criteria verified | P1 | `pending` | `{owner.lower().replace(' ', '-')}` | {crit} | pending | {deps} |"
            lines.append(row)
            new_txt = "\n".join(lines) + "\n"
            _atomic_write(board_path, new_txt)
            return ToolResult(
                ok=True,
                data={"task_id": tid, "hash": _sha256_bytes(new_txt.encode("utf-8"))},
            )

        if sub == "done":
            if len(args) < 2:
                return ToolResult(
                    ok=False,
                    error_code="INVALID_ARGS",
                    data="Usage: board done <TaskID> <Outcome>",
                )
            tid, outcome = (
                args[0],
                " ".join(args[1].replace("|", "/").splitlines()).strip(),
            )
            updated = False
            new_lines = []
            for l in lines:
                if l.startswith((f"| `{tid}` ", f"| {tid} ")):
                    cols = [c.strip() for c in l.strip().strip("|").split("|")]
                    if len(cols) >= 13:
                        cols[9] = "`done`"
                        cols[10] = "`released`"
                        cols[12] = outcome
                        l = "| " + " | ".join(cols) + " |"
                        updated = True
                new_lines.append(l)
            if not updated:
                return ToolResult(ok=False, error_code="TASK_NOT_FOUND", data=tid)
            new_txt = "\n".join(new_lines) + "\n"
            _atomic_write(board_path, new_txt)
            return ToolResult(
                ok=True,
                data={"task_id": tid, "hash": _sha256_bytes(new_txt.encode("utf-8"))},
            )

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)


def send_typed_message(
    repo_root: str,
    from_hero: str,
    to_hero: str,
    msg_type: str,
    task_id: str,
    body: str,
    reply_needed: bool = False,
    thread_id: str = "",
    reply_to: str | None = None,
    ttl_s: int = 60,
) -> ToolResult:
    for h in (from_hero, to_hero):
        if not h or "/" in h or "\\" in h or ".." in h:
            return ToolResult(ok=False, error_code="INVALID_HERO", data=h)
    msg_id = f"{time.time_ns()}.{os.getpid()}.{uuid.uuid4().hex[:8]}"
    env = {
        "msg_id": msg_id,
        "ts": round(time.time(), 3),
        "from_hero": from_hero,
        "to_hero": to_hero,
        "type": msg_type,
        "task_id": task_id,
        "thread_id": thread_id or f"thr-{msg_id}",
        "reply_to": reply_to,
        "reply_needed": reply_needed,
        "ttl_s": ttl_s,
        "escalated": False,
        "body": body,
    }
    ok, errs = validate_message_envelope(env)
    if not ok:
        return ToolResult(ok=False, error_code="INVALID_MESSAGE_SCHEMA", data=errs)

    state_dir = resolve_state_dir(repo_root)
    base = os.path.join(state_dir, "inbox", to_hero)
    for d in ("tmp", "new", "cur"):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    fname = f"{msg_id}.json"
    tmp_p = os.path.join(base, "tmp", fname)
    new_p = os.path.join(base, "new", fname)
    with open(tmp_p, "w", encoding="utf-8") as f:
        json.dump(env, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_p, new_p)
    return ToolResult(ok=True, data=env)


def deliver_pending_mail(repo_root: str, now_ts: float | None = None) -> ToolResult:
    """Orchestrator mail delivery between turns + escalation of unanswered blockers to Cap."""
    state_dir = resolve_state_dir(repo_root)
    inbox_root = os.path.join(state_dir, "inbox")
    if not os.path.isdir(inbox_root):
        return ToolResult(ok=True, data={"delivered": [], "escalated": []})

    lock_path = os.path.join(state_dir, ".inbox.lock")
    now = now_ts if now_ts is not None else time.time()
    delivered = []
    escalated = []
    with open(lock_path, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        for hero in sorted(os.listdir(inbox_root)):
            new_dir = os.path.join(inbox_root, hero, "new")
            cur_dir = os.path.join(inbox_root, hero, "cur")
            if not os.path.isdir(new_dir):
                continue
            os.makedirs(cur_dir, exist_ok=True)
            for fn in sorted(os.listdir(new_dir)):
                if not fn.endswith(".json"):
                    continue
                src = os.path.join(new_dir, fn)
                dst = os.path.join(cur_dir, fn)
                try:
                    os.replace(src, dst)
                    with open(dst, encoding="utf-8") as f:
                        env = json.load(f)
                except (OSError, json.JSONDecodeError):
                    continue
                delivered.append(env)

            # Scan cur/ for blockers or expired reply_needed asks not yet escalated
            for fn in sorted(os.listdir(cur_dir)):
                if not fn.endswith(".json"):
                    continue
                p = os.path.join(cur_dir, fn)
                try:
                    with open(p, encoding="utf-8") as f:
                        env = json.load(f)
                except (OSError, json.JSONDecodeError):
                    continue
                expired = bool(
                    env.get("reply_needed")
                    and (now - float(env.get("ts", now))) >= float(env.get("ttl_s", 60))
                )
                if (
                    (env.get("type") == "blocker" or expired)
                    and hero != "cap"
                    and not env.get("escalated")
                ):
                    esc = send_typed_message(
                        repo_root,
                        from_hero=env.get("from_hero", hero),
                        to_hero="cap",
                        msg_type="blocker",
                        task_id=env.get("task_id", "unknown"),
                        body=f"Escalated {env.get('type')} from {env.get('from_hero')}->{hero}: {env.get('body')}",
                        reply_needed=True,
                        thread_id=env.get("thread_id", ""),
                        reply_to=env.get("msg_id"),
                    )
                    if esc.ok:
                        escalated.append(esc.data)
                    env["escalated"] = True
                    _atomic_write(p, json.dumps(env, indent=2))
    return ToolResult(ok=True, data={"delivered": delivered, "escalated": escalated})


def inbox_op(repo_root: str, sub: str, hero: str, message: str = "") -> ToolResult:
    if not hero or "/" in hero or "\\" in hero or ".." in hero:
        return ToolResult(ok=False, error_code="INVALID_HERO", data=hero)
    state_dir = resolve_state_dir(repo_root)
    base = os.path.join(state_dir, "inbox", hero)
    for d in ("tmp", "new", "cur"):
        os.makedirs(os.path.join(base, d), exist_ok=True)

    if sub == "send":
        try:
            payload = json.loads(message) if message.strip().startswith("{") else None
        except json.JSONDecodeError:
            payload = None
        if not isinstance(payload, dict):
            return ToolResult(
                ok=False,
                error_code="INVALID_MESSAGE_SCHEMA",
                data="Message must be JSON with from_hero, to_hero, type, task_id, reply_needed, body",
            )
        return send_typed_message(
            repo_root,
            from_hero=str(payload.get("from_hero", "")),
            to_hero=str(payload.get("to_hero", hero)),
            msg_type=str(payload.get("type", "")),
            task_id=str(payload.get("task_id", "")),
            body=str(payload.get("body", "")),
            reply_needed=bool(payload.get("reply_needed")),
            thread_id=str(payload.get("thread_id", "")),
            reply_to=payload.get("reply_to"),
            ttl_s=int(payload.get("ttl_s", 60)),
        )

    if sub == "deliver":
        return deliver_pending_mail(repo_root)

    if sub == "list":
        files = sorted(os.listdir(os.path.join(base, "new")))
        return ToolResult(ok=True, data={"hero": hero, "new": files})

    if sub == "ack":
        if not message or "/" in message or "\\" in message or ".." in message:
            return ToolResult(ok=False, error_code="INVALID_MSG_ID", data=message)
        lock_path = os.path.join(state_dir, ".inbox.lock")
        with open(lock_path, "a+", encoding="utf-8") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            src = os.path.join(base, "new", message)
            dst = os.path.join(base, "cur", message)
            if os.path.exists(src):
                os.replace(src, dst)
                return ToolResult(ok=True, data={"hero": hero, "acked": message})
            if os.path.exists(dst):
                return ToolResult(ok=True, data={"hero": hero, "acked": message})
        return ToolResult(ok=False, error_code="MSG_NOT_FOUND", data=message)

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
