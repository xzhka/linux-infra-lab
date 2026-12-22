# Incident 08: WordPress page looks broken after the VM's address changed

| | |
|---|---|
| Date | 2026-12-20 to 2026-12-21 |
| System | Web server VM (Nginx, PHP-FPM, MariaDB, WordPress) |
| Type | Unplanned, follow-up to incident 07 |
| Detected by | Browser: page layout broken; link addresses in the browser status bar |

## Symptom

After the VM's address changed from `192.168.0.73` to `192.168.0.74` (incident 07), opening
`http://192.168.0.74` showed a broken, unstyled WordPress page. Hovering over links in the
page showed `192.168.0.73`, the old address.

## Checks

1. Opened the site at the new address: the page text came from the server, but the layout was broken.
2. Looked at the link targets in the browser: they still pointed to the old address.
3. Concluded that WordPress was building its links from a stored address, not from the address in the browser.

## Root cause

WordPress keeps its own address in the database (the `siteurl` and `home` options). Those
still contained `http://192.168.0.73`, so the page tried to load its styles and links from
an address that no longer answered.

## Fix

1. Took a VirtualBox snapshot before touching the database (`before-url--fix`).
2. Updated the two options (`siteurl` and `home`) in the WordPress database to `http://192.168.0.74` with an `UPDATE` statement limited to those two rows.
3. Reloaded the site: it worked at `192.168.0.74`.
4. Reserved the address in the router (TOTOLINK N350RT, Advanced, Device Management, IP/MAC Binding): MAC `08:00:27:70:B1:A9` is bound to `192.168.0.74`.

A later check with `sudo nginx -T` showed that the Nginx `server_name` still said `192.168.0.73`. It was harmless because the site file holds the only `server` block, but I changed it to `192.168.0.74` to match, tested with `sudo nginx -t` and reloaded Nginx.


## Prevention

- The router reservation keeps the VM on the same address after restarts, so this should not repeat. Confirming it takes a reboot of the VM and a check of its address.
- A static address configured inside the VM (netplan) would remove the dependency on the router altogether.
- Using a hostname instead of a bare IP address in WordPress would remove this class of problem.

## Takeaway

When a site works but looks broken, check what addresses its pages point to. An application
can keep its own copy of its address, separate from the web server configuration.
