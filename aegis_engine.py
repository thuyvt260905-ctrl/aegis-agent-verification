"""Local source snapshots and explicitly approved check execution.

Not a sandbox or a trusted attestation service.
"""
import hashlib
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

from aegis_process import execute, clean_env
from aegis_protocol import canonical_digest, evaluate, relative_path, validate_contract

MAX_OUTPUT = 8 * 1024 * 1024
MAX_FILE = 128 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MAX_FILES = 100000
DENIED = {"cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
          "sh", "bash", "zsh", "fish", "dash", "ksh", "wsl", "wsl.exe"}

def find_executable(name):
    """Search explicit absolute PATH entries, never implicit current directory."""
    if Path(name).name != name or not name or "/" in name or "\\" in name:
        return None
    candidates = [name]
    if os.name == "nt":
        suffix = Path(name).suffix.casefold()
        if suffix not in {"", ".exe", ".com"}:
            return None
        if not suffix:
            candidates = [name + ".exe", name + ".com"]
    for item in os.get_exec_path(clean_env()):
        folder = Path(item.strip('"'))
        if not folder.is_absolute():
            continue
        for candidate in candidates:
            path = folder / candidate
            if path.is_file() and (os.name == "nt" or os.access(path, os.X_OK)):
                return str(path)
    return None

def git(root, *args):
    git_exe = find_executable("git")
    if not git_exe:
        raise ValueError("Git is unavailable")
    p = subprocess.run([git_exe, "-C", str(root), *args], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, check=False, timeout=30, env=clean_env())
    if p.returncode:
        raise ValueError("Git operation failed: " + args[0])
    return p.stdout

def repo_root(root):
    root = Path(root).resolve(strict=True)
    actual = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve(strict=True)
    if actual != root:
        raise ValueError("root must be the Git worktree root")
    return root

def scoped(path, scopes):
    return any(s == "." or path == s or path.startswith(s + "/") for s in scopes)

def excluded(path):
    return any(p.casefold() in {".git", ".aegis"} for p in path.split("/"))

def safe_path(root, path, missing=False):
    relative_path(path, allow_dot=True)
    if path == ".":
        return root
    current = root
    for part in path.split("/"):
        current = current / part
        try:
            st = current.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise ValueError("path unavailable: " + path)
        if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
            raise ValueError("symlink or reparse point: " + path)
    if not current.resolve().is_relative_to(root):
        raise ValueError("path outside root")
    return current

def file_hash(path, limit=MAX_FILE):
    before = path.stat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
        raise ValueError("unsupported file type or size limit")
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                raise ValueError("file size limit")
            h.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or total != after.st_size:
        raise ValueError("file changed during snapshot")
    return h.hexdigest(), total

def snapshot(root, contract):
    validate_contract(contract)
    root = repo_root(root)
    scopes = contract["source_scope"]
    entries = {}
    for raw in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if not raw:
            continue
        meta, path = raw.split(b"\t", 1)
        mode, _, stage = meta.decode("ascii").split()
        name = path.decode("utf-8", "strict")
        if not scoped(name, scopes) or excluded(name):
            continue
        if stage != "0" or mode not in {"100644", "100755"} or name in entries:
            raise ValueError("unsupported index entry: " + name)
        entries[name] = mode
    for raw in git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if not raw:
            continue
        name = raw.decode("utf-8", "strict")
        if scoped(name, scopes) and not excluded(name):
            if name in entries:
                raise ValueError("duplicate source path")
            entries[name] = None
    if not entries or len(entries) > MAX_FILES:
        raise ValueError("empty or oversized source manifest")
    for scope in scopes:
        safe_path(root, scope, missing=True)
        if not any(scoped(name, [scope]) for name in entries):
            raise ValueError("unresolved or empty scope: " + scope)
    if len({name.casefold() for name in entries}) != len(entries):
        raise ValueError("case-colliding source paths")
    manifest = []
    total = 0
    for name, mode in sorted(entries.items()):
        path = safe_path(root, name, missing=True)
        executable = mode == "100755"
        if not path.exists():
            if mode is None:
                raise ValueError("untracked source disappeared")
            manifest.append({"path": name, "kind": "absent", "sha256": None, "executable": executable})
            continue
        if mode is None:
            executable = bool(path.stat().st_mode & stat.S_IXUSR) if os.name != "nt" else False
        digest, size = file_hash(path)
        total += size
        if total > MAX_TOTAL:
            raise ValueError("source byte budget exceeded")
        manifest.append({"path": name, "kind": "file", "sha256": digest, "executable": executable})
    return canonical_digest(manifest)

def resolve_command(argv):
    name = argv[0]
    if Path(name).name != name or "/" in name or "\\" in name or name.casefold() in DENIED:
        raise ValueError("only direct executable names are supported")
    exe = sys.executable if name.casefold() in {"python", "python3", "python.exe"} else find_executable(name)
    if not exe or Path(exe).name.casefold() in DENIED or Path(exe).suffix.casefold() in {".bat", ".cmd", ".ps1", ".sh"}:
        raise ValueError("unsupported or unavailable executable")
    resolved = Path(exe).resolve(strict=True)
    if resolved.name.casefold() in DENIED or resolved.suffix.casefold() in {".bat", ".cmd", ".ps1", ".sh"}:
        raise ValueError("resolved executable is unsupported")
    return [str(resolved), *argv[1:]]

def execute_check(root, contract, check, approved_digest, expected_source=None):
    before = snapshot(root, contract)
    if expected_source is not None and before != expected_source:
        return {"version":"1.0", "check_id":check["id"], "contract_digest":approved_digest,
                "source_before":before, "source_after":before, "status":"skipped", "exit_code":None,
                "duration_ms":0, "output_digest":hashlib.sha256(b"").hexdigest()}
    start = time.monotonic()
    try:
        cwd = safe_path(root, check["cwd"])
        if not cwd.is_dir():
            raise ValueError("working directory is not a directory")
        command = resolve_command(check["argv"])
        status, code, output_digest = execute(command, cwd, check["timeout_seconds"], MAX_OUTPUT)
    except (OSError, ValueError, subprocess.SubprocessError):
        status, code, output_digest = "error", None, hashlib.sha256(b"").hexdigest()
    after = snapshot(root, contract)
    return {"version":"1.0", "check_id":check["id"], "contract_digest":approved_digest,
            "source_before":before, "source_after":after, "status":status, "exit_code":code,
            "duration_ms":int((time.monotonic()-start)*1000), "output_digest":output_digest}

def assert_approved(contract, approved_digest):
    validate_contract(contract)
    if canonical_digest(contract) != approved_digest:
        raise ValueError("contract digest does not match approval")

def run_contract(root, contract, approved_digest):
    assert_approved(contract, approved_digest)
    root = repo_root(root)
    baseline = snapshot(root, contract)
    receipts = []
    # Stop before executing further approved checks if the source drifts.
    # The contract approves commands, not arbitrary source changes mid-run.
    drift = False
    for check in contract["checks"]:
        if snapshot(root, contract) != baseline:
            drift = True
            break
        receipt = execute_check(root, contract, check, approved_digest, baseline)
        receipts.append(receipt)
        if receipt["source_before"] != baseline or receipt["source_after"] != baseline:
            drift = True
            break
    current = snapshot(root, contract)
    report = evaluate(contract, receipts, current, approved_digest)
    if drift or current != baseline:
        if report["status"] == "PASS":
            report["status"] = "BLOCKED"
        report["reasons"].append("source drift during run; fresh verification required")
    return {"receipts": receipts, "report": report}

def verify_contract(root, contract, approved_digest, receipts):
    assert_approved(contract, approved_digest)
    return evaluate(contract, receipts, snapshot(root, contract), approved_digest)
