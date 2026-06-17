# Response Status Codes and Headers

Source: https://requests.readthedocs.io/en/latest/user/quickstart/

## Response Status Codes

You can check the response status code:

```python
>>> r = requests.get('https://httpbin.org/get')
>>> r.status_code
200
```

Requests also comes with a built-in status code lookup object for easy reference:

```python
>>> r.status_code == requests.codes.ok
True
```

## raise_for_status()

If you made a bad request (a 4XX client error or 5XX server error response), you can raise an exception with `Response.raise_for_status()`:

```python
>>> bad_r = requests.get('https://httpbin.org/status/404')
>>> bad_r.status_code
404

>>> bad_r.raise_for_status()
Traceback (most recent call last):
  File "requests/models.py", line 832, in raise_for_status
    raise http_error
requests.exceptions.HTTPError: 404 Client Error
```

For a successful response (e.g., status code 200), `raise_for_status()` returns `None` — it only raises for 4XX and 5XX codes:

```python
>>> r.raise_for_status()
None
```

## Response Headers

View the server's response headers using a Python dictionary:

```python
>>> r.headers
{
    'content-encoding': 'gzip',
    'transfer-encoding': 'chunked',
    'connection': 'close',
    'server': 'nginx/1.0.4',
    'x-runtime': '148ms',
    'etag': '"e1ca502697e5c9317743dc078f67693f"',
    'content-type': 'application/json'
}
```

The response headers dictionary is case-insensitive. According to RFC 7230, HTTP header names are case-insensitive, so all of these work:

```python
>>> r.headers['Content-Type']
'application/json'

>>> r.headers.get('content-type')
'application/json'
```

The headers dict is also special in that if the server sends the same header multiple times with different values, Requests combines them into a single mapping separated by commas (as per RFC 7230).

## Accessing the Request That Was Sent

Whenever a call is made to `requests.get()` and friends, two things happen:
1. A `Request` object is constructed and sent to the server
2. A `Response` object is generated from the server's reply

The `Response` object contains the original `Request` object:

```python
>>> r = requests.get('https://en.wikipedia.org/wiki/Monty_Python')

# Headers the server sent back:
>>> r.headers
{'content-length': '56170', ...}

# Headers we sent to the server:
>>> r.request.headers
{'Accept-Encoding': 'identity, deflate, compress, gzip',
'Accept': '*/*', 'User-Agent': 'python-requests/1.2.0'}
```

## Errors and Exceptions

In the event of a network problem (e.g., DNS failure, refused connection), Requests raises a `ConnectionError` exception.

`Response.raise_for_status()` raises an `HTTPError` if the HTTP request returned an unsuccessful status code (4XX or 5XX).

If a request times out, a `Timeout` exception is raised.

If a request exceeds the configured number of maximum redirections, a `TooManyRedirects` exception is raised.

All exceptions that Requests explicitly raises inherit from `requests.exceptions.RequestException`.

```python
# Exception hierarchy:
requests.exceptions.RequestException       # base class
    requests.exceptions.ConnectionError    # network problem (DNS, refused, etc.)
    requests.exceptions.HTTPError          # raised by raise_for_status() for 4XX/5XX
    requests.exceptions.Timeout            # request timed out
    requests.exceptions.TooManyRedirects   # too many redirects
```
