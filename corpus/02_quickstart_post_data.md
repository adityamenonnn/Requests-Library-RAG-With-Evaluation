# POST Requests: data vs json vs files

Source: https://requests.readthedocs.io/en/latest/user/quickstart/

## More Complicated POST Requests: the `data` Parameter

To send form-encoded data (like an HTML form), pass a dictionary to the `data` argument. It is automatically form-encoded when the request is made:

```python
>>> payload = {'key1': 'value1', 'key2': 'value2'}
>>> r = requests.post('https://httpbin.org/post', data=payload)
>>> print(r.text)
{
  ...
  "form": {
    "key2": "value2",
    "key1": "value1"
  },
  ...
}
```

The `data` argument can also take multiple values for the same key, using either a list of tuples or a dict with lists as values:

```python
>>> payload_tuples = [('key1', 'value1'), ('key1', 'value2')]
>>> r1 = requests.post('https://httpbin.org/post', data=payload_tuples)
>>> payload_dict = {'key1': ['value1', 'value2']}
>>> r2 = requests.post('https://httpbin.org/post', data=payload_dict)
>>> r1.json()['form'] == r2.json()['form']
True
```

If you pass a **string** instead of a dict to `data`, it is posted directly without form-encoding:

```python
>>> import json
>>> url = 'https://api.github.com/some/endpoint'
>>> payload = {'some': 'data'}
>>> r = requests.post(url, data=json.dumps(payload))
```

**Important:** passing a raw string via `data=` will NOT set the `Content-Type` header to `application/json` automatically.

## The `json` Parameter

If you want to send JSON and have `Content-Type: application/json` set automatically, use the `json` parameter (added in version 2.4.2):

```python
>>> url = 'https://api.github.com/some/endpoint'
>>> payload = {'some': 'data'}
>>> r = requests.post(url, json=payload)
```

The `json` parameter is ignored if either `data` or `files` is passed.

**Summary of differences:**
- `params` — adds key/value pairs to the URL query string (used with GET)
- `data` — sends form-encoded body (`application/x-www-form-urlencoded`) when given a dict, or raw bytes/string when given a string
- `json` — serializes the dict to JSON and sets `Content-Type: application/json` automatically

## POST a Multipart-Encoded File: the `files` Parameter

Requests makes it simple to upload multipart-encoded files:

```python
>>> url = 'https://httpbin.org/post'
>>> files = {'file': open('report.xls', 'rb')}
>>> r = requests.post(url, files=files)
```

You can set the filename, content_type and headers explicitly:

```python
>>> files = {'file': ('report.xls', open('report.xls', 'rb'), 'application/vnd.ms-excel', {'Expires': '0'})}
>>> r = requests.post(url, files=files)
```

You can also send strings to be received as files:

```python
>>> files = {'file': ('report.csv', 'some,data,to,send\nanother,row,to,send\n')}
>>> r = requests.post(url, files=files)
```

**Warning:** Always open files in binary mode (`'rb'`), not text mode. Requests may attempt to provide the `Content-Length` header based on the number of *bytes*, and errors can occur if the file is opened in text mode.

## POST Multiple Files

To send multiple files in one request, set `files` to a list of tuples of `(form_field_name, file_info)`:

```python
>>> multiple_files = [
...     ('images', ('foo.png', open('foo.png', 'rb'), 'image/png')),
...     ('images', ('bar.png', open('bar.png', 'rb'), 'image/png'))]
>>> r = requests.post(url, files=multiple_files)
```

## Streaming Uploads

For very large files, use streaming uploads to avoid reading the entire file into memory:

```python
with open('massive-body', 'rb') as f:
    requests.post('http://some.url/streamed', data=f)
```

## Chunk-Encoded Requests

To send a chunk-encoded request, provide a generator for your body:

```python
def gen():
    yield 'hi'
    yield 'there'

requests.post('http://some.url/chunked', data=gen())
```

For chunk-encoded responses, iterate with `Response.iter_content()`. With `stream=True`, call `iter_content` with `chunk_size=None` to iterate chunk-by-chunk, or set an integer to cap the maximum chunk size.
