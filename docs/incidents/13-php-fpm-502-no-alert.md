# Incident 13: PHP-FPM stopped, site returns 502, no alert (drill)

| | |
|---|---|
| Date | 2026-12-21 |
| System | web01 (Prometheus and Grafana in WSL watching the VM) |
| Type | Deliberate drill; the same fault as [incident 03](03-php-fpm-stopped.md), now with monitoring |
| Detected by | 502 in the browser and `curl`; Nginx `error.log` |

## Symptom

The WordPress site returned **502 Bad Gateway** in the browser and with `curl`. `NginxDown` and
`ServiceDown` stayed at 0 active alerts, and nothing watched PHP-FPM yet.

## Fault introduced

```
sudo systemctl stop php8.5-fpm
```

## Checks

1. `curl -kI -m 5 https://192.168.0.74` from WSL: `HTTP/1.1 502 Bad Gateway`.
2. Nginx `error.log`: named the upstream that failed.
3. `php8.5-fpm.log`: only recorded that the service was stopped, so the cause was not there.

## Evidence

```
[crit] connect() to unix:/run/php/php8.5-fpm.sock failed (2: No such file or directory)
while connecting to upstream ... request: "GET / HTTP/1.1"
```

```
[21-Dec-2026 21:44:06] NOTICE: Terminating ...
[21-Dec-2026 21:44:06] NOTICE: exiting, bye-bye!
```

## Root cause

PHP-FPM was stopped, so its socket file did not exist and Nginx had nothing to pass PHP
requests to. Nginx itself kept running, which is why `NginxDown` stayed silent. The number in
brackets helps: `(2: No such file or directory)` means the socket is gone, `(13: Permission
denied)` would mean it exists but Nginx may not use it, and `(111: Connection refused)` would
mean nothing is listening on it.

## Fix

Started PHP-FPM with `systemctl start php8.5-fpm`, and the site loaded again. Then added a rule
that watches the service itself:

```
- alert: PhpFpmDown
  expr: node_systemd_unit_state{name="php8.5-fpm.service",state="active"} == 0
  for: 30s
  labels:
    severity: critical
```

Proof: after the next stop, `PhpFpmDown` became pending at 21:49:50 UTC and fired about 30
seconds later, while `NginxDown` and `ServiceDown` stayed at 0 active. About 34 seconds after
PHP-FPM was started again, the alert was back to Inactive.

## Prevention

- One alert rule per service in the chain (Nginx, PHP-FPM, and later MariaDB).
- A probe of the site's HTTP status would catch this and similar faults from the user's side.

## Takeaway

For a 502, read the log of the component in front (Nginx). It names the failed upstream and the
error code, while the stopped service's own log only gives the time.
