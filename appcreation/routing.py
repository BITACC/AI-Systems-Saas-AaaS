"""Project-local routing based on measured, quality-checked paired trials."""
import argparse
import hashlib
import json
import os
import errno
import tempfile
from pathlib import Path
import re
import sqlite3
import sys
import tomllib

MIN_PAIRS = 5
TARGET_RATIO = 0.80
KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,47}\Z")
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}\Z")
EFFORT = {"low", "medium", "high", "xhigh", "max", "ultra"}
GUARDED = {"architect", "reviewer", "gate"}


def evaluate(rows, baseline, guarded):
    if guarded:
        return baseline, "protected role or consequential task"
    groups = {}
    for case, route, tokens, passed in rows:
        groups.setdefault(route, {})[case] = (tokens, passed)
    base = groups.get(baseline, {})
    eligible = []
    for route, trials in groups.items():
        if route == baseline or not all(passed for _, passed in trials.values()):
            continue
        paired = trials.keys() & base.keys()
        if len(paired) < MIN_PAIRS:
            continue
        old = sum(base[k][0] for k in paired)
        new = sum(trials[k][0] for k in paired)
        wins = sum(trials[k][0] < base[k][0] for k in paired)
        if new <= TARGET_RATIO * old and wins * 5 >= 4 * len(paired):
            eligible.append((new / old, route, len(paired)))
    if eligible:
        ratio, route, count = min(eligible)
        return route, f"{count} matched cases; {1-ratio:.1%} fewer measured tokens"
    return baseline, "baseline retained; insufficient qualifying evidence"


def native_config(root, provider, role):
    directory = root / (".claude" if provider == "claude" else ".codex") / "agents"
    suffix = "md" if provider == "claude" else "toml"
    path = directory / f"app-{role}.{suffix}"
    content = path.read_text(encoding="utf-8")
    if provider == "codex":
        cfg = tomllib.loads(content)
        route = [cfg["model"], cfg["model_reasoning_effort"]]
    else:
        header = content.split("---", 2)[1]
        match = re.search(r"^model:\s*(.+)$", header, re.M)
        if not match:
            raise ValueError("The Claude role needs an explicit model assignment.")
        effort = re.search(r"^effort:\s*(.+)$", header, re.M)
        route = [match[1].strip().strip('"').strip("'"), effort[1].strip().strip('"').strip("'") if effort else ""]
    return json.dumps(route), hashlib.sha256(content.encode()).hexdigest()


def dispatch_agent(root, provider, role, route, base, scope):
    if route == base:
        return f"app-{role}"
    model, effort = json.loads(route)
    fingerprint = hashlib.sha256((scope + route).encode()).hexdigest()[:16]
    name = f"app-{role}-{fingerprint}"
    directory = root / (".claude" if provider == "claude" else ".codex") / "agents"
    suffix = "md" if provider == "claude" else "toml"
    original = (directory / f"app-{role}.{suffix}").read_text(encoding="utf-8")
    if provider == "claude":
        start, header, body = original.split("---", 2)
        header = re.sub(r"^name:.*$", "name: " + name, header, flags=re.M)
        header = re.sub(r"^model:.*$", "model: " + json.dumps(model), header, flags=re.M)
        header = re.sub(r"^effort:.*\n", "", header, flags=re.M)
        if effort:
            header += f"effort: {json.dumps(effort)}\n"
        text = "---".join((start, header, body))
    else:
        text = original
        for key, value in (("name", name), ("model", model), ("model_reasoning_effort", effort)):
            text, count = re.subn(r"^" + key + r"\s*=.*$", key + " = " + json.dumps(value), text, flags=re.M)
            if count != 1:
                raise ValueError(f"Expected one top-level {key} setting in the native agent")
        tomllib.loads(text)
    target = directory / f"{name}.{suffix}"
    if target.exists():
        if target.read_text(encoding="utf-8") != text:
            raise ValueError(f"Existing variant was customized: {target}")
    else:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as out:
            temp = Path(out.name)
            out.write(text)
        try:
            os.link(temp, target)
        except FileExistsError:
            if target.read_text(encoding="utf-8") != text:
                raise ValueError(f"Conflicting variant: {target}")
        except OSError as exc:
            if exc.errno not in (errno.ENOTSUP, errno.EPERM, errno.ENOSYS, errno.EACCES, errno.EXDEV) and getattr(exc, "winerror", None) not in (1, 50):
                raise
            # Exclusive creation preserves customized variants on filesystems without links.
            try:
                with target.open("x", encoding="utf-8") as out:
                    try:
                        out.write(text)
                        out.flush()
                    except OSError:
                        out.close()
                        target.unlink(missing_ok=True)
                        raise
            except FileExistsError:
                if target.read_text(encoding="utf-8") != text:
                    raise ValueError(f"Conflicting variant: {target}")
        finally:
            temp.unlink(missing_ok=True)
    return name


def run(args):
    root = Path(args.project).resolve()
    home = root / "appcreation"
    known = json.loads((home / "models.json").read_text(encoding="utf-8"))
    if args.role not in known or not KEY.fullmatch(args.task):
        raise ValueError("Use an installed role and a short lowercase task identifier.")
    base, revision = native_config(root, args.provider, args.role)
    # A different prompt, skill set or evaluation contract needs fresh comparisons.
    digest = hashlib.sha256(revision.encode())
    native = root / (".claude" if args.provider == "claude" else ".agents") / "skills"
    for directory in (home / "skills", native):
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                digest.update(json.dumps([path.relative_to(root).as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()]).encode())
    scope = json.dumps([args.provider, args.role, args.task, args.risk, args.cohort, digest.hexdigest()])
    db = sqlite3.connect(home / "routing.sqlite3", timeout=10)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS trials (scope TEXT, task_case TEXT, route TEXT, tokens INTEGER, passed INTEGER, PRIMARY KEY(scope,task_case,route))")
            if args.action == "record":
                if not MODEL.fullmatch(args.model) or not args.case.strip():
                    raise ValueError("Provide a model ID and distinct evaluation case ID.")
                effort = args.effort or ""
                allowed = EFFORT if args.provider == "codex" else {"low", "medium", "high", "xhigh", "max"}
                if effort not in allowed and not (args.provider == "claude" and not effort and not json.loads(base)[1]):
                    raise ValueError(f"Supply a supported observed effort for {args.provider}.")
                if args.tokens < 1:
                    raise ValueError("Provide measured positive total tokens including retries.")
                route = json.dumps([args.model, effort])
                key = (scope, args.case, route)
                old = db.execute("SELECT tokens,passed FROM trials WHERE scope=? AND task_case=? AND route=?",key).fetchone()
                value = (args.tokens, int(args.outcome == "pass"))
                if old is None:
                    db.execute("INSERT INTO trials VALUES(?,?,?,?,?)", (*key,*value))
                elif old != value:
                    if args.outcome == "fail":
                        db.execute("UPDATE trials SET tokens=?,passed=0 WHERE scope=? AND task_case=? AND route=?", (args.tokens,*key))
                    else:
                        raise ValueError("Conflicting observation. Keep failed cases or begin a new evaluation cohort.")
            rows = db.execute("SELECT task_case,route,tokens,passed FROM trials WHERE scope=?", (scope,)).fetchall()
        route, reason = evaluate(rows, base, args.role in GUARDED or args.risk == "consequential")
        model, effort = json.loads(route)
        agent = None
        if args.action == "select":
            with db:
                db.execute("BEGIN IMMEDIATE")
                agent = dispatch_agent(root, args.provider, args.role, route, base, scope)
        print(json.dumps({"dispatch_agent":agent, "role":args.role,"task":args.task,"model":model,"effort":effort or None,
                          "override":route != base,"reason":reason,"recorded_cases_and_routes":len(rows)}, indent=2))
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("select", "record"):
        sub = commands.add_parser(name)
        sub.add_argument("project")
        sub.add_argument("--provider",choices=("claude","codex"),required=True)
        for field in ("role","task","cohort"):
            sub.add_argument("--"+field,required=True)
        sub.add_argument("--risk",choices=("routine","standard","consequential"),required=True)
        if name == "record":
            sub.add_argument("--case",required=True)
            sub.add_argument("--model",required=True)
            sub.add_argument("--effort")
            sub.add_argument("--tokens",type=int,required=True)
            sub.add_argument("--outcome",choices=("pass","fail"),required=True)
    run(parser.parse_args())


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        sys.exit(str(exc))
