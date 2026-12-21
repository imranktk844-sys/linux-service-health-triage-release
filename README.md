# Linux Service Health Triage

A small, AI-assisted Python CLI for inspecting saved Linux systemd service snapshots without logging in to a server. It reads a plain-text status excerpt and, optionally, a journal excerpt for one named service. It prints JSON with a preliminary state, supporting evidence, and manual checks. It never executes commands, accesses the network, or restarts services.

## Try the three sample inputs

Run from the repository root with Python 3.9 or later. The CLI has no runtime dependencies. Each example reads only the files in `fixtures/`, so you can try it without systemd or access to a server.

| Snapshot | JSON state | Exit code | What the result tells you |
| --- | --- | ---: | --- |
| Healthy | `healthy` | 0 | systemd reported the unit as active and running. This does not prove the application is ready. |
| Failed | `unhealthy` | 1 | The unit failed. The report includes its own failure message and ignores the unrelated service in the same journal file. |
| Incomplete | `unknown` | 2 | The snapshot has no usable `Active:` field. Get a fresh snapshot rather than guessing. |

```sh
python3 triage.py --unit demo-api.service --status fixtures/healthy.status
python3 triage.py --unit demo-api.service --status fixtures/failed.status --journal fixtures/failed.journal
python3 triage.py --unit demo-api.service --status fixtures/incomplete.status
```

The failed and incomplete samples intentionally return nonzero. To inspect an exit code in a shell, run `echo $?` immediately after one command. A service marked inactive may have been stopped intentionally. Transitional states such as `activating` return `needs_review` (exit 2).

## Use a saved snapshot

Provide one UTF-8, English `systemctl status` excerpt for the requested service and optionally a standard short-format journal excerpt. Mixed-unit status snapshots return `unknown`. The journal check uses only messages explicitly tagged for that unit by systemd, not application messages quoting a systemd prefix. Redact input before sharing output: evidence lines can contain sensitive information. The included fixtures are synthetic; no production host was tested.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

GitHub Actions runs this same test suite. See the [project report](PROJECT_REPORT.md) for design choices and limitations.
