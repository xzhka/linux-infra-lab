# Incident 03: WordPress down while Nginx is running (PHP-FPM stopped)

| | |
|---|---|
| Date | 2026-12-18 |
| System | Web server VM (Nginx, PHP-FPM, MariaDB) |
| Type | Deliberate fault (practice) |
| Detected by | Nginx `error.log`, `systemctl status` |

## Symptom

The WordPress site stopped working, although Nginx itself was up.

## Fault introduced

```
sudo systemctl stop php8.5-fpm
```

## Checks

1. Nginx `error.log`: the last line showed that Nginx could not connect to the PHP-FPM socket.
2. `systemctl status nginx`: `active (running)`, so the web server was healthy.
3. `systemctl status php8.5-fpm`: `inactive (dead)`; the unit is `enabled`, so the stop was manual.
4. `ss -xlp`: no PHP-FPM socket listed.

## Evidence

```
[crit] connect() to unix:/run/php/php8.5-fpm.sock failed (2: No such file or directory)
while connecting to upstream, ... upstream: "fastcgi://unix:/run/php/php8.5-fpm.sock:"
```

```
nginx.service   Active: active (running) since Fri 2026-12-18 22:54:43 UTC
php8.5-fpm      Active: inactive (dead) since Fri 2026-12-18 22:59:01 UTC
```

## Root cause

PHP-FPM was stopped. While it is stopped its socket file does not exist, so Nginx had
nothing to pass PHP requests to, even though Nginx kept running.

## Fix

Started PHP-FPM again with `systemctl`; the socket reappeared and the site loaded normally.

## Prevention

- When a site is down, check every service in the chain (Nginx, PHP-FPM, MariaDB), not only the web server.
- Monitor PHP-FPM as well as Nginx, for example with an alert on the process or socket disappearing.

## Takeaway

`active (running)` for Nginx does not mean the site works. The error log named the missing
upstream, and `systemctl status` of the next service in the chain confirmed it.