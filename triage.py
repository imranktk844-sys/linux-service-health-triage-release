"""Triage saved systemd status and journal excerpts without executing commands."""
import argparse
import json
from pathlib import Path
import re
import sys

UNIT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@:-]*\.service")
HEADER = re.compile(r"^[ \t]*(?:[●○×]\s+)?([A-Za-z0-9][A-Za-z0-9_.@:-]*\.service)(?:\s+-.*)?[ \t]*$")
ACTIVE = re.compile(r"^[ \t]*Active:[ \t]+(\w+)(?:[ \t]+\(([^)\n]+)\))?", re.M)
JOURNAL_PREFIX = r"^(?:[A-Z][a-z]{2}[ \t]+\d{1,2}[ \t]+\d{2}:\d{2}:\d{2}[ \t]+\S+[ \t]+)?"
SIGNAL = re.compile(r"failed|error|timed out|permission denied|address already in use|oom.killed", re.I)

def triage(unit, status, journal):
    if not UNIT.fullmatch(unit):
        raise ValueError("expected a service unit such as demo-api.service")
    lines = status.splitlines()
    headers = [m.group(1) for line in lines if (m := HEADER.fullmatch(line))]
    first_line = next((line for line in lines if line.strip()), "")
    if headers != [unit] or not HEADER.fullmatch(first_line):
        return {"unit": unit, "state": "unknown", "evidence": [],
                "next_checks": ["Collect one snapshot containing only the requested unit."]}
    matches = list(ACTIVE.finditer(status))
    if len(matches) != 1:
        return {"unit": unit, "state": "unknown", "evidence": [],
                "next_checks": ["Collect one complete service-status snapshot."]}
    match = matches[0]
    active, sub = match.groups()
    state = {"active": "healthy", "failed": "unhealthy", "inactive": "unhealthy",
             "activating": "needs_review", "deactivating": "needs_review",
             "reloading": "needs_review"}.get(active, "unknown")
    if active == "active" and sub not in {"running", "exited", "listening"}:
        state = "needs_review"
    # Only systemd's own messages explicitly tagged for this unit; process
    # messages are not safely attributable from arbitrary text snapshots.
    tagged = re.compile(JOURNAL_PREFIX + r"systemd\[\d+\]:[ \t]+" + re.escape(unit) + r":\s+(.*)$")
    journal_matches = [line.strip()[:500] for line in journal.splitlines()
                       if (m := tagged.search(line)) and SIGNAL.search(m.group(1))]
    checks = {
        "healthy": ["Compare the snapshot with the expected state; an active unit does not prove application readiness."],
        "unhealthy": ["Confirm the unit is expected to be running.",
                      f"On the source host, review: journalctl -u {unit} -n 50 --no-pager"],
        "needs_review": ["Capture a fresh snapshot after the state has settled."],
        "unknown": ["Confirm the unit and active state at the source."],
    }
    notes = [] if journal.strip() else ["Journal missing or empty; diagnosis uses status only."]
    return {"unit": unit, "state": state, "evidence": [match.group().strip(), *journal_matches[-3:]],
            "next_checks": checks[state], "notes": notes}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit", required=True)
    parser.add_argument("--status", required=True, type=Path)
    parser.add_argument("--journal", type=Path)
    args = parser.parse_args(argv)
    try:
        def read(path):
            with path.open("rb") as file:
                data = file.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError("each input must be at most 1 MiB")
            return data.decode("utf-8")
        result = triage(args.unit, read(args.status), read(args.journal) if args.journal else "")
    except (OSError, ValueError) as exc:
        print(f"Cannot read or inspect input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return {"healthy": 0, "unhealthy": 1, "unknown": 2, "needs_review": 2}[result["state"]]

if __name__ == "__main__":
    sys.exit(main())
