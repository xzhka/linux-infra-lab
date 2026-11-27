# Users and permissions

| Account | Type | Shell | Purpose | Why |
|---|---|---|---|---|
| artem | admin | bash | administration with sudo | the only account with sudo |
| alice | regular user | bash | SSH login, reads app logs | least privilege, no sudo |
| appsvc | service account | nologin | runs myapp-web and myapp-worker | a compromised service cannot log in or use sudo |
| ops | group | n/a | read access to app logs | access by group, not per person |

| Path | Owner:Group | Mode | Effect |
|---|---|---|---|
| /var/log/myapp | appsvc:ops | 750 | appsvc writes, ops reads, others denied |
| /opt/myapp | root:root | 755 | service reads its code but cannot modify it |

## Verification
- `sudo -u alice ls /var/log/myapp`: allowed
- `sudo -u alice touch /var/log/myapp/x.log`: denied (read-only)
- `sudo -u nobody ls /var/log/myapp`: denied

## Issue found during setup
alice was denied. `id alice` showed correct group membership, but `ls -ld` showed the
directory owned by root:root, so alice matched "others". Fixed with `chown appsvc:ops`.
Lesson: read owner, group and mode together.
