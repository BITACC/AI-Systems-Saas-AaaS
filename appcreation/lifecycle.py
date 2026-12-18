"""Record acceptance, gate a release and track its outcome. Python 3.11+."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import sys
import uuid
import assurance
from hook_process import require_stopped, run_hook


def required(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {label}")
    return value


def local(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Path outside project: {name}")
    return path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def command(value):
    if not isinstance(value, list) or not value or not all(isinstance(s, str) and s for s in value):
        raise ValueError("Commands require a nonempty argv array")


def validate(plan):
    if not isinstance(plan, dict):
        raise ValueError("Release profile must be an object")
    timeout = plan.get("hook_timeout_seconds", 300)
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise ValueError("hook_timeout_seconds must be an integer from 1 to 3600")
    for key in ("capability", "owner", "revision", "artifact", "environment", "hypothesis", "decision_ref"):
        required(plan.get(key), key)
    metric = plan.get("metric")
    if not isinstance(metric, dict):
        raise ValueError("metric must be an object")
    required(metric["name"], "metric name and unit")
    if metric["direction"] not in ("at-least", "at-most"):
        raise ValueError("Invalid metric direction")
    for key in ("baseline", "target"):
        if type(metric[key]) not in (int, float) or not math.isfinite(metric[key]):
            raise ValueError(f"Invalid {key}")
    criteria = plan["criteria"]
    if not isinstance(criteria, list) or not criteria:
        raise ValueError("Define acceptance criteria")
    ids = set()
    for item in criteria:
        if not isinstance(item, dict):
            raise ValueError("Each criterion must be an object")
        cid = required(item["id"], "criterion ID")
        if cid in ids:
            raise ValueError(f"Duplicate criterion: {cid}")
        ids.add(cid)
        required(item["promise"], "observable result")
        command(item["check"])
    for key in ("deploy", "smoke", "recover", "verify_recovery"):
        command(plan[key])


def ledger(root):
    directory = local(root, "appcreation/evidence")
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(local(root, "appcreation/evidence/lifecycle.sqlite3"), timeout=15)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, version INTEGER NOT NULL, state TEXT NOT NULL,
            target TEXT NOT NULL, plan TEXT NOT NULL, artifact TEXT NOT NULL, sha TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_rollout ON runs(target)
            WHERE state IN ('releasing','recovering','interrupted');
        CREATE TABLE IF NOT EXISTS events (
            sequence INTEGER PRIMARY KEY, run TEXT NOT NULL, utc TEXT NOT NULL,
            kind TEXT NOT NULL, detail TEXT NOT NULL
        );
    """)
    with db:
        db.execute("BEGIN IMMEDIATE")
        for table, field in (("runs", "seal"), ("events", "hash")):
            if field not in {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {field} TEXT")
    return db


def event(db, run, kind, detail):
    db.execute("UPDATE runs SET seal=seal WHERE id=?", (run,))
    row = get(db, run)
    tail = db.execute("SELECT hash FROM events WHERE run=? ORDER BY sequence DESC LIMIT 1", (run,)).fetchone()
    previous = tail["hash"] if tail else assurance.fingerprint(assurance.subject(row))
    utc = datetime.now(timezone.utc).isoformat()
    value = assurance.fingerprint([previous, {"utc": utc, "kind": kind, "detail": detail}])
    db.execute("INSERT INTO events(run,utc,kind,detail,hash) VALUES (?,?,?,?,?)",
               (run, utc, kind, json.dumps(detail), value))
    db.execute("UPDATE runs SET seal=? WHERE id=?", (assurance.fingerprint([value, row["state"]]), run))


def transition(db, run, before, after, detail):
    with db:
        changed = db.execute("UPDATE runs SET state=? WHERE id=? AND state=?", (after, run, before))
        if changed.rowcount != 1:
            raise ValueError(f"Run must be in state {before}")
        event(db, run, after, detail)


@contextmanager
def rollout_lock(root, target):
    key = hashlib.sha256(target.encode()).hexdigest()
    with local(root, f"appcreation/evidence/{key}.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def execute(db, row, root, kind, argv, *, restoring=False):
    artifact = local(root, row["artifact"])
    plan = json.loads(row["plan"])
    timeout = plan.get("hook_timeout_seconds", 300)
    env = dict(os.environ, APPCREATION_ARTIFACT=str(artifact), APPCREATION_SHA256=row["sha"],
               APPCREATION_ENVIRONMENT=row["target"], APPCREATION_RUN=row["id"],
               APPCREATION_REVISION=plan["revision"], APPCREATION_MODE=plan.get("mode", "protected"),
               APPCREATION_STATE_DIR=str(root / "appcreation/evidence" / ("state-" + hashlib.sha256(row["target"].encode()).hexdigest())),
               PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONSTARTUP", None)
    try:
        if not restoring and digest(artifact) != row["sha"]:
            with db:
                event(db, row["id"], kind, {"error": "Artifact digest changed"})
            return False
        directory = assurance.check_inputs(root, row, plan, recovery=restoring)
        with tempfile.TemporaryDirectory(prefix="appcreation-hook-") as temp:
            workspace = Path(temp)
            for name, expected in plan["_assurance"]["hooks"].items():
                target = workspace / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(directory / name, target)
                if digest(target) != expected:
                    raise ValueError(f"Frozen hook changed: {name}")
            env["APPCREATION_PROJECT"] = temp
            script = workspace / argv[1]
            loader = ("import os,runpy,sys; sys.exit(1) if sys.stdin.buffer.read(1)!=b'1' else None; "
                      "sys.argv=sys.argv[1:]; p=sys.argv[0]; "
                      "sys.path.extend([os.path.dirname(p),os.getcwd()]); runpy.run_path(p,run_name='__main__')")
            code = run_hook([sys.executable, "-I", "-B", "-c", loader, str(script), *argv[2:]],
                            cwd=workspace, env=env, timeout=timeout,
                            marker=artifact.parent / "active-hook.json")
    except subprocess.TimeoutExpired:
        with db:
            event(db, row["id"], kind, {"timeout_seconds": timeout})
        return False
    except (OSError, ValueError) as exc:
        with db:
            event(db, row["id"], kind, {"launch_error": str(exc)})
        return False
    with db:
        event(db, row["id"], kind, {"exit_code": code})
    return code == 0


def start(db, root, profile, config):
    plan = json.loads(local(root, profile).read_text(encoding="utf-8-sig"))
    validate(plan)
    if "_assurance" in plan:
        raise ValueError("_assurance is reserved for generated evidence")
    assurance.admission(plan, config)
    source = local(root, plan["artifact"])
    run = uuid.uuid4().hex
    copy = local(root, Path("appcreation/evidence") / run / source.name)
    copy.parent.mkdir()
    shutil.copyfile(source, copy)
    sha = digest(copy)
    plan["_assurance"] = {"hooks": assurance.freeze(root, copy.parent / "hooks", plan),
                          "python": digest(Path(sys.executable)), "policy": assurance.fingerprint(config),
                          "protected_policy": config}
    assurance.verify_revision(root, plan)
    with db:
        db.execute("INSERT INTO runs(id,version,state,target,plan,artifact,sha) VALUES (?,2,'checking',?,?,?,?)",
                   (run, plan["environment"], json.dumps(plan), str(copy.relative_to(root)), sha))
        event(db, run, "created", {"sha256": sha})
    print(run, flush=True)
    row = get(db, run)
    passed = all(execute(db, row, root, item["id"], item["check"]) for item in plan["criteria"])
    transition(db, run, "checking", "verified" if passed else "hold", {})
    assurance.checkpoint(config, assurance.record(db, get(db, run)), publish=True)
    return 0 if passed else 1


def get(db, run):
    row = db.execute("SELECT * FROM runs WHERE id=?", (run,)).fetchone()
    if row is None:
        raise ValueError("Unknown run")
    return row


def recovery(db, row, root, before, detail):
    run = row["id"]
    plan = json.loads(row["plan"])
    transition(db, run, before, "recovering", detail)
    ok = execute(db, row, root, "recover", plan["recover"], restoring=True)
    ok = ok and execute(db, row, root, "verify_recovery", plan["verify_recovery"], restoring=True)
    transition(db, run, "recovering", "recovered" if ok else "interrupted", {})
    return 0 if ok else 1


def verify_approval(config, row, data):
    if not config:
        return
    for index, event_data in enumerate(data["events"]):
        if event_data["kind"] == "approved" and "proofs" in event_data["detail"]:
            detail = event_data["detail"]
            message = assurance.challenge(row, detail["review"], assurance.fingerprint(data["events"][:index]))
            assurance.verify_signatures(config, message, detail["proofs"])
            return
    raise ValueError("Missing authenticated approval")


def workflow(args):
    root = Path(args.project).resolve(strict=True)
    config = assurance.policy(root)
    with closing(ledger(root)) as db:
        if args.action == "start":
            return start(db, root, args.profile, config)
        row = get(db, args.run)
        run = row["id"]
        plan = json.loads(row["plan"])
        data = assurance.record(db, row)
        if row["version"] != 2 and args.action != "show":
            raise ValueError("Historical run is read-only. Start a new run for verified hooks and approvals.")
        if row["version"] == 2:
            if (plan.get("mode", "protected") == "protected" and args.action in ("recover", "show", "archive")
                    and assurance.fingerprint(config) != plan["_assurance"]["policy"]):
                config = assurance.historical_policy(plan, config, data)
            assurance.admission(plan, config)
        anchored = assurance.checkpoint(config, data, publish=False)
        if args.action == "show":
            if args.require_anchor and not anchored:
                raise ValueError("No matching independently retained checkpoint for this record")
            label = "matches configured archive" if anchored else "local evidence; no independent attestation"
            print(json.dumps(dict(data, assurance_level=label), indent=2))
        elif args.action == "archive":
            if not config and not os.environ.get("APPCREATION_REHEARSAL_ARCHIVE"):
                raise ValueError("Configure protected archive policy first")
        elif args.action in ("challenge", "approve"):
            if row["state"] != "verified":
                raise ValueError("Approval requires verified acceptance")
            assurance.check_inputs(root, row, plan)
            review = required(args.review, "review reference")
            message = assurance.challenge(row, review, assurance.fingerprint(data["events"]))
            if args.action == "challenge":
                print(assurance.canonical(message).decode())
                return 0
            detail = {"review": review, "mode": plan.get("mode", "protected")}
            if config:
                if not args.proofs:
                    raise ValueError("Protected approval requires signed submitter and reviewer proofs")
                proofs = json.loads(Path(args.proofs).read_bytes())
                assurance.verify_signatures(config, message, proofs)
                detail["proofs"] = proofs
            else:
                detail["rehearsal_label"] = required(args.approver, "rehearsal operator label")
            transition(db, run, "verified", "approved", detail)
        elif args.action == "release":
            if row["state"] != "approved":
                raise ValueError("Run must be approved")
            assurance.check_inputs(root, row, plan)
            if config:
                if data["events"][-1]["kind"] != "approved" or not anchored:
                    raise ValueError("Promotion requires an exact archived approval checkpoint")
                verify_approval(config, row, data)
            if digest(local(root, row["artifact"])) != row["sha"]:
                raise ValueError("Artifact digest changed")
            with rollout_lock(root, row["target"]):
                assurance.verify_revision(root, plan)
                newer_release = db.execute("""
                    SELECT 1 FROM runs newer
                    JOIN events live ON live.run=newer.id AND live.kind='live'
                    WHERE newer.target=? AND live.sequence >
                        (SELECT MIN(sequence) FROM events WHERE run=?)
                    LIMIT 1
                """, (row["target"], run)).fetchone()
                if newer_release:
                    raise ValueError("The target changed after this candidate was prepared. Start a fresh run.")
                transition(db, run, "approved", "releasing", {})
                if execute(db, row, root, "deploy", plan["deploy"]) and execute(db, row, root, "smoke", plan["smoke"]):
                    transition(db, run, "releasing", "live", {})
                    assurance.checkpoint(config, assurance.record(db, get(db, run)), publish=True)
                    return 0
                recovery(db, row, root, "releasing", {"reason": "deploy or journey failed"})
                assurance.checkpoint(config, assurance.record(db, get(db, run)), publish=True)
                return 1
        elif args.action == "recover":
            verify_approval(config, row, data)
            if row["state"] not in ("releasing", "recovering", "interrupted"):
                raise ValueError("Manual recovery requires an unfinished rollout")
            with rollout_lock(root, row["target"]):
                require_stopped(local(root, row["artifact"]).parent / "active-hook.json")
                code = recovery(db, row, root, row["state"], {"operator_ref": required(args.reference, "reference")})
                assurance.checkpoint(config, assurance.record(db, get(db, run)), publish=True)
                return code
        elif args.action == "outcome":
            if not math.isfinite(args.value):
                raise ValueError("Supply a finite observed value")
            metric = plan["metric"]
            met = args.value >= metric["target"] if metric["direction"] == "at-least" else args.value <= metric["target"]
            if not met and args.decision == "expand":
                required(args.rationale, "rationale for expanding below target")
            transition(db, run, "live", "reviewed",
                       {"observed": args.value, "target_met": met, "decision": args.decision, "rationale": args.rationale,
                        "owner": required(args.owner, "owner"), "evidence": required(args.reference, "reference")})
        if args.action != "show":
            assurance.checkpoint(config, assurance.record(db, get(db, run)), publish=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("start").add_argument("profile")
    for name in ("challenge", "approve", "release", "recover", "outcome", "show", "archive"):
        action = actions.add_parser(name)
        action.add_argument("run")
        if name == "show":
            action.add_argument("--require-anchor", action="store_true")
        if name == "approve":
            action.add_argument("--approver", help="Local rehearsal label")
            action.add_argument("--proofs", help="JSON file containing protected approval signatures")
        if name in ("challenge", "approve"):
            action.add_argument("--review", required=True)
        if name in ("recover", "outcome"):
            action.add_argument("--reference", required=True)
        if name == "outcome":
            action.add_argument("--rationale")
            action.add_argument("--owner", required=True)
            action.add_argument("--value", type=float, required=True)
            action.add_argument("--decision", choices=("expand", "continue", "correct", "retire"), required=True)
    return workflow(parser.parse_args())


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyError as exc:
        sys.exit(f"Missing required field: {exc.args[0]}")
    except (OSError, ValueError, TypeError, RuntimeError, sqlite3.Error) as exc:
        sys.exit(str(exc))
