# Session Objects and Connection Reuse

Source: https://requests.readthedocs.io/en/latest/user/advanced/

## Session Objects

The `Session` object allows you to persist certain parameters across requests. It also:
- Persists **cookies** across all requests made from the Session instance
- Uses `urllib3`'s **connection pooling** — if you're making several requests to the same host, the underlying TCP connection will be reused, which can result in a significant performance increase

A Session object has all the methods of the main Requests API.

### Persisting Cookies

```python
s = requests.Session()
s.get('https://httpbin.org/cookies/set/sessioncookie/123456789')
r = s.get('https://httpbin.org/cookies')
print(r.text)
# '{"cookies": {"sessioncookie": "123456789"}}'
```

### Setting Default Parameters on a Session

Sessions can provide default data to request methods via properties on the Session object:

```python
s = requests.Session()
s.auth = ('user', 'pass')
s.headers.update({'x-test': 'true'})

# Both 'x-test' and 'x-test2' are sent:
s.get('https://httpbin.org/headers', headers={'x-test2': 'true'})
```

Any dictionaries passed to a request method are **merged** with session-level values. Method-level parameters override session parameters.

### Method-Level Parameters Are NOT Persisted

Method-level parameters (like `cookies=`) are not persisted across requests, even with a session. This example sends cookies only on the first request:

```python
s = requests.Session()

r = s.get('https://httpbin.org/cookies', cookies={'from-my': 'browser'})
print(r.text)
# '{"cookies": {"from-my": "browser"}}'

r = s.get('https://httpbin.org/cookies')
print(r.text)
# '{"cookies": {}}'
```

### Removing a Session Key

To omit a session-level key from a single request, set the key's value to `None` in the method-level parameter. It will be automatically omitted.

### Sessions as Context Managers

Sessions can be used as context managers to ensure they are always closed:

```python
with requests.Session() as s:
    s.get('https://httpbin.org/cookies/set/sessioncookie/123456789')
```

The session is closed as soon as the `with` block exits, even if unhandled exceptions occurred.

## Keep-Alive

Keep-alive is **100% automatic** within a session, thanks to urllib3. Any requests made within a session automatically reuse the appropriate TCP connection.

Connections are only released back to the pool for reuse once all body data has been read. You must either:
- Set `stream=False` (the default), or
- Read the `content` property of the `Response` object

to ensure the connection is released properly.

## Connection Pooling

Sessions use urllib3's connection pool internally. This means:
- TCP handshakes are not repeated for the same host
- You get HTTP persistent connections (keep-alive) automatically
- This provides significant performance benefits for multiple requests to the same server

## The Request and Response Object Relationship

Whenever a call is made to `requests.get()` and friends, two things happen:
1. A `Request` object is constructed and sent to the server
2. A `Response` object is generated once Requests gets a response back

The `Response` object contains all information returned by the server, and also contains the original `Request` object:

```python
>>> r = requests.get('https://en.wikipedia.org/wiki/Monty_Python')
>>> r.headers          # headers the server sent back
>>> r.request.headers  # headers we sent to the server
```
