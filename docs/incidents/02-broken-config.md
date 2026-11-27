# Incident 02: broken service configuration

| | |
|---|---|
| Component | `myapp-web` systemd unit |
| Type | Invalid service configuration (simulated) |
| Detection | `systemctl status` and Prometheus alert `ServiceDown` |
| Time to detect | about 50 s (alert) |
| Total outage | 56 s |

## Incident description

The `ExecStart` line of `/etc/systemd/system/myapp-web.service` was changed from
`/opt/myapp/app.py` to `/opt/myapp/app2.py`, a file that does not exist. A backup of the
working unit file was saved first. The change was followed by `daemon-reload` and
`restart`, as it would be in a real configuration change.

## Timeline (UTC, 2026-11-27)

| Time | Event |
|---|---|
| 00:14:55 | Unit file edited, `daemon-reload`, `restart myapp-web` |
| 00:15:06 | Restart counter at 5: the service is crash-looping |
| 00:15:45 | Alert `ServiceDown` Firing (first sample, 15 s resolution) |
| 00:15:51 | Known-good unit restored, `daemon-reload`, `restart`, `/health` returns `ok` |

## Observed symptoms

- `systemctl status myapp-web` showed `activating (auto-restart)` with `Result: exit-code` and `status=2`, never `active (running)`.
- The restart counter in the journal kept climbing: a restart every 2-3 s.
- Nothing listening on port 8080.
- Prometheus: `up{job="myapp"} == 0`, alert `ServiceDown` Firing.

## Detection method

`systemctl status` showed the failure immediately, and the Prometheus alert `ServiceDown`
reached Firing at about 00:15:45, roughly 50 s after the change (30 s `for:` plus the 15 s
scrape and evaluation intervals).

## Investigation steps

1. **`systemctl status myapp-web`**: `activating (auto-restart)`, `code=exited, status=2`. This shows that the service fails, but not why.
2. **`journalctl -u myapp-web -n 20 --no-pager`**: the cause is in the log, repeated on every attempt:
   `python3: can't open file '/opt/myapp/app2.py': [Errno 2] No such file or directory`.
   systemd also logs `Main process exited, code=exited, status=2/INVALIDARGUMENT` and `Failed with result 'exit-code'`.
3. **`systemctl cat myapp-web`**: the effective unit shows `ExecStart=/usr/bin/python3 /opt/myapp/app2.py`.
4. **`ls -l /opt/myapp`**: only `app.py` and `worker.py` exist. The path in the unit does not match any file.

The restarts happened every 2-3 s because the unit has `Restart=on-failure` with
`RestartSec=2`: systemd kept retrying a start that could never succeed.

## Root cause

`ExecStart` referenced a file that does not exist. The service could not start, and
`Restart=on-failure` turned the failure into a crash loop instead of a clean stop.

## Resolution

```bash
sudo cp /tmp/myapp-web.service.good /etc/systemd/system/myapp-web.service
sudo systemctl daemon-reload
sudo systemctl restart myapp-web
```

`daemon-reload` is required after every unit file change, because systemd caches unit files
and would otherwise keep the old definition.

## Verification

```text
$ curl -s localhost:8080/health
ok
```

The service answered at 00:15:51, 56 s after the fault was introduced. `systemctl status
myapp-web` returned to `active (running)`.

## Lessons learned

- `systemctl status` shows that a service fails, and the journal shows why. Read both.
- Compare the effective configuration (`systemctl cat`) with what is on disk (`ls -l`) before changing anything.
- `Restart=on-failure` is not a fix for a configuration error: it only makes the failure loop.
- Keep a known-good copy of a file before editing it; the fix then takes seconds.
- After editing a unit file, `daemon-reload` is part of the change.