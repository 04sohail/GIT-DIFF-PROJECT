#!/usr/bin/env python3
"""Git Branch Diff Viewer server — local + Render ready with HTTP Basic Auth."""
import base64
import hashlib
import hmac
import http.server
import json
import os
import re
import shutil
import subprocess
import urllib.parse
from pathlib import Path

PORT = int(os.environ.get("PORT", "8765"))
HOST = os.environ.get("HOST", "0.0.0.0")
ROOT = Path(__file__).resolve().parent
CLONE_ROOT = Path(os.environ.get("CLONE_DIR", "/tmp/git-diff-repos"))

AUTH_USER = os.environ.get("AUTH_USERNAME", "")
AUTH_PASS = os.environ.get("AUTH_PASSWORD", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def run_git(repo: str, args: list[str]) -> str:
    return subprocess.check_output(
        ["git", "-C", repo, *args],
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )


def safe_ref(ref: str) -> bool:
    return bool(ref) and not ref.startswith("-") and not re.search(r"[\x00-\x1f\s]", ref)


def pick_folder() -> str:
    if shutil.which("zenity"):
        try:
            return subprocess.check_output(
                ["zenity", "--file-selection", "--directory", "--title=Select Git Repository"],
                text=True,
            ).strip()
        except subprocess.CalledProcessError:
            return ""
    return ""


def clone_or_fetch(url: str) -> str:
    if not re.match(r"^https?://[^\s]+$", url):
        raise ValueError("Only http(s):// Git URLs are supported.")
    CLONE_ROOT.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9._-]", "_", url.rstrip("/").split("/")[-1].removesuffix(".git"))
    key = hashlib.sha1(url.encode()).hexdigest()[:8]
    dest = CLONE_ROOT / f"{slug}-{key}"

    auth_url = url
    if GITHUB_TOKEN and url.startswith("https://github.com/"):
        auth_url = url.replace("https://github.com/", f"https://x-access-token:{GITHUB_TOKEN}@github.com/", 1)

    if dest.exists() and (dest / ".git").exists():
        subprocess.check_output(["git", "-C", str(dest), "fetch", "--all", "--prune"], stderr=subprocess.STDOUT, text=True)
    else:
        subprocess.check_output(["git", "clone", "--no-single-branch", auth_url, str(dest)], stderr=subprocess.STDOUT, text=True)
    return str(dest)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def check_auth(self) -> bool:
        if not (AUTH_USER and AUTH_PASS):
            return True
        header = self.headers.get("Authorization", "")
        if not header.startswith("Basic "):
            self._send_auth_required()
            return False
        try:
            decoded = base64.b64decode(header[6:].strip()).decode("utf-8")
            user, _, passwd = decoded.partition(":")
        except Exception:
            self._send_auth_required()
            return False
        ok_u = hmac.compare_digest(user, AUTH_USER)
        ok_p = hmac.compare_digest(passwd, AUTH_PASS)
        if not (ok_u and ok_p):
            self._send_auth_required()
            return False
        return True

    def _send_auth_required(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Git Diff Viewer"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"Authentication required.")

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.check_auth():
            return
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/clone":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            try:
                body = json.loads(raw or "{}")
                url = (body.get("url") or "").strip()
                repo_path = clone_or_fetch(url)
                return self.send_json({"path": repo_path})
            except subprocess.CalledProcessError as e:
                return self.send_json({"error": e.output.strip() or "Git clone failed."}, 400)
            except Exception as e:
                return self.send_json({"error": str(e)}, 400)
        self.send_json({"error": "Not found"}, 404)

    def do_GET(self):
        if not self.check_auth():
            return
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/api/health":
            return self.send_json({"ok": True, "canBrowse": True})

        if parsed.path == "/api/ls":
            raw = qs.get("path", [""])[0].strip()
            default_root = Path("/home/linux/Desktop") if Path("/home/linux/Desktop").is_dir() else Path.home()
            target = Path(raw) if raw else default_root
            if not target.is_dir():
                target = default_root
            dirs = []
            try:
                for entry in sorted(target.iterdir(), key=lambda p: p.name.lower()):
                    if entry.is_dir() and not entry.name.startswith("."):
                        dirs.append({
                            "name": entry.name,
                            "path": str(entry),
                            "isGit": (entry / ".git").exists(),
                        })
            except PermissionError:
                pass
            parent = str(target.parent) if target.parent != target else ""
            return self.send_json({"current": str(target), "parent": parent, "dirs": dirs})

        if parsed.path == "/api/browse":
            return self.send_json({"path": pick_folder()})

        if parsed.path == "/api/branches":
            repo = qs.get("repo", [""])[0].strip()
            if not repo or not Path(repo).is_dir():
                return self.send_json({"error": "Folder does not exist."}, 400)
            try:
                run_git(repo, ["rev-parse", "--is-inside-work-tree"])
                current = run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"]).strip()
                raw = run_git(repo, ["branch", "-a", "--format=%(refname:short)"])
                branches, seen = [], set()
                for b in raw.splitlines():
                    b = b.strip()
                    if b and b not in seen and not b.endswith("/HEAD"):
                        seen.add(b)
                        branches.append(b)
                return self.send_json({"repo": repo, "current": current, "branches": branches})
            except subprocess.CalledProcessError as e:
                return self.send_json({"error": e.output.strip() or "Not a git repository."}, 400)

        if parsed.path == "/api/commits":
            repo = qs.get("repo", [""])[0].strip()
            base = qs.get("base", [""])[0].strip()
            head = qs.get("head", [""])[0].strip()
            if not (repo and safe_ref(base) and safe_ref(head)):
                return self.send_json({"error": "Invalid parameters."}, 400)
            try:
                raw = run_git(repo, ["log", f"{base}..{head}", "-n", "100", "--pretty=format:%H\t%h\t%an\t%ad\t%s", "--date=short"])
                commits = []
                for line in raw.splitlines():
                    parts = line.split("\t", 4)
                    if len(parts) == 5:
                        commits.append({"hash": parts[0], "short": parts[1], "author": parts[2], "date": parts[3], "subject": parts[4]})
                return self.send_json({"commits": commits})
            except subprocess.CalledProcessError as e:
                return self.send_json({"error": e.output.strip()}, 400)

        if parsed.path == "/api/diff-summary":
            repo = qs.get("repo", [""])[0].strip()
            base = qs.get("base", [""])[0].strip()
            head = qs.get("head", [""])[0].strip()
            if not (repo and safe_ref(base) and (head == "__WORKTREE__" or safe_ref(head))):
                return self.send_json({"error": "Invalid repo or branch name."}, 400)
            try:
                diff_args = [base] if head == "__WORKTREE__" else [f"{base}..{head}"]
                ns = run_git(repo, ["diff", "--name-status", *diff_args])
                num = run_git(repo, ["diff", "--numstat", *diff_args])
                stats = {}
                for line in num.splitlines():
                    parts = line.split("\t")
                    if len(parts) >= 3:
                        a, d, p = parts[0], parts[1], parts[-1]
                        stats[p] = {"add": 0 if a == "-" else int(a), "del": 0 if d == "-" else int(d), "binary": a == "-"}
                files = []
                for line in ns.splitlines():
                    parts = line.split("\t")
                    st = parts[0][0]
                    path = parts[-1]
                    old_path = parts[1] if st == "R" and len(parts) >= 3 else None
                    s = stats.get(path, {"add": 0, "del": 0, "binary": False})
                    files.append({"path": path, "oldPath": old_path, "status": st, "add": s["add"], "del": s["del"], "binary": s["binary"]})
                return self.send_json({"base": base, "head": head, "files": files})
            except subprocess.CalledProcessError as e:
                return self.send_json({"error": e.output.strip()}, 400)

        if parsed.path == "/api/file-diff":
            repo = qs.get("repo", [""])[0].strip()
            base = qs.get("base", [""])[0].strip()
            head = qs.get("head", [""])[0].strip()
            path = qs.get("path", [""])[0]
            ctx = qs.get("context", ["5"])[0]
            ctx_n = "99999" if ctx == "full" else "5"
            if not (repo and safe_ref(base) and (head == "__WORKTREE__" or safe_ref(head)) and path):
                return self.send_json({"error": "Missing or invalid parameters."}, 400)
            try:
                diff_args = [base] if head == "__WORKTREE__" else [f"{base}..{head}"]
                diff = run_git(repo, ["diff", f"-U{ctx_n}", *diff_args, "--", path])
                return self.send_json({"path": path, "diff": diff})
            except subprocess.CalledProcessError as e:
                return self.send_json({"error": e.output.strip()}, 400)

        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()


if __name__ == "__main__":
    mode = "Basic Auth ENABLED" if (AUTH_USER and AUTH_PASS) else "No Auth (local mode)"
    print(f"Git Diff Viewer running at http://{HOST}:{PORT} ({mode})")
    http.server.ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
