# Incident 06: Service works on the VM but times out from my PC (ufw)

| | |
|---|---|
| Date | 2026-12-19 |
| System | Web server VM, firewall ufw |
| Type | Deliberate exercise (practice) |
| Detected by | Browser timeout versus `curl` on the VM, `ufw status verbose` |

## Symptom

A test web server on port 9000 answered on the VM itself, but the page timed out from the
browser on my Windows PC.

## Setup

A temporary web server on the VM: `python3 -m http.server 9000`. The firewall rules at that
point allowed only SSH (22) and HTTP (80).

## Checks

1. `curl -I http://192.168.0.73:9000` on the VM: `HTTP/1.0 200 OK`.
2. Browser on Windows: the connection timed out.
3. `sudo ufw status verbose`: active, default deny for incoming traffic, only ports 22 and 80 allowed.

## Evidence

```
HTTP/1.0 200 OK
Server: SimpleHTTP/0.6 Python/3.14.4
```

```
Default: deny (incoming), allow (outgoing), disabled (routed)
22/tcp   ALLOW IN   Anywhere
80/tcp   ALLOW IN   Anywhere
```

## Root cause

Port 9000 was not allowed by the firewall, whose default is to deny incoming traffic, so
packets from my PC were dropped. Requests made on the VM to its own address are delivered
locally and never arrive as incoming network traffic, so they succeeded.

## Fix and cleanup

1. `sudo ufw allow 9000/tcp`: the page opened in the browser.
2. Removed the rule again; the final `ufw status verbose` lists only 22 and 80.
3. Stopped the test server.

## Prevention

- Always test from another machine as well: a test from the server itself does not prove the network path works.
- Open only the ports a service needs, and remove temporary rules afterwards.

## Takeaway

Two different failures look different from the client:

- Instant "connection refused": the machine answered, but nothing is listening on that port (see incident 05).
- Timeout: the packets were dropped on the way, typically by a firewall (this incident).