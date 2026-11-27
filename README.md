<h1 align="center">Linux Infrastructure & Monitoring Lab</h1>
<p align="center">
  <b>SSH-managed Linux server with Prometheus + Grafana monitoring, alerting and documented incident response</b><br>
  Ubuntu 26.04 on WSL2 · systemd · OpenSSH · Prometheus · Node Exporter · Grafana
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Ubuntu-26.04%20LTS-E95420?logo=ubuntu&logoColor=white" alt="Ubuntu 26.04">
  <img src="https://img.shields.io/badge/WSL-2-0078D6?logo=windows&logoColor=white" alt="WSL2">
  <img src="https://img.shields.io/badge/systemd-services-black?logo=systemd&logoColor=white" alt="systemd">
  <img src="https://img.shields.io/badge/OpenSSH-key--only-black?logo=openssh&logoColor=white" alt="OpenSSH">
  <img src="https://img.shields.io/badge/Prometheus-monitoring-E6522C?logo=prometheus&logoColor=white" alt="Prometheus">
  <img src="https://img.shields.io/badge/Grafana-dashboards-F46800?logo=grafana&logoColor=white" alt="Grafana">
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python 3">
</p>

A small Linux environment on Ubuntu 26.04 (WSL2) that I built, monitored and deliberately
broke to practice Linux administration and incident response: an SSH-managed server with
separate user and service accounts, two systemd services, Prometheus + Grafana monitoring
with alerting, and written incident reports.

<h2>▶ Incident reports: <a href="docs/incidents/01-service-stopped.md">01 Service stopped</a> · <a href="docs/incidents/02-broken-config.md">02 Broken config</a></h2>

## Contents

- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Documentation](#documentation)
- [Environment](#environment)
- [Users and permissions](#users-and-permissions)
- [SSH](#ssh)
- [Services](#services)
- [Monitoring](#monitoring)
- [Incident reports](#incident-reports)
- [Troubleshooting cheat sheet](#troubleshooting-cheat-sheet)
- [Setup summary](#setup-summary)
- [Lessons learned](#lessons-learned)

## Architecture

```mermaid
flowchart LR
  W[Windows host] -->|ssh via localhost forwarding| S[sshd :22]
  subgraph Ubuntu WSL2
    S
    A[myapp-web 127.0.0.1:8080]
    K[myapp-worker] -->|health check every 5 s| A
    N[node_exporter 127.0.0.1:9100]
    P[Prometheus 127.0.0.1:9090]
    G[Grafana :3000]
    P -->|scrape /metrics| N
    P -->|scrape /metrics| A
    G -->|queries| P
  end
```

Prometheus **pulls** metrics from each target every 15 s, evaluates the alert rules every
15 s, and Grafana only visualises: it queries Prometheus and never talks to the targets.
If a target stops answering, Prometheus records `up == 0`, which drives the `ServiceDown`
alert. Prometheus and node_exporter are bound to `127.0.0.1` because they have no login;
Grafana is the one component with its own authentication and a listening port.

## Tech stack

Ubuntu 26.04.1 LTS, WSL 3.0.5 (WSL 2 distro), systemd, OpenSSH, Python 3 (test workload),
Prometheus, Node Exporter, Grafana.

## Documentation

| Topic | File |
|---|---|
| Platform details and WSL limitations | [docs/environment.md](docs/environment.md) |
| Accounts and file permissions | [docs/users-and-permissions.md](docs/users-and-permissions.md) |
| SSH hardening and key login | [docs/ssh.md](docs/ssh.md) |
| Incident reports | [docs/incidents/](docs/incidents/) |

## Environment

| Item | Value |
|---|---|
| OS / kernel | Ubuntu 26.04.1 LTS, 6.18.58.1-microsoft-standard-WSL2 |
| Init | systemd as PID 1 |
| Resources | 24 CPUs, 15 GiB RAM, 4 GiB swap |
| Network | NAT; Windows reaches Linux via `localhost` forwarding |

WSL limitations that shaped the project (full list in [docs/environment.md](docs/environment.md)):
the 1007 GB root disk is a virtual maximum, so the full-disk scenario uses a small separate
filesystem; some WSL mounts are permanently full, so the disk alert watches only chosen mount
points; the NAT address can change after a restart.

## Users and permissions

| Account | Type | Purpose |
|---|---|---|
| `artem` | admin | administration with sudo |
| `alice` | regular user | SSH key login, reads app logs, no sudo |
| `appsvc` | service account (`nologin`) | runs both services; a compromised service cannot log in or use sudo |
| `ops` | group | read access to application logs |

`/var/log/myapp` is owned by `appsvc:ops` with mode `750`: the service writes, `ops` members
read, everyone else is denied. Application code in `/opt/myapp` is owned by root, so the
service cannot modify its own code. Details and verification: [docs/users-and-permissions.md](docs/users-and-permissions.md).

## SSH

Key-only login with `PermitRootLogin no`, `PasswordAuthentication no` and an `AllowUsers`
allowlist ([configs/10-lab.conf](configs/10-lab.conf)). The effective settings are verified
with `sshd -T` and by attempting forbidden logins. See [docs/ssh.md](docs/ssh.md).

## Services

| Service | Address | Runs as | Log |
|---|---|---|---|
| `myapp-web` | 127.0.0.1:8080 (`/health`, `/metrics`) | `appsvc` | `/var/log/myapp/app.log` |
| `myapp-worker` | none (polls the web app) | `appsvc` | `/var/log/myapp/worker.log` |

Both are systemd units ([systemd/](systemd/)) with `Restart=on-failure`. The worker uses
`Wants=` rather than `Requires=` on the web app, so it keeps running when the web app fails and
its log shows `health check FAILED`, which makes the dependency visible during incidents.
The web app exposes a `myapp_requests_total` counter at `/metrics`; the worker's health checks
produce a steady baseline of about 0.2 requests per second even without real traffic.

## Monitoring

- **Node Exporter** provides CPU, memory, disk, network and uptime metrics, shown in the
  community "Node Exporter Full" dashboard (Grafana ID 1860).
- **Scrape config**: [configs/prometheus.yml](configs/prometheus.yml) (jobs: `prometheus`, `node`, `myapp`).
- **Alert rules**: [configs/alert_rules.yml](configs/alert_rules.yml)

| Alert | Condition | For |
|---|---|---|
| `ServiceDown` | `up == 0` | 30 s |
| `HighCPU` | CPU busy above 80% | 1 min |
| `LowDiskSpace` | under 15% free on `/` or `/mnt/testdisk` | 1 min |

Alert delay is `for:` plus the evaluation interval plus the scrape interval, not `for:` alone.

![Node dashboard](screenshots/grafana-node-overview.png)

![ServiceDown firing](screenshots/alert-servicedown-firing.png)

## Incident reports

| # | Incident | Detection | Root cause | Report |
|---|---|---|---|---|
| 1 | Web service stopped | `ServiceDown` alert 43 s after the stop | Manual stop; `Restart=on-failure` does not restart manual stops | [01](docs/incidents/01-service-stopped.md) |
| 2 | Broken service configuration | `systemctl status`; alert about 50 s after the fault | `ExecStart` pointed to a missing file, causing a crash loop | [02](docs/incidents/02-broken-config.md) |

### Smaller issues found while building

| Issue | How it was found | Cause |
|---|---|---|
| `alice` denied on `/var/log/myapp` | `id alice`, then `ls -ld` | Directory owned by `root:root`, so alice matched "others" |
| SSH still accepted passwords | `Permission denied (publickey,password)` and `Failed password` in the journal | Hardening file had never been created |
| Alerts page empty | "No alerting rules defined"; no rule count in `promtool` output | `rule_files:` missing from `prometheus.yml` |
| Alert took minutes instead of seconds | Alert stayed Pending | Default `evaluation_interval` is 1 minute; set to 15 s |
| False alarm avoided | `df -hT` showed a 100%-full ext4 WSL mount | Disk rule narrowed to specific mount points |

## Troubleshooting cheat sheet

| Symptom | First commands | What to look for |
|---|---|---|
| Service down | `systemctl status X`, `journalctl -u X -n 50`, `ss -tlnp` | clean stop vs crash; the exact error in the journal; is anything listening |
| Permission denied | `id user`, `ls -ld path` | owner, group and mode together |
| Config change had no effect | `sshd -T`, `systemctl cat X`, `promtool check config` | the effective config, not the file you meant to write |
| Service up but unreachable | `ss -tlnp` | bound to `127.0.0.1` or `0.0.0.0` |
| Unit edit ignored | `systemctl daemon-reload` | systemd caches unit files |

## Setup summary

1. Check the platform: systemd running, resources, baseline (`docs/environment.md`).
2. Create accounts, group and log directory (`docs/users-and-permissions.md`).
3. Install `openssh-server`, add the key, apply `configs/10-lab.conf`, validate with `sshd -t`.
4. Copy `app/*.py` to `/opt/myapp`, install the units from `systemd/`, `daemon-reload`, `enable --now`.
5. Install `prometheus` and `prometheus-node-exporter`, bind them to `127.0.0.1`, apply `configs/prometheus.yml` and `configs/alert_rules.yml`, validate with `promtool`.
6. Install Grafana from Grafana's apt repository, add the Prometheus data source, import dashboard 1860.

## Lessons learned

- Check the effective state, not the file you meant to write: `sshd -T`, `systemctl cat`, `promtool check config`.
- Read owner, group and mode together; most "permission denied" cases are one of the three.
- `systemctl status` says that a service fails; the journal says why. A clean stop and a crash look different in the journal.
- Alert latency is `for:` plus the evaluation and scrape intervals, and the defaults are slower than they look.
- Check what a rule actually matches before loading it; a default filter would have fired on a healthy system.