# Incident 04: WordPress fails because wp-config.php is unreadable

| | |
|---|---|
| Date | 2026-12-18 and 2026-12-19 |
| System | Web server VM (Nginx, PHP-FPM, MariaDB) |
| Type | Deliberate fault (practice) |
| Detected by | Nginx `error.log` |

## Symptom

The browser showed "This page isn't working. 192.168.0.73 is currently unable to handle
this request."

## Fault introduced

```
sudo chmod 000 wp-config.php
```

My first attempt looked harmless: I restarted only Nginx and the site still loaded. The
failure appeared after PHP-FPM was restarted (journal: `2026-12-19 13:26:36`).

## Checks

1. `ls -la` in the WordPress folder: `wp-config.php` had mode `----------`, owner `root`, group `www-data`.
2. `ps aux | grep php`: the PHP-FPM workers run as `www-data`.
3. Nginx `error.log`: PHP could not open the file.

## Evidence

```
----------  1 root www-data 3519 Dec 18 23:20 wp-config.php
```

```
PHP Warning: require_once(/var/www/html/wordpress/wp-config.php): Failed to open stream:
Permission denied in /var/www/html/wordpress/wp-load.php on line 50
PHP Fatal error: Uncaught Error: Failed opening required '/var/www/html/wordpress/wp-config.php'
```

## Root cause

The file had no permissions at all, so the `www-data` user that runs PHP could not read it.
The file is read by PHP-FPM, not by Nginx, which is why restarting Nginx changed nothing at
first. A likely explanation for the delay is that PHP-FPM was still running with the file it
had already loaded; the logs do not prove this.

## Fix

```
sudo chmod 644 wp-config.php
sudo systemctl restart nginx
```

The site loaded again.

## Prevention

- `wp-config.php` holds the database password, so `644` (readable by everyone) is more open than it should be. The better mode is `640` with owner `root` and group `www-data`: only the web user's group can read it.
- After a permission change, restart or reload the service that actually reads the file, then test.
- Check the user a service runs as (`ps aux`) before deciding which permissions it needs.

## Takeaway

A `500` error is different from a `502`: here PHP ran and failed on a file, and the
Nginx error log carried the PHP error message with the exact file and line.