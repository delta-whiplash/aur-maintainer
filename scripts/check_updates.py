#!/usr/bin/env python3
"""Compare each AUR package mirror (packages/<name>/PKGBUILD) against its
upstream's latest GitHub release. Emits a JSON list of pending updates
to $GITHUB_OUTPUT (key: updates) for the matrix update job."""

import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def transform(tag: str, mode: str) -> str:
    version = tag[1:] if tag[:1] in ("v", "V") else tag
    if mode == "pad_patch" and version.count(".") == 1:
        version += ".0"
    return version


def latest_tag(repo: str, token: str) -> str:
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)["tag_name"]
        except Exception as exc:  # noqa: BLE001 - retry then report
            if attempt == 2:
                raise RuntimeError(f"{repo}: {exc}") from exc
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("unreachable")


def current_version(pkgbuild: str, field: str) -> str:
    with open(pkgbuild) as fh:
        for line in fh:
            m = re.match(rf"^{re.escape(field)}=(.+)$", line.strip())
            if m:
                return m.group(1).strip().strip("'\"")
    raise RuntimeError(f"{field} not found in {pkgbuild}")


def main() -> int:
    only = os.environ.get("ONLY_PACKAGE", "").strip()
    token = os.environ.get("GITHUB_TOKEN", "")
    with open(os.path.join(ROOT, "packages.json")) as fh:
        packages = json.load(fh)["packages"]

    updates, errors, lines = [], [], []
    for pkg in packages:
        if only and pkg["name"] != only:
            continue
        pkgbuild = os.path.join(ROOT, "packages", pkg["name"], "PKGBUILD")
        try:
            tag = latest_tag(pkg["upstream"], token)
            version = transform(tag, pkg.get("transform", "strip_v"))
            current = current_version(pkgbuild, pkg["field"])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{pkg['name']}: {exc}")
            continue
        if current != version:
            entry = {
                "name": pkg["name"],
                "version": version,
                "field": pkg["field"],
                "tag_field": pkg.get("tag_field", ""),
                "tag_value": tag,
            }
            updates.append(entry)
            lines.append(f"| {pkg['name']} | {current} | {version} ({tag}) | update |")
        else:
            lines.append(f"| {pkg['name']} | {current} | {version} ({tag}) | up to date |")

    summary = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary:
        with open(summary, "a") as fh:
            fh.write("## AUR upstream check\n\n| Package | AUR | Upstream | Status |\n|---|---|---|---|\n")
            fh.write("\n".join(lines) + "\n")

    output = os.environ.get("GITHUB_OUTPUT", "")
    if output:
        with open(output, "a") as fh:
            fh.write(f"updates={json.dumps(updates)}\n")

    print(json.dumps(updates, indent=2))
    if errors:
        print("ERRORS:\n" + "\n".join(errors), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
