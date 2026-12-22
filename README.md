# Linux Infrastructure & Monitoring Lab

**Two Linux machines, one monitoring stack, documented incident response.**
An SSH-managed Ubuntu lab on WSL2 and a firewalled Nginx + PHP-FPM + MariaDB + WordPress web server in VirtualBox, both watched by Prometheus and Grafana with alerting.
Ubuntu 26.04 · systemd · OpenSSH · ufw · Nginx · Prometheus · Node Exporter · Grafana

[![Ubuntu 26.04](https://img.shields.io/badge/Ubuntu-26.04%20LTS-E95420?logo=ubuntu&logoColor=white)](#tech-stack)
[![WSL2](https://img.shields.io/badge/WSL-2-0078D6?logo=windows&logoColor=white)](#environment)
[![VirtualBox](https://img.shields.io/badge/VirtualBox-VM-183A61?logo=virtualbox&logoColor=white)](#web-server-vm-web01)
[![systemd](https://img.shields.io/badge/systemd-services-black?logo=systemd&logoColor=white)](#services)
[![OpenSSH](https://img.shields.io/badge/OpenSSH-key--only-black?logo=openssh&logoColor=white)](#ssh)
[![Nginx](https://img.shields.io/badge/Nginx-web%20server-009639?logo=nginx&logoColor=white)](#web-server-vm-web01)
[![Prometheus](https://img.shields.io/badge/Prometheus-monitoring-E6522C?logo=prometheus&logoColor=white)](#monitoring)
[![Grafana](https://img.shields.io/badge/Grafana-dashboards-F46800?logo=grafana&logoColor=white)](#monitoring)
[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](#services)

I built this environment, monitored it and deliberately broke it to practise Linux administration and incident response. It has two parts:

- **WSL lab**: an SSH-managed server with separate user and service accounts, two systemd services, and the Prometheus + Grafana monitoring stack.
- **web01**: a VirtualBox VM running a WordPress site behind Nginx, with a firewall, key-only SSH, HTTPS, and monitoring from the WSL stack. I broke it on purpose (permissions, ports, configuration, the firewall, stopped services, a full disk), diagnosed each fault from logs and command output, and wrote a report for each one.

This is a learning lab, not production experience.

## ▶ Start here

- All 15 incident reports are in [docs/incidents/](docs/incidents); the index with detection and root cause is in the [incident table](#incident-reports).
- Good examples to read first: [03 PHP-FPM stopped](docs/incidents/03-php-fpm-stopped.md), [05 Nginx on the wrong port](docs/incidents/05-nginx-wrong-port.md) and [12 Nginx stopped, no alert](docs/incidents/12-nginx-stopped-no-alert.md).

## Contents

- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Documentation](#documentation)
- [Environment](#environment)
- [Users and permissions](#users-and-permissions)
- [SSH](#ssh)
- [Services](#services)
- [Web server VM (web01)](#web-server-vm-web01)
- [Monitoring](#monitoring)
- [Incident reports](#incident-reports)
- [Troubleshooting cheat sheet](#troubleshooting-cheat-sheet)
- [Setup summary](#setup-summary)
- [Known limits](#known-limits)
- [Lessons learned](#lessons-learned)

## Architecture

```mermaid
flowchart LR
  W["Windows host"] -->|"ssh via localhost forwarding"| S["sshd :22"]
  W -->|"ssh key login"| VS["sshd :22"]
  W -->|"http / https"| X

  subgraph WSL["Ubuntu WSL2"]
    S
    A["myapp-web 127.0.0.1:8080"]
    K["myapp-worker"] -->|"health check every 5 s"| A
    N["node_exporter 127.0.0.1:9100"]
    P["Prometheus 127.0.0.1:9090"]
    G["Grafana :3000"]
    P -->|"scrape /metrics"| N
    P -->|"scrape /metrics"| A
    G -->|"queries"| P
  end

  subgraph VM["VirtualBox VM web01 (192.168.0.74)"]
    FW{{"ufw: 22, 80, 443 open; 9100 from the PC only"}}
    VS
    X["Nginx :80 / :443"]
    F["PHP-FPM unix socket"]
    D[("MariaDB 127.0.0.1:3306")]
    E["node_exporter :9100"]
    X -->|"fastcgi"| F
    F -->|"WordPress queries"| D
  end

  P -->|"scrape every 15 s"| E
```

Prometheus **pulls** metrics from each target every 15 s, evaluates the alert rules every 15 s, and Grafana only visualises: it queries Prometheus and never talks to the targets. If a target stops answering, Prometheus records `up == 0`, which drives the `ServiceDown` alert. On the WSL side Prometheus and node_exporter are bound to `127.0.0.1` because they have no login; Grafana is the one component with its own authentication and a listening port.

On web01 the exporter listens on all addresses so that Prometheus can reach it from another machine, so the firewall is what protects it: port 9100 accepts connections only from the monitoring PC. Traffic from WSL leaves through Windows, so the VM sees the PC's address as the source.

## Tech stack

Ubuntu 26.04 LTS (WSL2 distro and VirtualBox VM), systemd, OpenSSH, ufw, Nginx 1.28, PHP-FPM 8.5, MariaDB 11.8, WordPress, OpenSSL (self-signed certificate), Python 3 (test workload), Prometheus, Node Exporter, Grafana.

## Documentation

| Topic | File |
| --- | --- |
| Platform details and WSL limitations | [docs/environment.md](docs/environment.md) |
| Accounts and file permissions | [docs/users-and-permissions.md](docs/users-and-permissions.md) |
| SSH hardening and key login | [docs/ssh.md](docs/ssh.md) |
| web01: collected system information | [docs/web-server/lab-info.txt](docs/web-server/lab-info.txt) |
| web01: Nginx site configuration | [configs/web-server/nginx-wordpress.conf](configs/web-server/nginx-wordpress.conf) |
| Incident reports | [docs/incidents/](docs/incidents) |

## Environment

### WSL lab

| Item | Value |
| --- | --- |
| OS / kernel | Ubuntu 26.04.1 LTS, 6.18.58.1-microsoft-standard-WSL2 |
| Init | systemd as PID 1 |
| Resources | 24 CPUs, 15 GiB RAM, 4 GiB swap |
| Network | NAT; Windows reaches Linux via `localhost` forwarding |

WSL limitations that shaped the project (full list in [docs/environment.md](docs/environment.md)): the 1007 GB root disk is a virtual maximum, so the full-disk scenario uses a small separate filesystem; some WSL mounts are permanently full, so the disk alert watches only chosen mount points; the NAT address can change after a restart.

### web01 (VirtualBox)

| Item | Value |
| --- | --- |
| OS / kernel | Ubuntu Server 26.04.1 LTS, 7.0.0-48-generic |
| Resources | 2 CPU cores, 4 GB RAM assigned (3.3 GiB visible to Ubuntu), 2 GiB swap, 11 GiB root filesystem |
| Network | Bridged: address `192.168.0.74` on the home network, reserved in the router by the VM's MAC address; reachable from the PC and from WSL |
| Administration | SSH from PowerShell, key login only |

## Users and permissions

| Account | Type | Purpose |
| --- | --- | --- |
| `artem` | admin | administration with sudo |
| `alice` | regular user | SSH key login, reads app logs, no sudo |
| `appsvc` | service account (`nologin`) | runs both services; a compromised service cannot log in or use sudo |
| `ops` | group | read access to application logs |

`/var/log/myapp` is owned by `appsvc:ops` with mode `750`: the service writes, `ops` members read, everyone else is denied. Application code in `/opt/myapp` is owned by root, so the service cannot modify its own code. Details and verification: [docs/users-and-permissions.md](docs/users-and-permissions.md).

## SSH

Key-only login with `PermitRootLogin no`, `PasswordAuthentication no` and an `AllowUsers` allowlist ([configs/10-lab.conf](configs/10-lab.conf)). The effective settings are verified with `sshd -T` and by attempting forbidden logins. See [docs/ssh.md](docs/ssh.md).

web01 uses key-only login as well: a password login attempt is refused with `Permission denied (publickey)`.

## Services

| Service | Address | Runs as | Log |
| --- | --- | --- | --- |
| `myapp-web` | 127.0.0.1:8080 (`/health`, `/metrics`) | `appsvc` | `/var/log/myapp/app.log` |
| `myapp-worker` | none (polls the web app) | `appsvc` | `/var/log/myapp/worker.log` |

Both are systemd units ([systemd/](systemd)) with `Restart=on-failure`. The worker uses `Wants=` rather than `Requires=` on the web app, so it keeps running when the web app fails and its log shows `health check FAILED`, which makes the dependency visible during incidents. The web app exposes a `myapp_requests_total` counter at `/metrics`; the worker's health checks produce a steady baseline of about 0.2 requests per second even without real traffic.

## Web server VM (web01)

A WordPress site on a classic LEMP stack, built as a realistic target for monitoring and fault-finding.

| Component | Detail |
| --- | --- |
| Nginx 1.28.3 | listens on 80 and 443, passes PHP to PHP-FPM over `unix:/run/php/php8.5-fpm.sock` |
| PHP-FPM 8.5 | `php8.5-fpm.service` |
| MariaDB 11.8 | bound to `127.0.0.1:3306`, not reachable from the network |
| WordPress | served at `http://192.168.0.74` (its address options are `http://`); HTTPS is also available on port 443 |
| Node Exporter | port 9100, scraped by Prometheus in WSL as job `web01` |

How it was built:

1. Ubuntu Server in a VirtualBox VM with a bridged network adapter; the address is reserved in the router by the VM's MAC address.
2. Key-only SSH: the public key is installed, then password login is switched off in a drop-in file and checked with `sshd -T`.
3. Nginx, PHP-FPM and MariaDB from `apt`; a database and a dedicated user for WordPress; WordPress under `/var/www/html/wordpress` with its own Nginx site file.
4. `ufw` with SSH allowed **before** the firewall is enabled, then HTTP and HTTPS.
5. A self-signed certificate for Nginx.
6. Node Exporter as a systemd service, with a firewall rule for the monitoring PC only; a `web01` scrape job in Prometheus; alert rules and a Grafana panel for the services.

### Firewall (ufw, default deny incoming)

| Port | Allowed from | Purpose |
| --- | --- | --- |
| 22/tcp | anywhere | SSH (key login only) |
| 80/tcp | anywhere | HTTP |
| 443/tcp | anywhere | HTTPS |
| 9100/tcp | `192.168.0.219` (the monitoring PC) only | Node Exporter |

Each rule was tested from another machine before and after it was added:

| Port | Before the rule (from WSL) | After the rule |
| --- | --- | --- |
| 9100 | `curl` timed out after 5 s | metrics returned |
| 443 | `curl` timed out after 5 s | TLS 1.3 handshake completed, certificate `CN=192.168.0.74` |

A closed port behind `ufw` produces a **timeout**, not "connection refused", because packets are dropped silently.

### HTTPS

A self-signed certificate (RSA 2048, 365 days, `CN` and subject alternative name `192.168.0.74`) is used by Nginx. Browsers show a "Not secure" warning because no certificate authority signed it; that is expected for a lab. It was created with:

```
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/web01.key -out /etc/ssl/certs/web01.crt \
  -subj "/CN=192.168.0.74" -addext "subjectAltName=IP:192.168.0.74"
```

The certificate expires on **21 December 2027**; renewal means repeating this command and reloading Nginx. The private key stays on the VM and is never committed to this repository.

## Monitoring

- **Node Exporter** provides CPU, memory, disk, network and uptime metrics for both machines, shown in the community "Node Exporter Full" dashboard (Grafana ID 1860); choose job `node` for WSL or `web01` for the VM.
- **Nginx panel**: a separate `web01 nginx` dashboard shows an UP/DOWN stat built from `node_systemd_unit_state{job="web01", name="nginx.service", state="active"}`. Node Exporter's systemd collector reports service state, so no extra exporter is needed.
- **Scrape config**: [configs/prometheus.yml](configs/prometheus.yml) (jobs: `prometheus`, `node`, `myapp`, `web01`).
- **Alert rules**: [configs/alert_rules.yml](configs/alert_rules.yml)

| Alert | Condition | For |
| --- | --- | --- |
| `ServiceDown` | `up == 0` (Prometheus cannot scrape the target) | 30 s |
| `HighCPU` | CPU busy above 80% | 1 min |
| `LowDiskSpace` | under 15% free on `/` or `/mnt/testdisk` | 1 min |
| `NginxDown` | `nginx.service` on web01 is not active | 30 s |
| `PhpFpmDown` | `php8.5-fpm.service` on web01 is not active | 30 s |

`ServiceDown` only knows whether the exporter answers, not whether the services behind it are healthy. `NginxDown` and `PhpFpmDown` were added after drills showed that a stopped Nginx or PHP-FPM raised no alert.

Alert delay is `for:` plus the evaluation interval plus the scrape interval, not `for:` alone. Measured on web01: Nginx stopped at 21:30:42 UTC, `NginxDown` became pending at 21:31:05 and fired about a minute after the stop.

![Node dashboard](screenshots/grafana-node-overview.png)

![ServiceDown firing](screenshots/alert-servicedown-firing.png)

## Incident reports

### WSL lab

| # | Incident | Detection | Root cause | Report |
| --- | --- | --- | --- | --- |
| 1 | Web service stopped | `ServiceDown` alert 43 s after the stop | Manual stop; `Restart=on-failure` does not restart manual stops | [01](docs/incidents/01-service-stopped.md) |
| 2 | Broken service configuration | `systemctl status`; alert about 50 s after the fault | `ExecStart` pointed to a missing file, causing a crash loop | [02](docs/incidents/02-broken-config.md) |

### web01: building and diagnosing faults

| # | Incident | Detection | Root cause | Report |
| --- | --- | --- | --- | --- |
| 3 | WordPress down while Nginx runs | Nginx `error.log` (cannot connect to the PHP-FPM socket), `systemctl status php8.5-fpm` | PHP-FPM was stopped, so its socket did not exist | [03](docs/incidents/03-php-fpm-stopped.md) |
| 4 | WordPress fails: config file unreadable | Nginx `error.log`: Permission denied on `wp-config.php` | File mode `000`; PHP runs as `www-data` | [04](docs/incidents/04-config-file-permissions.md) |
| 5 | Site unreachable on port 80 | `curl` failed instantly; `ss -tulpn` | Nginx listened on 8081 instead of 80 | [05](docs/incidents/05-nginx-wrong-port.md) |
| 6 | Works on the VM, times out from my PC | Browser timeout versus `curl` on the VM; `ufw status verbose` | ufw default deny; port not allowed | [06](docs/incidents/06-firewall-timeout.md) |
| 7 | SSH to the VM times out | VM console login screen showed a new address | The VM got a different address from the router | [07](docs/incidents/07-vm-address-changed.md) |
| 8 | WordPress page broken after the address change | Link targets in the browser still showed the old address | WordPress stores its own address in the database | [08](docs/incidents/08-wordpress-address-after-ip-change.md) |
| 9 | "Error establishing a database connection" | The error page; services and `nginx -t` were healthy | The database password in `wp-config.php` did not match | [09](docs/incidents/09-wrong-db-credentials.md) |
| 10 | Nginx will not start after a config change | `sudo nginx -t` | A missing semicolon, then a duplicate default server | [10](docs/incidents/10-nginx-config-errors.md) |
| 15 | SSH key not accepted; password login still on | `ssh -v`, `sshd -T` | WSL and Windows keys differ; a commented-out setting does nothing, so the default applied | [15](docs/incidents/15-ssh-key-and-password-login.md) |

### web01: monitoring drills

| # | Incident | Detection | Root cause | Report |
| --- | --- | --- | --- | --- |
| 11 | Low disk space | `LowDiskSpace` alert; `/` went from 55% to 88% used | A 3.5 GB test file created on purpose; found with `df` and `du` | [11](docs/incidents/11-low-disk-drill.md) |
| 12 | Nginx stopped, no alert | Grafana panel showed DOWN; `ServiceDown` stayed silent | `ServiceDown` watches only `up == 0`; fixed with the `NginxDown` rule | [12](docs/incidents/12-nginx-stopped-no-alert.md) |
| 13 | PHP-FPM stopped, site returns 502, no alert | 502 in the browser and `curl`; Nginx error log | The PHP-FPM socket disappeared; fixed by starting the service, `PhpFpmDown` added | [13](docs/incidents/13-php-fpm-502-no-alert.md) |
| 14 | Exporter port blocked | `curl` from WSL timed out | `ufw` silently dropped traffic to 9100; fixed with a rule limited to the monitoring PC | [14](docs/incidents/14-exporter-port-blocked.md) |

### Smaller issues found while building

| Issue | How it was found | Cause |
| --- | --- | --- |
| `alice` denied on `/var/log/myapp` | `id alice`, then `ls -ld` | Directory owned by `root:root`, so alice matched "others" |
| SSH still accepted passwords | `Permission denied (publickey,password)` and `Failed password` in the journal | Hardening file had never been created |
| Alerts page empty | "No alerting rules defined"; no rule count in `promtool` output | `rule_files:` missing from `prometheus.yml` |
| Alert took minutes instead of seconds | Alert stayed Pending | Default `evaluation_interval` is 1 minute; set to 15 s |
| False alarm avoided | `df -hT` showed a 100%-full ext4 WSL mount | Disk rule narrowed to specific mount points |
| `mysql_secure_installation` not found | `command not found` | The tool is named `mariadb-secure-installation` on this system |
| Firewall test passed before the rule existed | `curl` to the VM's own address worked with and without the 443 rule | Traffic to the machine's own address never goes through `ufw`; the test has to run from another machine |
| Node Exporter ran only while a terminal was open | `systemctl status` showed it inside a login session, not as a service | It was started by hand; replaced with the `prometheus-node-exporter` package, which runs as a systemd service |

## Troubleshooting cheat sheet

| Symptom | First commands | What to look for |
| --- | --- | --- |
| Service down | `systemctl status X`, `journalctl -u X -n 50`, `ss -tlnp` | clean stop vs crash; the exact error in the journal; is anything listening |
| Permission denied | `id user`, `ls -ld path` | owner, group and mode together |
| PHP "Permission denied" on a file | `ls -l`, `ps aux`, Nginx `error.log` | which user PHP runs as, and the file's owner, group and mode |
| Config change had no effect | `sshd -T`, `systemctl cat X`, `promtool check config` | the effective config, not the file you meant to write |
| Config test fails | `sudo nginx -t` | the reported line may be after the real mistake (a missing `;`); a second file in `sites-enabled` can duplicate a setting |
| Service up but unreachable | `ss -tlnp` | bound to `127.0.0.1` or `0.0.0.0`; the right port |
| Unit edit ignored | `systemctl daemon-reload` | systemd caches unit files |
| 502 Bad Gateway | `tail /var/log/nginx/error.log`, `systemctl status php8.5-fpm` | the upstream error in the Nginx log: errno 2 = socket missing, 13 = permission denied, 111 = connection refused |
| Page loads but looks broken | browser developer tools, link targets | the application builds links from a stored address that no longer matches |
| Port times out | `sudo ufw status`, `ss -tlnp` on the target; test from another machine | timeout = firewall drop; refused = nothing listening |
| SSH timeout after a restart | `ip addr` on the VM console | the address may have changed |
| Service broken but no alert | read the alert rule expression | `up` only proves the scrape works, not that every service behind it is healthy |

## Setup summary

1. Check the platform: systemd running, resources, baseline (`docs/environment.md`).
2. Create accounts, group and log directory (`docs/users-and-permissions.md`).
3. Install `openssh-server`, add the key, apply `configs/10-lab.conf`, validate with `sshd -t`.
4. Copy `app/*.py` to `/opt/myapp`, install the units from `systemd/`, `daemon-reload`, `enable --now`.
5. Install `prometheus` and `prometheus-node-exporter`, bind them to `127.0.0.1`, apply `configs/prometheus.yml` and `configs/alert_rules.yml`, validate with `promtool`.
6. Install Grafana from Grafana's apt repository, add the Prometheus data source, import dashboard 1860.
7. Build web01 as described in [Web server VM (web01)](#web-server-vm-web01), then add the `web01` scrape job, the Nginx and PHP-FPM alert rules and the Grafana panel.

## Known limits

- `NginxDown` and `PhpFpmDown` check the systemd state. They do not notice a service that is running but returning errors; for that, a probe of the site itself (for example the HTTP status) would be needed.
- Alerts appear on the Prometheus alerts page only. No notifications (email, chat) are sent yet.
- The self-signed certificate must be renewed by hand once a year.
- The firewall rule for port 9100 matches one IP address. If the PC's address changes, monitoring silently stops until the rule is updated.
- WordPress itself is still configured with `http://192.168.0.74`; HTTPS works on port 443, but WordPress does not redirect to it.

## Lessons learned

- Check the effective state, not the file you meant to write: `sshd -T`, `systemctl cat`, `promtool check config`.
- Read owner, group and mode together; most "permission denied" cases are one of the three.
- `systemctl status` says that a service fails; the journal says why. A clean stop and a crash look different in the journal.
- Alert latency is `for:` plus the evaluation and scrape intervals, and the defaults are slower than they look.
- Check what a rule actually matches before loading it; a default filter would have fired on a healthy system.
- A running web server does not mean a working site: check every link of the chain (Nginx, PHP-FPM, MariaDB).
- Test a firewall rule from another machine, before and after. A test from the server itself bypasses the firewall and proves nothing.
- A timeout and a refused connection mean different things: timeout points to a firewall drop, refused to nothing listening.
- For a 502, read the log of the component in front (Nginx) first; it names the upstream that failed and the error code.
- An alert is only as good as its expression. `up == 0` stayed silent while Nginx and PHP-FPM were stopped, so each service that matters needs its own rule, and each rule needs a deliberate failure to prove it fires.
- Applications can keep their own copy of settings such as their address; after an address change, check the application as well as the web server.
