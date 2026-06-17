# Timeouts (Advanced)

Source: https://requests.readthedocs.io/en/latest/user/advanced/

## Why Timeouts Matter

Most requests to external servers should have a timeout attached, in case the server is not responding in a timely manner. **By default, requests do not time out unless a timeout value is set explicitly.** Without a timeout, your code may hang for minutes or more.

## Connect Timeout vs Read Timeout

Requests differentiates between two types of timeouts:

### Connect Timeout

The **connect** timeout is the number of seconds Requests will wait for your client to establish a connection to a remote machine (corresponding to the `connect()` call on the socket).

It's good practice to set connect timeouts to slightly larger than a multiple of 3, which is the default TCP packet retransmission window.

### Read Timeout

The **read** timeout is the number of seconds the client will wait for the server to send a response. Specifically, it's the number of seconds that the client will wait *between* bytes sent from the server. In 99.9% of cases, this is the time before the server sends the first byte.

## Setting Timeout Values

### Single Value (applies to both connect and read):

```python
r = requests.get('https://github.com', timeout=5)
```

### Tuple (connect timeout, read timeout):

```python
r = requests.get('https://github.com', timeout=(3.05, 27))
```

### Wait Forever (explicit None):

```python
r = requests.get('https://github.com', timeout=None)
```

## What Happens When a Timeout is Exceeded

From the quickstart docs — if the server has not issued a response for `timeout` seconds (no bytes received on the underlying socket), a `requests.exceptions.Timeout` exception is raised:

```python
>>> requests.get('https://github.com/', timeout=0.001)
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
requests.exceptions.Timeout: HTTPConnectionPool(host='github.com', port=80): Request timed out. (timeout=0.001)
```

**Important:** `timeout` is NOT a time limit on the entire response download. It measures the time the server takes to start sending, not the time to finish.

## Important Notes

**Multiple IP addresses:** The connect timeout applies to each connection attempt to an IP address. If multiple addresses exist for a domain name (e.g., both IPv4 and IPv6), urllib3 will try each address sequentially until one successfully connects. An unresponsive server with both IPv4 and IPv6 addresses will have its perceived timeout **doubled**. Take this into account when setting connection timeouts.

**Wall clock vs socket time:** Neither the connect nor read timeouts are wall-clock times. The real-world elapsed time when a timeout fires may be greater than what you specified, because the timer measures socket activity, not calendar time.

## Quick Reference

| Parameter | Type | Meaning |
|-----------|------|---------|
| `timeout=5` | float/int | Both connect and read timeout = 5 seconds |
| `timeout=(3, 10)` | tuple | Connect timeout = 3s, read timeout = 10s |
| `timeout=None` | None | Wait forever (explicitly disables timeout) |
| *(omitted)* | — | Wait forever (default, dangerous in production) |
