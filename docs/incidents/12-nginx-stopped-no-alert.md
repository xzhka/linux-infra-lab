# Incident 12: Nginx stopped and no alert fired (drill)

| | |
|---|---|
| Date | 2026-12-21 |
| System | web01 (Prometheus and Grafana in WSL watching the VM) |
| Type | Deliberate drill |
| Detected by | Grafana Nginx panel (DOWN); the existing alert stayed silent |

## Symptom

With Nginx stopped, the `web01 nginx` panel in Grafana showed DOWN, but `ServiceDown` showed
0 active alerts. I had predicted that it would fire, and I was wrong.

## Fault introduced

```
sudo systemctl stop nginx
```

## Checks

1. `systemctl status nginx`: `inactive (dead) since Mon 2026-12-21 21:30:42 UTC`.
2. Grafana panel built from `node_systemd_unit_state{job="web01", name="nginx.service", state="active"}`: DOWN, and back to UP after the service was started.
3. Prometheus alerts page: `ServiceDown` inactive.

## Root cause

`ServiceDown` fires on `up == 0`, which only means Prometheus could not scrape the exporter.
Node Exporter was still running, so the scrape succeeded and `up` stayed 1 even though Nginx
was stopped. The alert watched the exporter, not the web server.

## Fix

Added a rule for the service itself to `configs/alert_rules.yml`:

```
- alert: NginxDown
  expr: node_systemd_unit_state{name="nginx.service",state="active"} == 0
  for: 30s
  labels:
    severity: critical
```

`promtool check rules` reported 4 rules, then Prometheus was restarted. Measured with the rule
loaded: Nginx stopped at 21:30:42 UTC, `NginxDown` became pending at 21:31:05 and fired about a
minute after the stop. The delay comes from the scrape interval, the rule evaluation interval and
the `for: 30s` time added together. Grafana showed the change faster because it only draws the
latest scraped value.

## Prevention

- Every service that matters gets its own alert rule.
- Test each new rule with a deliberate failure; a rule that has never fired is unproven.
- The rule checks the systemd state only: a running Nginx that returns errors would not fire it.

## Takeaway

`up == 0` proves that the monitoring path works, not that the services behind it are healthy.
