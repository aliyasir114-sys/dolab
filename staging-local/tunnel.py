"""Run the closed trial from this computer through a Cloudflare Quick Tunnel (notice #146).

    python staging-local/tunnel.py password   # once: the trial group's user name and password
    python staging-local/tunnel.py password --show   # the same, with the password shown as typed
    python staging-local/tunnel.py            # start (or re-check) the tunnel and the whole stack
    python staging-local/tunnel.py --new      # drop the current address and take a new one
    python staging-local/tunnel.py stop       # stop everything (the data stays)

Run from the repository root, after staging-local/setup.py. Standard library only; works on
Windows, macOS and Linux with Docker Desktop (or Docker) running. The guide is
docs/ops/trial-tunnel.md.

What "start" does:
  1. starts the cloudflared container (docker-compose.tunnel.yml) if it is not running, and reads
     the https://<words>.trycloudflare.com address it got from its logs;
  2. writes TRIAL_DOMAIN=<that host> into staging-local/.env;
  3. starts the whole stack, rebuilding the site when the address changed (the site's address
     is fixed when it is built), and waits until /health answers through the tunnel;
  4. starts the daily encrypted backup and says when the last one was made (backup.py).
The cloudflared container keeps its address until it is made again (--new, a restart of the
computer or of Docker), so running "start" again is safe.
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "staging-local"
ENV_FILE = HERE / ".env"
FILES = ["docker-compose.yml", "docker-compose.server.yml", "docker-compose.tunnel.yml"]
ADDRESS = re.compile(r"https://([a-z0-9-]+\.trycloudflare\.com)")
# Only to satisfy the overlays' required TRIAL_DOMAIN while the tunnel has no address yet; the
# cloudflared service does not use it, so its container is not made again afterwards.
PLACEHOLDER = "tunnel-pending.invalid"


def compose(*args: str, domain: str | None = None, check: bool = True, capture: bool = False):
    command = ["docker", "compose"]
    for name in FILES:
        command += ["-f", str(HERE / name)]
    command += list(args)
    env = None
    if domain is not None:
        env = dict(os.environ, TRIAL_DOMAIN=domain)
    result = subprocess.run(command, env=env, text=True, encoding="utf-8", errors="replace",
                            capture_output=capture, check=False)
    if check and result.returncode != 0:
        if capture:
            sys.stderr.write(result.stdout + result.stderr)
        sys.exit(f"failed: docker compose {' '.join(args)}")
    return result


def read_env() -> list[str]:
    if not ENV_FILE.exists():
        sys.exit(f"{ENV_FILE} is missing: run  python staging-local/setup.py  first")
    return ENV_FILE.read_text(encoding="utf-8").splitlines()


def env_value(lines: list[str], name: str) -> str | None:
    for line in lines:
        if line.startswith(name + "="):
            return line.partition("=")[2].strip().strip("'\"")
    return None


def set_env(values: dict[str, str]) -> None:
    lines = read_env()
    done = set()
    for i, line in enumerate(lines):
        name = line.partition("=")[0]
        if name in values:
            lines[i] = f"{name}={values[name]}"
            done.add(name)
    lines += [f"{name}={value}" for name, value in values.items() if name not in done]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def cmd_password(args: argparse.Namespace) -> None:
    read_env()
    if args.show:
        # Shown as it is typed, for terminals where a hidden prompt looks frozen; clear the screen after.
        first = input("Password for the trial group (12 characters or more, shown): ").strip()
    elif sys.stdin.isatty():
        first = getpass.getpass("Password for the trial group (12 characters or more, hidden as you type): ")
        if getpass.getpass("Again: ") != first:
            sys.exit("the two passwords differ; nothing was changed")
    else:
        first = sys.stdin.readline().rstrip("\r\n")
    if len(first) < 12:
        sys.exit("use 12 characters or more; nothing was changed")
    if "'" in args.user or not re.fullmatch(r"[A-Za-z0-9._-]{1,32}", args.user):
        sys.exit("the user name may have letters, digits, dot, dash and underscore only")
    result = subprocess.run(["docker", "run", "--rm", "caddy:2", "caddy", "hash-password", "--plaintext", first],
                            text=True, capture_output=True, check=False)
    hashed = result.stdout.strip()
    if result.returncode != 0 or not hashed.startswith("$2"):
        sys.exit(f"could not make the password's hash: {result.stderr.strip()}")
    # Single quotes: Compose reads the $ signs of the hash as they are.
    set_env({"TRIAL_USER": args.user, "TRIAL_PASSWORD_HASH": f"'{hashed}'"})
    print(f"saved in {ENV_FILE}: user {args.user!r} and the password's hash (not the password).")
    print("If the stack is running, apply it with:  python staging-local/tunnel.py")


def tunnel_running() -> bool:
    result = compose("ps", "--status", "running", "-q", "cloudflared", domain=PLACEHOLDER, capture=True, check=False)
    return bool(result.stdout.strip())


def tunnel_host(wait_seconds: int = 90) -> str:
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        logs = compose("logs", "--no-log-prefix", "cloudflared", domain=PLACEHOLDER, capture=True, check=False)
        found = ADDRESS.findall(logs.stdout + logs.stderr)
        if found:
            return found[-1]
        time.sleep(2)
    print(compose("logs", "--tail", "40", "cloudflared", domain=PLACEHOLDER, capture=True, check=False).stdout)
    sys.exit("cloudflared gave no address. Check the internet connection, then run this again with --new.")


def wait_health(host: str, wait_seconds: int = 300) -> bool:
    url = f"https://{host}/health"
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                if response.status == 200 and b"restore_generation" in response.read():
                    return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(5)
    return False


def cmd_start(args: argparse.Namespace) -> None:
    import backup  # it uses this module's helpers, so not at the top

    backup.refuse_if_unfinished()
    lines = read_env()
    if not env_value(lines, "TRIAL_USER") or not env_value(lines, "TRIAL_PASSWORD_HASH"):
        sys.exit("no site password yet: run  python staging-local/tunnel.py password  first")
    if args.new:
        compose("rm", "--stop", "--force", "cloudflared", domain=PLACEHOLDER, capture=True)
    if not tunnel_running():
        print("starting the tunnel...")
        compose("rm", "--force", "cloudflared", domain=PLACEHOLDER, capture=True, check=False)
        compose("up", "-d", "cloudflared", domain=PLACEHOLDER)
    host = tunnel_host()
    old = env_value(lines, "TRIAL_DOMAIN")
    if old != host:
        set_env({"TRIAL_DOMAIN": host})
        print(f"new address: https://{host}  (was: {old or 'none'}); building the site for it...")
    else:
        print(f"same address as before: https://{host}")
    # Without --build Compose would keep a site built for the old address. Caddy starts only once
    # the API and the site are healthy, so /health through the tunnel answers when all is ready.
    compose("up", "-d", "--build")
    print("waiting until the trial answers from the internet...")
    if not wait_health(host, wait_seconds=900):
        sys.exit(f"https://{host}/health did not answer. Look at:  docker compose ... logs caddy cloudflared")
    print()
    print(f"  The trial is on:  https://{host}")
    print(f"  Site password:    user {env_value(read_env(), 'TRIAL_USER')!r} and the password you chose")
    if old != host:
        print("  The address is new: send it to the trial group again, and build a new Android")
        print(f"  app with api_url = https://{host}  (docs/ops/trial-tunnel.md, Android).")
    print("  Keep this computer on and connected. To stop:  python staging-local/tunnel.py stop")
    print()
    for line in backup.start_with_trial():
        print(f"  {line}")


def cmd_stop(_: argparse.Namespace) -> None:
    import backup

    lines = read_env()
    backup.compose("stop", "backup", capture=True, check=False)
    compose("stop", domain=env_value(lines, "TRIAL_DOMAIN") or PLACEHOLDER)
    print("stopped; the data stays. The next start gets a new address.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--new", action="store_true", help="take a new tunnel address")
    sub = parser.add_subparsers(dest="command")
    password = sub.add_parser("password", help="set the trial group's user name and password")
    password.add_argument("--user", default="dolab", help="user name (default: dolab)")
    password.add_argument("--show", action="store_true", help="show the password as it is typed, and ask once")
    sub.add_parser("stop", help="stop everything; the data stays")
    args = parser.parse_args()
    {"password": cmd_password, "stop": cmd_stop}.get(args.command, cmd_start)(args)


if __name__ == "__main__":
    main()
