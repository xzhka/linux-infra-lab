# Incident 05: Site unreachable because Nginx listened on the wrong port

| | |
|---|---|
| Date | 2026-12-19 |
| System | Web server VM (Nginx, PHP-FPM, MariaDB) |
| Type | Blind exercise (the fault was applied by a prepared command that I did not read in advance) |
| Detected by | `curl`, `ss -tulpn` |

## Symptom

The website stopped opening from the browser.

## Checks

1. `sudo ufw status`: `inactive`, so the firewall was not the cause.
2. `curl -I http://192.168.0.73` from the VM: failed immediately.
3. `sudo ss -tulpn`: Nginx was listening on port 8081 and nothing was listening on port 80.
4. Opened `/etc/nginx/sites-enabled/wordpress` and found the `listen` lines.

## Evidence

```
curl: (7) Failed to connect to 192.168.0.73 port 80 after 0 ms: Could not connect to server
```

```
tcp   LISTEN 0   511   0.0.0.0:8081   0.0.0.0:*   users:(("nginx",...))
```

(No line for `0.0.0.0:80` in the listing.)

## Root cause

The `listen` port in the Nginx site file was `8081` instead of `80`, so nothing answered on
port 80.

## Fix

1. Changed the `listen` lines in `/etc/nginx/sites-enabled/wordpress` back to port 80.
2. `sudo nginx -t`: syntax ok, test successful.
3. `sudo systemctl restart nginx`.
4. `sudo ss -tulpn`: Nginx on `0.0.0.0:80`. The site loaded in the browser.

## Prevention

- After every Nginx change, check the listening port with `ss -tulpn` and request the page with `curl -I`, in addition to `nginx -t`: a valid configuration can still be the wrong configuration.
- Keep site configuration under version control so an unexpected change shows up in a diff.
- Add an HTTP check to monitoring so a closed port raises an alert.

## Takeaway

An instant `Failed to connect` means the machine answered and nothing was listening on that
port. A timeout would have pointed to a firewall or the network instead.