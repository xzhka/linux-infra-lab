# Incident 01: web service stopped

| | |
|---|---|
| Component | `myapp-web` (HTTP app on 127.0.0.1:8080) |
| Type | Service stopped (simulated) |
| Detection | Prometheus alert `ServiceDown` |
| Time to detect | 43 s |

## Incident description

The `myapp-web` service was stopped on purpose with `systemctl stop` to test whether the
monitoring stack detects an unavailable service and whether the dependent worker reacts as
expected.

## Timeline (UTC, 2026-11-27)

| Time | Event |
|---|---|
| 00:04:32 | `sudo systemctl stop myapp-web` |
| 00:05:15 | Alert `ServiceDown` is Firing (first sample, 15 s resolution) |
| 00:05:16 | First `health check FAILED` line in the worker log |
| about 00:06 | Service started again (last Firing sample at 00:06:15) |
| after 00:06:15 | Alert returns to Inactive |

## Observed symptoms

- `myapp-web` not answering on 127.0.0.1:8080.
- Worker log filled with `health check FAILED: <urlopen error [Errno 111] Connection refused>` every 5 s.
- `systemctl status myapp-web`: `inactive (dead)`.
- Prometheus: `up{job="myapp"} == 0`, alert `ServiceDown` Firing.

## Detection method

Prometheus alert rule `ServiceDown` (`up == 0` for 30 s). The alert reached Firing 43 s after
the fault: 30 s from `for:` plus the 15 s scrape and evaluation intervals.

![ServiceDown firing](../../screenshots/alert-servicedown-firing.png)

## Investigation steps

1. **Alerts page** (`localhost:9090/classic/alerts`): `ServiceDown` firing for job `myapp`, so the problem is the web app and not the host. The other two alerts stayed green.
2. **`systemctl status myapp-web`**: `Active: inactive (dead) since 00:04:32`.
3. **Journal lines** in the same output: `Stopping myapp-web.service`, `Deactivated successfully`, `Stopped myapp-web.service`. A deliberate stop looks like this, whereas a crash shows `Failed with result 'signal'` or `'exit-code'`.
4. **`sudo tail /var/log/myapp/worker.log`**: `Connection refused` on every health check. The worker itself was still running, which confirms the `Wants=` dependency: the worker survives and reports the failure.

## Root cause

The service was stopped manually. `Restart=on-failure` only restarts a service that fails,
so systemd correctly left a manually stopped service down. Nothing was wrong with the
application or its configuration.

## Resolution

```bash
sudo systemctl start myapp-web
```

## Verification

- Alerts page: `ServiceDown` back to Inactive, all three rules green.

![Alerts back to normal](../../screenshots/alert-servicedown-resolved.png)

The `/health` response and the worker log recovery were not captured during this run. The
checks used in incident 02 (`curl -s localhost:8080/health` and `tail` of `worker.log`) are
the ones to record next time.

## Lessons learned

- A clean stop and a crash are distinguishable in the journal, and the difference explains why systemd did not restart the service.
- With `Wants=`, the dependent worker keeps running and its log is a second source of evidence for the failure.
- Detection time is determined by `for:` plus the scrape and evaluation intervals, not by `for:` alone.