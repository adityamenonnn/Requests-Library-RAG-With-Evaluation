# Streaming Responses and Downloads

Source: https://requests.readthedocs.io/en/latest/user/advanced/

## Body Content Workflow

By default, when you make a request, the body of the response is **downloaded immediately**. You can defer downloading the response body until you access `Response.content` by using the `stream` parameter:

```python
tarball_url = 'https://github.com/psf/requests/tarball/main'
r = requests.get(tarball_url, stream=True)
```

At this point, only the response headers have been downloaded and the connection remains open. This lets you make content retrieval conditional:

```python
if int(r.headers['content-length']) < TOO_LONG:
    content = r.content
    ...
```

You can control the download workflow using:
- `Response.iter_content()` — iterate over the response content in chunks
- `Response.iter_lines()` — iterate over the response content line by line
- `Response.raw` — access the undecoded body directly from urllib3

**Important:** If you set `stream=True`, Requests cannot release the connection back to the pool unless you consume all the data or call `Response.close`. To ensure the connection is always closed, make the request within a `with` statement:

```python
with requests.get('https://httpbin.org/get', stream=True) as r:
    # Do things with the response here.
```

## Streaming Downloads

The recommended pattern to save a streamed download to a file:

```python
with open(filename, 'wb') as fd:
    for chunk in r.iter_content(chunk_size=128):
        fd.write(chunk)
```

`Response.iter_content` automatically decodes `gzip` and `deflate` transfer-encodings. `Response.raw` does not transform the content — it is a raw stream of bytes. Use `Response.iter_content` unless you specifically need the raw bytes.

`chunk_size` can be freely adjusted. Using `chunk_size=None` with `stream=True` causes data to be read as it arrives in whatever size chunks are received.

## Streaming Requests: iter_lines()

With `Response.iter_lines()` you can easily iterate over streaming APIs (like the Twitter Streaming API). Set `stream=True` and iterate with `iter_lines`:

```python
import json
import requests

r = requests.get('https://httpbin.org/stream/20', stream=True)

for line in r.iter_lines():
    if line:
        decoded_line = line.decode('utf-8')
        print(json.loads(decoded_line))
```

When using `decode_unicode=True` with `iter_lines()` or `iter_content()`, provide a fallback encoding in case the server doesn't provide one:

```python
r = requests.get('https://httpbin.org/stream/20', stream=True)

if r.encoding is None:
    r.encoding = 'utf-8'

for line in r.iter_lines(decode_unicode=True):
    if line:
        print(json.loads(line))
```

**Warning:** `iter_lines` is not reentrant safe. Calling this method multiple times causes some received data to be lost. If you need to call it from multiple places, use the resulting iterator object:

```python
lines = r.iter_lines()
first_line = next(lines)  # save or skip the first line

for line in lines:
    print(line)
```

## Streaming Uploads

To send large streams or files without reading them into memory, provide a file-like object for your body:

```python
with open('massive-body', 'rb') as f:
    requests.post('http://some.url/streamed', data=f)
```

Always open files in binary mode (`'rb'`), not text mode.

## Blocking vs Non-Blocking

With the default Transport Adapter in place, Requests does not provide any kind of non-blocking IO. `Response.content` will block until the entire response has been downloaded. The streaming features allow you to retrieve smaller quantities of the response at a time, but these calls still block.

For non-blocking IO, consider projects like `requests-threads`, `grequests`, `requests-futures`, or `httpx`.
