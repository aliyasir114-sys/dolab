"""The deploy gate's decisions (step H3, notice #97; design profile-deletion-ledger-v2.md 5.3).

Provider-independent: the AWS pipeline (a later request) calls it, and tests cover both cases
section 6 requires.

    plan    --register <restore-generations.json from the HEAD OF main> --release <release.json of the image>
            Prints DOLAB_RESTORE_GENERATION=<n> (the highest generation in the register, 0 if empty)
            when the release supports the composite profile version; refuses otherwise (exit 2).
    verify  --register <...> --health-url <https://.../health>
            After a deploy, and daily (step H4): the generation the running server announces in
            /health must equal the register's highest; exit 1 otherwise or if it cannot be read.

The register is read from the head of main, never from the release being deployed, so rolling
back to an older release runs it with today's generation; and a release that does not support
the composite version (older than migration 0008) is refused: it would not check base_version or
read v2 ledger entries (design 5.3, operating limit).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_restore_generations import load, validate  # noqa: E402

EXIT_OK, EXIT_MISMATCH, EXIT_REFUSED = 0, 1, 2


class Refused(Exception):
    """The gate will not deploy (or cannot vouch for) this release."""


def highest_generation(register_text: str) -> int:
    entries, problems = load(register_text, "register")
    problems = problems or validate(entries, "register")
    if problems:
        raise Refused("the register on main is not valid: " + "; ".join(problems))
    return entries[-1]["generation"] if entries else 0


def plan(register_text: str, release_text: str | None) -> int:
    """The generation to inject for this release, or Refused."""
    if release_text is None:
        raise Refused("the release has no release.json: it predates the composite profile version")
    try:
        release = json.loads(release_text)
    except json.JSONDecodeError as error:
        raise Refused(f"the release's release.json is not JSON ({error.msg})") from None
    if not isinstance(release, dict) or release.get("supports_restore_generation") is not True:
        raise Refused("the release does not support the composite profile version "
                      "(supports_restore_generation is not true); deploy a newer release instead")
    return highest_generation(register_text)


def announced_generation(health_url: str, timeout: float = 10.0) -> int:
    if not health_url.startswith(("https://", "http://")):
        raise Refused(f"{health_url} is not an http(s) address")
    try:
        with urllib.request.urlopen(health_url, timeout=timeout) as response:  # noqa: S310 (operator URL)
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise Refused(f"cannot read {health_url} ({type(error).__name__})") from None
    generation = body.get("restore_generation") if isinstance(body, dict) else None
    if type(generation) is not int:
        raise Refused(f"{health_url} announces no restore_generation")
    return generation


def verify(register_text: str, announced: int) -> int:
    expected = highest_generation(register_text)
    if announced != expected:
        raise Refused(f"the server announces restore generation {announced}, the register on main {expected}")
    return expected


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--register", type=Path, required=True)
    p.add_argument("--release", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("--register", type=Path, required=True)
    v.add_argument("--health-url", required=True)
    args = parser.parse_args(argv)
    try:
        register = args.register.read_text(encoding="utf-8")
        if args.command == "plan":
            release = args.release.read_text(encoding="utf-8") if args.release.exists() else None
            print(f"DOLAB_RESTORE_GENERATION={plan(register, release)}")
            return EXIT_OK
        expected = verify(register, announced_generation(args.health_url))
        print(f"deploy-gate: the server announces restore generation {expected}, as the register on main")
        return EXIT_OK
    except Refused as refusal:
        print(f"deploy-gate: refused: {refusal}", file=sys.stderr)
        return EXIT_REFUSED if args.command == "plan" else EXIT_MISMATCH
    except OSError as error:
        print(f"deploy-gate: cannot read an input ({error})", file=sys.stderr)
        return EXIT_REFUSED if args.command == "plan" else EXIT_MISMATCH


if __name__ == "__main__":
    sys.exit(main())
