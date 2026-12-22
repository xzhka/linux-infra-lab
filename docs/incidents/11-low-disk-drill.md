# Incident 11: Low disk space on web01 (drill)

| | |
|---|---|
| Date | 2026-12-21 |
| System | web01 (Prometheus and Grafana in WSL watching the VM) |
| Type | Deliberate drill |
| Detected by | `LowDiskSpace` alert |

## Symptom

The `LowDiskSpace` alert went from Pending to Firing for web01.

## Fault introduced

A 3.5 GB test file in the home directory, to push free space on `/` below the alert's 15%
threshold:

```
fallocate -l 3.5G ~/bigfile
```

## Checks

1. `df -h /`: the root filesystem went from 55% to 88% used.
2. `sudo du -xh --max-depth=2 / | sort -h | tail`: the space was in `/home/nonregareta` (3.6 GB).

## Evidence

```
Filesystem                         Size  Used Avail Use% Mounted on
/dev/mapper/ubuntu--vg-ubuntu--lv   12G  5.8G  4.9G  55% /      (before)
/dev/mapper/ubuntu--vg-ubuntu--lv   12G  9.3G  1.4G  88% /      (with the test file)
```

## Root cause

The test file used the free space on the small root filesystem. At 88% used there was 12% free,
below the 15% threshold of the `LowDiskSpace` rule.

## Impact

The root filesystem reached 88% used with 1.4 GB free, not 100%.

## Fix

Deleted the file with `rm ~/bigfile`. `df -h /` showed 55% used again.

## Prevention

- An earlier warning level (for example 20% free) would give more time to react.
- Notifications would remove the need to watch the Alerts page.
- `df` finds the full filesystem and `du` finds what fills it; use them in that order.

## Takeaway

A small root filesystem fills quickly, so the alert threshold is what gives you time to react.
