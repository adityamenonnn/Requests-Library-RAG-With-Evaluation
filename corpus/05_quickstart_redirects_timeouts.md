# Redirects, Timeouts, and Errors

Source: https://requests.readthedocs.io/en/latest/user/quickstart/

## Redirection and History

By default, Requests will perform location redirection for all verbs **except HEAD**.

The `history` property of the Response object tracks redirection. `Response.history` is a list of `Response` objects created to complete the request, sorted from oldest to most recent.

For example, GitHub redirects all HTTP requests to HTTPS:

```python
>>> r = requests.get('http://github.com/')
>>> r.url
'https://github.com/'
>>> r.status_code
200
>>> r.history
[<Response [301]>]
```

### Disabling Redirects with `allow_redirects`

For GET, OPTIONS, POST, PUT, PATCH, or DELETE, you can disable redirect handling:

```python
>>> r = requests.get('http://github.com/', allow_redirects=False)
>>> r.status_code
301
>>> r.history
[]
```

For HEAD requests (which do NOT follow redirects by default), you can explicitly enable redirection:

```python
>>> r = requests.head('http://github.com/', allow_redirects=True)
>>> r.url
'https://github.com/'
>>> r.history
[<Response [301]>]
```

## Timeouts

You can tell Requests to stop waiting for a response after a given number of seconds with the `timeout` parameter:

```python
>>> requests.get('https://github.com/', timeout=0.001)
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
requests.exceptions.Timeout: HTTPConnectionPool(host='github.com', port=80): Request timed out. (timeout=0.001)
```

**Important:** `timeout` is NOT a time limit on the entire response download. An exception is raised if the server has not issued a response for `timeout` seconds (more precisely, if no bytes have been received on the underlying socket for `timeout` seconds).

**If no timeout is specified explicitly, requests do not time out.** Nearly all production code should use the `timeout` parameter in nearly all requests. Failure to do so can cause your program to hang indefinitely.

## Advanced Timeout: Connect vs Read Timeouts

The **connect** timeout is the number of seconds Requests will wait for your client to establish a connection to a remote machine. It's good practice to set connect timeouts to slightly larger than a multiple of 3 (the default TCP packet retransmission window).

The **read** timeout is the number of seconds the client will wait between bytes sent from the server. In 99.9% of cases, this is the time before the server sends the first byte.

```python
# Single value applies to both connect and read:
r = requests.get('https://github.com', timeout=5)

# Tuple sets connect and read separately:
r = requests.get('https://github.com', timeout=(3.05, 27))

# Wait forever (pass None explicitly):
r = requests.get('https://github.com', timeout=None)
```

**Note:** The connect timeout applies to each connection attempt to an IP address. If a domain resolves to multiple addresses (e.g., both IPv4 and IPv6), urllib3 will try each sequentially, which can multiply the effective timeout. An unresponsive server with both IPv4 and IPv6 addresses will have its perceived timeout doubled.

## Errors and Exceptions

Network problems (DNS failure, refused connection) raise `ConnectionError`.

`Response.raise_for_status()` raises `HTTPError` for 4XX and 5XX responses.

A timed-out request raises `Timeout`.

Exceeding the maximum redirect count raises `TooManyRedirects`.

All Requests exceptions inherit from `requests.exceptions.RequestException`.
