# Incident 10: Nginx will not start after a configuration change

| | |
|---|---|
| Date | 2026-12-16 |
| System | Web server VM (Nginx) |
| Type | Deliberate fault (practice), followed by a mistake of my own |
| Detected by | `sudo nginx -t`, `systemctl restart nginx` |

## Symptom

After I removed a semicolon from the site file, the configuration test failed. After I fixed
that, it still failed, and restarting the service failed too.

## Checks and evidence

1. First test, with the missing semicolon:

```
[emerg] invalid parameter "listen" in /etc/nginx/sites-enabled/default:23
nginx: configuration file /etc/nginx/nginx.conf test failed
```

(Run without `sudo`, the test also prints a warning about the `user` directive. That warning
only means the test ran without root privileges.)

2. After correcting the semicolon, the test still failed with a different error:

```
[emerg] a duplicate default server for 0.0.0.0:80 in /etc/nginx/sites-enabled/default:22
```

3. `sudo systemctl restart nginx`:

```
Job for nginx.service failed because the control process exited with error code.
```

## Root cause

1. A missing `;` at the end of a line. Nginx reads a directive until it finds a semicolon, so it took the next line (`listen ...`) as part of the previous one. The reported line number was the line **after** the real mistake.
2. A backup copy of the site file had been placed inside `sites-enabled`. Nginx loads every file in that folder, so two files declared the same default server for port 80.

## Fix

1. Added the missing semicolon.
2. Moved the backup copy out of `sites-enabled`.
3. `sudo nginx -t` reported success, then Nginx was started again and the site loaded.

## Prevention

- Run `sudo nginx -t` before every reload or restart. A failed `restart` stops the running service first and then cannot start it again.
- Keep backups and notes outside folders that the service loads.
- When an error names a line, read the line above it too.

## Takeaway

One mistake can hide another: the second error only appeared after the first was fixed, so run
the test again after every fix.
