# Linux Service Health Triage

A small, AI-assisted Python CLI for inspecting saved Linux systemd service snapshots without logging in to a server. It reads a plain-text status excerpt and, optionally, a journal excerpt for one named service. It prints JSON with a preliminary state, supporting evidence, and manual checks. It never executes commands, accesses the network, or restarts services.

## Actual execution evidence

**Failed-service diagnosis.** This is the real output from running the CLI locally with the included synthetic fixture. The reported state is unhealthy, and the exit code is 1. The image renders the captured command and output; no production host was used.

![Actual Linux CLI output](linux-cli-output.png)

**Automated tests (10/10 passed).** Screenshot from the release GitHub Actions run on December 21, 2026.

![Actual GitHub Actions test results](https://github.com/imranktk844-sys/linux-service-health-triage-release/raw/50d690e5d3b8bfb813792f1b1ebfd6145023c538/linux-ci-tests.jpg)

[View the original CI job and logs](https://github.com/imranktk844-sys/linux-service-health-triage-release/actions/runs/50811220274/job/156809571576).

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

## Collect snapshots from an authorized Linux host

These read-only commands capture one service without restarting it. Replace `nginx.service` with an existing service you are authorized to inspect. Run in a private directory; `umask 077` restricts access to newly created files.

```sh
umask 077
unit=nginx.service
LC_ALL=C SYSTEMD_COLORS=0 systemctl status --no-pager --full --lines=0 "$unit" > service.status
LC_ALL=C SYSTEMD_COLORS=0 journalctl --unit="$unit" --output=short --lines=50 --no-pager > service.journal
```

A nonzero `systemctl status` exit code may indicate a stopped or failed service; keep the captured status if it is valid. If journal access is denied, omit the journal argument rather than bypassing access controls. Inspect and redact sensitive values before moving the files. Each input must be under 1 MiB.

From the CLI repository, using local copies of those snapshots:

```sh
python3 triage.py --unit nginx.service --status service.status --journal service.journal
```

This collection example is based on the official [systemctl](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html) and [journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html) manuals. It has not been tested on a live production host.
