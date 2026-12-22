# Incident 15: SSH key not accepted, then password login still enabled

| | |
|---|---|
| Date | 2026-12-19 |
| System | web01 (OpenSSH server), PowerShell and WSL as clients |
| Type | Unplanned, found while hardening SSH |
| Detected by | `ssh -v`, `sshd -T` |

## Symptom

1. After installing my public key from WSL, a login from PowerShell still asked for the VM password.
2. `sshd -T` reported that password login was still allowed, although I wanted it off.

## Checks

**Key not accepted.** `ssh -v` from PowerShell showed which key the client tried:

```
debug1: Offering public key: C:\Users\artem/.ssh/id_ed25519
debug1: Authentications that can continue: publickey,password
debug1: Next authentication method: password
```

The server refused the offered key and the client fell back to the password. The key installed
on the VM came from WSL: comparing fingerprints (`ssh-keygen -lf`) showed that the key in
`~/.ssh/authorized_keys` on the VM was different from the PowerShell key, and a login from WSL
worked without a password.

**Password login still on.** In `/etc/ssh/sshd_config` every `PasswordAuthentication` line was
commented out, yet the effective configuration said otherwise:

```
sudo sshd -T | grep -i passwordauth
passwordauthentication yes
```

`/etc/ssh/sshd_config.d/` contained `50-cloud-init.conf`, which I could not read without `sudo`
(its mode is `600`, owner root).

## Root cause

1. WSL and Windows each have their own `~/.ssh` folder and their own keys. The VM only knew the WSL key, so the Windows client was not recognised.
2. A commented-out line does nothing: SSH used its default (`yes`). Files in `sshd_config.d` are also read, and for each setting the first value read wins, so the real value has to be checked with `sshd -T`, not guessed from one file.

## Fix

Set `PasswordAuthentication no` in both places that can decide it: `/etc/ssh/sshd_config`
(line 78) and the drop-in `/etc/ssh/sshd_config.d/50-cloud-init.conf` (changed on 2026-12-19 at
21:33). `sshd_config` reads the files in `sshd_config.d` first, so the drop-in is the one that
can override the main file. Checked with `sudo grep -rn -i passwordauth` over both locations, then
with `sshd -T`, which reported the wanted values:

```
passwordauthentication no
pubkeyauthentication yes
```

Verified from PowerShell: a login forced to use only a password is refused, and normal logins
keep working with the key.

```
ssh -o PubkeyAuthentication=no nonregareta@192.168.0.73
Permission denied (publickey).
```

## Prevention

- Install the public key of the client you actually connect from, and check with `ssh -v` which key it offers.
- Check the effective SSH settings with `sshd -T` after every change, and keep a second session open while changing SSH or the firewall.
- Put your own settings in a separate drop-in file that sorts before `50-`, for example `01-hardening.conf`, instead of editing `50-cloud-init.conf`, which may be managed by cloud-init.
- Take a VM snapshot before hardening, and keep the VirtualBox console as a way in that does not depend on the network.

## Takeaway

Check the effective state, not the file you meant to write. The same applies to SSH settings
spread over several files.
