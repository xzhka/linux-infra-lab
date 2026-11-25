# Users and permissions

| Account | Type | Purpose | Why |
|---|---|---|---|
| artem | admin | administration via sudo | Only account with sudo; day-to-day work |
| alice | regular user | can log in, read app logs, no sudo | Least privilege for a normal operator |
| appsvc | service account | runs the HTTP app and worker, no login | A compromised service can't log in or touch other users' files |
| ops | group | read access to /var/log/myapp | Grant log access to a group, not to individuals |

`/var/log/myapp`: owner `appsvc` (rwx), group `ops` (r-x), others none (mode 750).
