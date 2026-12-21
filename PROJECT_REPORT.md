# Project report: Linux Service Health Triage

## Objective
Turn a saved service-status excerpt into a quick first-pass diagnosis that can be read locally or consumed by another tool, without changing any machine.

## Design
The CLI requires exactly one service header, at the start, matching the requested unit, requires a single Active field, maps status to a preliminary state, and includes at most three recent matching journal signals in file order. Journal messages from unrelated units or merely quoting a systemd prefix are ignored. Inputs are limited to 1 MiB each. Suggested next steps are text, never executed.

## Reproducible demo
Run the command in the README. The failed sample returns exit code 1 with a unit-specific exit-code message. The healthy sample returns 0, and the incomplete snapshot returns 2 rather than guessing.

## Validation
Ten CLI cases: healthy, failed with an unrelated journal event, incomplete snapshot, mismatched unit, missing input, an invalid unit name, oversized input, mixed service snapshots, quoted journal prefixes, and the activating state. All use synthetic fixtures or temporary files.

## Limits
The CLI parses a limited English text format. It does not infer a root cause, monitor live systems, prove application readiness, or distinguish a deliberately stopped unit from an unexpected outage. This project was developed with AI assistance.
