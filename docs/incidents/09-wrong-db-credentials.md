# Incident 09: "Error establishing a database connection"

| | |
|---|---|
| Date | 2026-12-18 |
| System | Web server VM (Nginx, PHP-FPM, MariaDB, WordPress) |
| Type | Deliberate fault (practice) |
| Detected by | The WordPress error page |

## Symptom

The site showed WordPress's "Error establishing a database connection" page. The page lists
three possible causes: wrong username or password in `wp-config.php`, a wrong database host
name, or a database server that is down.

## Fault introduced

A wrong database password in `wp-config.php`.

## Checks

1. Checked the status of the services and ran `sudo nginx -t`: everything was healthy, so the web server and PHP were not the problem.
2. WordPress writes no log file by default, so there was no log line to read. The evidence was the error page and the fact that the only thing I had changed was the credentials in `wp-config.php`.

## Root cause

The database password in `wp-config.php` did not match the password of the MariaDB user that
WordPress uses, so PHP could not log in to the database.

## Fix

Put the correct password back in `wp-config.php`; the site loaded again.

## Prevention

- The error page names three different causes. Tell them apart one by one: check that MariaDB is running, check the host name in the config, and try the same user and password with the `mariadb` command-line client. A failed login there proves the credentials are wrong.
- Keep the working configuration safe before editing it, outside the web root and outside Git, because the file contains a password.
- A monitoring check on the site's HTTP response would show this fault, which no service-state alert can see.

## Takeaway

When the application writes no log, work from the outside in: confirm each component of the chain
is healthy, then test the connection between the two components that are left.
