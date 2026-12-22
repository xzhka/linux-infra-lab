# Incident 14: Node Exporter unreachable because ufw blocked port 9100

| | |
|---|---|
| Date | 2026-12-21 |
| System | web01 firewall (`ufw`), Prometheus in WSL |
| Type | Planned test while adding monitoring |
| Detected by | `curl` from WSL timed out |

## Symptom

From WSL, `curl -m 5 http://192.168.0.74:9100/metrics` failed, although Node Exporter was
running on the VM and listening on port 9100.

## Checks

1. `ss -tlnp` on the VM: `node_exporter` was listening on port 9100.
2. `sudo ufw status`: default deny for incoming traffic and no rule for 9100.
3. The failure was a **timeout**, not "connection refused": the packets were dropped, not rejected by a closed port.

## Evidence

```
curl: (28) Connection timed out after 5002 milliseconds
```

## Root cause

`ufw` drops incoming traffic that no rule allows, and nothing allowed port 9100.

## Fix

Opened the port only for the monitoring PC, not for the whole network. Traffic from WSL leaves
through Windows, so the VM sees the PC's address as the source:

```
sudo ufw allow from 192.168.0.219 to any port 9100 proto tcp comment 'node_exporter'
```

The same `curl` from WSL then returned metrics. The scrape job `web01` was then added to
`prometheus.yml` and the VM showed up as a target.

## A related finding

Node Exporter had first been started by hand from a terminal (`./node_exporter` showed up inside
an SSH session in `systemctl status`), so it would not survive closing the window or a reboot.
I replaced it with the `prometheus-node-exporter` package, which runs as a systemd service.

## Prevention

- Allow monitoring ports only from the monitoring host.
- Test every firewall rule from another machine, before and after. A test from the VM itself passes with or without the rule.
- The rule matches one IP address: if the PC's address changes, monitoring stops silently, so reserve the PC's address in the router or update the rule.

## Takeaway

A timeout points at a firewall drop and "refused" at nothing listening; the difference tells you
which side to look at.
