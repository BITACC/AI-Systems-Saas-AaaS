"""Release evidence, frozen hook inputs and protected-environment admission."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import re
import subprocess


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":" )).encode()


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def hooks(plan):
    return [c["check"] for c in plan["criteria"]] + [
        plan[key] for key in ("deploy", "smoke", "recover", "verify_recovery")]


def freeze(root, directory, plan):
    """Portable Python entry points may invoke stack-specific tools from the CI image."""
    manifest = {}
    names = plan.get("hook_inputs", [])
    if not isinstance(names, list) or not all(isinstance(s, str) and s for s in names):
        raise ValueError("hook_inputs must be an array of relative file names")
    names = names.copy()
    for argv in hooks(plan):
        if argv[0] != "{python}" or len(argv) < 2:
            raise ValueError("Use {python} and a project-relative adapter script for each release hook")
        name = argv[1]
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or path.suffix != ".py":
            raise ValueError(f"Expected a relative Python adapter path: {name}")
        names.append(name)
    for name in names:
        path = Path(name)
        if path.is_absolute() or path.drive or ".." in path.parts:
            raise ValueError(f"Expected a project-relative hook input: {name}")
        source = (root / path).resolve(strict=True)
        if not source.is_relative_to(root):
            raise ValueError(f"Adapter outside project: {name}")
        if name in manifest:
            continue
        dest = directory / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        manifest[name] = file_hash(dest)
    return manifest


def check_inputs(root, row, plan, *, recovery=False):
    directory = (root / row["artifact"]).parent / "hooks"
    expected_names = {Path(n).as_posix() for n in plan["_assurance"]["hooks"]}
    actual_names = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
    if actual_names != expected_names:
        raise ValueError("Frozen adapter directory changed")
    for name, expected in plan["_assurance"]["hooks"].items():
        if file_hash(directory / name) != expected:
            raise ValueError(f"Frozen hook changed: {name}")
        if not recovery and file_hash(root / name) != expected:
            raise ValueError(f"Working hook changed: {name}. Start a new run.")
    if not recovery and file_hash(Path(sys.executable)) != plan["_assurance"]["python"]:
        raise ValueError("Release interpreter changed")
    return directory


def verify_revision(root, plan):
    if plan.get("mode", "protected") == "rehearsal":
        return
    revision = plan["revision"]
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision):
        raise ValueError("Protected releases require a full Git commit ID")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    if head.returncode or head.stdout.strip() != revision:
        raise ValueError("Protected release revision must match the checked-out Git commit")
    paths = sorted({argv[1] for argv in hooks(plan)} | set(plan.get("hook_inputs", [])))
    for path in paths:
        tracked = subprocess.run(["git", "--literal-pathspecs", "ls-files", "--error-unmatch", "--", path],
                                 cwd=root, capture_output=True)
        if tracked.returncode:
            raise ValueError(f"Protected hook input is untracked: {path}")
    changes = subprocess.run(["git", "--literal-pathspecs", "diff", "--quiet", "HEAD", "--", *paths], cwd=root)
    if changes.returncode:
        raise ValueError("Protected hook inputs differ from the checked-out Git commit")


def subject(row):
    return {k: row[k] for k in ("id", "version", "target", "artifact", "sha", "plan")}


def record(db, row):
    events = []
    previous = fingerprint(subject(row))
    for e in db.execute("SELECT * FROM events WHERE run=? ORDER BY sequence", (row["id"],)):
        item = {"utc": e["utc"], "kind": e["kind"], "detail": json.loads(e["detail"])}
        previous = fingerprint([previous, item])
        if row["version"] >= 2 and previous != e["hash"]:
            raise ValueError("Release evidence integrity check failed")
        events.append(item)
    if row["version"] >= 2 and fingerprint([previous, row["state"]]) != row["seal"]:
        raise ValueError("Release state or evidence tail changed")
    return dict(subject(row), plan=json.loads(row["plan"]), state=row["state"], events=events)


def policy(root):
    value = os.environ.get("APPCREATION_POLICY")
    if not value:
        return None
    path = Path(value).resolve(strict=True)
    if path.is_relative_to(root):
        raise ValueError("Protected CI policy must be outside the project")
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    for key in ("environment", "runner", "submitter_key", "reviewer_key", "archive"):
        if not isinstance(config.get(key), str) or not config[key].strip():
            raise ValueError(f"Protected policy requires {key}")
    archive = Path(config["archive"])
    if not archive.is_absolute() or not archive.is_dir() or archive.resolve().is_relative_to(root):
        raise ValueError("Configure a separately provisioned absolute evidence archive directory")
    return {key: config[key] for key in ("environment", "runner", "submitter_key", "reviewer_key", "archive")}


def admission(plan, config):
    mode = plan.get("mode", "protected")
    if mode == "rehearsal" and config is None:
        if re.fullmatch(r"rehearsal-[a-zA-Z0-9][a-zA-Z0-9_.-]*", plan["environment"]):
            return
        raise ValueError("Use a rehearsal- prefixed local environment for disposable releases")
    if mode != "protected" or config is None or config["environment"] != plan["environment"]:
        raise ValueError("Protected release requires a matching external CI policy; use explicit rehearsal mode locally")
    if "_assurance" in plan and plan["_assurance"]["policy"] != fingerprint(config):
        raise ValueError("Release policy changed")


def historical_policy(plan, current, data):
    frozen = plan["_assurance"].get("protected_policy")
    if not frozen or not current or frozen["environment"] != current["environment"]:
        raise ValueError("Recovery requires the trusted policy for this environment")
    if Path(frozen["archive"]).resolve() != Path(current["archive"]).resolve():
        raise ValueError("Use the original protected archive for this run")
    if fingerprint(frozen) != plan["_assurance"]["policy"]:
        raise ValueError("Frozen policy integrity check failed")
    if not any(Path(current["archive"]).glob(f"{data['id']}-*.json")):
        raise ValueError("Historical policy requires a retained external checkpoint")
    checkpoint(current, data, publish=False)
    return frozen


def challenge(row, review, verified_event):
    return {"purpose": "AppCreation release approval v2", "run": row["id"],
            "release": fingerprint(subject(row)), "verified_event": verified_event, "review": review}


def verify_signatures(config, message, proofs):
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise ValueError("Protected verification requires cryptography in the trusted runner") from exc
    keys = set()
    for role in ("submitter", "reviewer"):
        key = base64.b64decode(config[role + "_key"], validate=True)
        keys.add(key)
        try:
            signature = base64.b64decode(proofs[role], validate=True)
            Ed25519PublicKey.from_public_bytes(key).verify(signature, canonical(message))
        except (InvalidSignature, TypeError, KeyError, ValueError) as exc:
            raise ValueError(f"Invalid or missing {role} signature") from exc
    if len(keys) != 2:
        raise ValueError("Submission and independent review require different signing keys")


def checkpoint(config, data, *, publish):
    """The protected runner mounts retention-locked storage at the policy archive path."""
    destination = config["archive"] if config else os.environ.get("APPCREATION_REHEARSAL_ARCHIVE")
    if not destination:
        return False
    directory = Path(destination)
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError("Provide an absolute path to a provisioned evidence archive")
    run = data["id"]
    events = data["events"]
    anchored = False
    for path in directory.glob(f"{run}-*.json"):
        stored = json.loads(path.read_bytes())
        count = len(stored["events"])
        if (count > len(events) or stored["events"] != events[:count]
                or any(stored[k] != data[k] for k in subject(data))
                or (count == len(events) and stored != data)):
            raise ValueError("Evidence diverged from its protected checkpoint")
        anchored |= count == len(events)
    if publish:
        target = directory / f"{run}-{len(events):012d}.json"
        payload = canonical(data)
        try:
            with target.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            if target.read_bytes() != payload:
                raise ValueError("Conflicting protected checkpoint")
    return anchored or publish
