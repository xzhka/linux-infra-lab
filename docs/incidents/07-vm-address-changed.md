# Incident 07: SSH to the VM times out after a restart (address changed)

| | |
|---|---|
| Date | 2026-12-19 |
| System | Web server VM (bridged network, address from the router) |
| Type | Unplanned |
| Detected by | VM console login screen, `ip addr` |

## Symptom

```
ssh nonregareta@192.168.0.73
ssh: connect to host 192.168.0.73 port 22: Connection timed out
```

## Checks

1. Logged in on the VM through the VirtualBox console, which does not need the network. The VM was running.
2. The login screen showed the address of `enp0s3`: `192.168.0.74`, not `.73`.
3. `sudo ufw status verbose`: ports 22 and 80 allowed, so the firewall was fine.
4. `ssh nonregareta@192.168.0.74` from Windows reached the VM. SSH said the host key is the same one already known for `192.168.0.73`, so it was the same machine.

## Root cause

The VM's address comes from the router by DHCP, and after a restart it received a different
address. My PC was connecting to an address nobody used any more, which looks like a
timeout.

## Fix

Used the new address.

## Prevention

- Reserve an address for the VM in the router, using the VM's network card (MAC address), or configure a static address with netplan.
- When SSH times out after a restart, check the server's current address from the console before looking at the firewall or SSH.

## Takeaway

A timeout does not always mean a firewall: the address may simply have changed.