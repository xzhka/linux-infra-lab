# SSH access

Config: [configs/10-lab.conf](../configs/10-lab.conf), installed as `/etc/ssh/sshd_config.d/10-lab.conf`.

| Setting | Why |
|---|---|
| PermitRootLogin no | root is the most attacked account |
| PasswordAuthentication no | passwords can be guessed, keys cannot realistically |
| AllowUsers alice artem | allowlist: only named accounts may log in |

Key login: ED25519 key created on Windows, public key in `/home/alice/.ssh/authorized_keys`
(`.ssh` mode 700, file mode 600, otherwise sshd ignores it).

Windows reaches sshd because WSL2 forwards `localhost:<port>` into its NAT VM,
so `ssh alice@localhost` works.

## Verification
- `sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication|allowusers'`: shows active values
- `ssh -o PubkeyAuthentication=no alice@localhost`: `Permission denied (publickey).`
- `ssh root@localhost`: `Permission denied (publickey).`
- Log evidence: `sudo journalctl -u ssh | grep -E 'Accepted|Failed'`

## Issue found during setup
The first test ended with `Permission denied (publickey,password)` and the journal showed
`Failed password` lines. The hardening file did not exist yet, so the server still allowed
passwords. After creating it and reloading, the error became `(publickey)` only.
