# Environment

| Item | Value |
|---|---|
| OS | Ubuntu 26.04.1 LTS (Resolute Raccoon) |
| Kernel | 6.18.58.1-microsoft-standard-WSL2 |
| WSL | 3.0.5.0 (distro runs as WSL 2) |
| Init | systemd (PID 1), `is-system-running` = running |
| Resources | 24 CPUs, 15 GiB RAM, 4 GiB swap |
| Disk | 1007G virtual disk, about 2 GB used at start |
| Network | NAT, eth0 172.21.121.193/20; Windows reaches Linux through localhost forwarding |

## Baseline before any changes
- `systemctl --failed`: 0 units
- Only listeners: DNS on port 53 (systemd-resolved, plus a WSL-provided address with no visible process)

## WSL limitations found
- 1007G is the virtual disk maximum, not real free space, so the full-disk incident uses a small separate filesystem.
- WSL mounts that are always full: `/dev/sdb` (ext4, 97M, linux-headers) and `drivers` (9p, from Windows). The disk alert watches only `/` and `/mnt/testdisk`, so these cannot trigger false alarms.
- The NAT IP can change after a WSL restart, so use `localhost`.
- Network failures are hard to simulate because WSL controls the virtual network.
