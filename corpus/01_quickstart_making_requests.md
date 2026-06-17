# Making HTTP Requests with the Requests Library

Source: https://requests.readthedocs.io/en/latest/user/quickstart/

## Make a Request

Making a request with Requests is very simple. Begin by importing the Requests module:

```python
>>> import requests
```

To get a webpage:

```python
>>> r = requests.get('https://api.github.com/events')
```

This returns a `Response` object called `r`. All forms of HTTP request are equally simple:

```python
>>> r = requests.post('https://httpbin.org/post', data={'key': 'value'})
>>> r = requests.put('https://httpbin.org/put', data={'key': 'value'})
>>> r = requests.delete('https://httpbin.org/delete')
>>> r = requests.head('https://httpbin.org/get')
>>> r = requests.options('https://httpbin.org/get')
```

## Passing Parameters In URLs

You often want to send data in the URL's query string (the `?key=val` part). Requests lets you pass these as a dictionary using the `params` keyword argument:

```python
>>> payload = {'key1': 'value1', 'key2': 'value2'}
>>> r = requests.get('https://httpbin.org/get', params=payload)
>>> print(r.url)
https://httpbin.org/get?key2=value2&key1=value1
```

Any dictionary key whose value is `None` will not be added to the URL's query string.

You can also pass a list of items as a value to get repeated keys:

```python
>>> payload = {'key1': 'value1', 'key2': ['value2', 'value3']}
>>> r = requests.get('https://httpbin.org/get', params=payload)
>>> print(r.url)
https://httpbin.org/get?key1=value1&key2=value2&key2=value3
```

## Response Content

You can read the content of the server's response as text:

```python
>>> r = requests.get('https://api.github.com/events')
>>> r.text
'[{"repository":{"open_issues":0,"url":"https://github.com/...'
```

Requests will automatically decode content from the server. Most unicode charsets are seamlessly decoded. You can find out what encoding Requests is using and change it:

```python
>>> r.encoding
'utf-8'
>>> r.encoding = 'ISO-8859-1'
```

## Binary Response Content

Access the response body as bytes for non-text requests:

```python
>>> r.content
b'[{"repository":{"open_issues":0,"url":"https://github.com/...'
```

The `gzip` and `deflate` transfer-encodings are automatically decoded. The `br` (Brotli) transfer-encoding is automatically decoded if a Brotli library like `brotli` or `brotlicffi` is installed.

To create an image from binary data:

```python
>>> from PIL import Image
>>> from io import BytesIO
>>> i = Image.open(BytesIO(r.content))
```

## JSON Response Content

There is a built-in JSON decoder:

```python
>>> r = requests.get('https://api.github.com/events')
>>> r.json()
[{'repository': {'open_issues': 0, 'url': 'https://github.com/...'
```

If the JSON decoding fails, `r.json()` raises `requests.exceptions.JSONDecodeError`. Note that the success of `r.json()` does **not** indicate the success of the response — a 500 error can still return a JSON body. To check that a request is successful, use `r.raise_for_status()` or check `r.status_code`.

## Raw Response Content

To get the raw socket response, set `stream=True` in your initial request:

```python
>>> r = requests.get('https://api.github.com/events', stream=True)
>>> r.raw
<urllib3.response.HTTPResponse object at 0x101194810>
>>> r.raw.read(10)
b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\x03'
```

The recommended pattern for saving a streamed response to a file:

```python
with open(filename, 'wb') as fd:
    for chunk in r.iter_content(chunk_size=128):
        fd.write(chunk)
```

`Response.iter_content` automatically decodes `gzip` and `deflate` transfer-encodings. `Response.raw` is a raw stream of bytes and does not transform the content.

## Custom Headers

To add HTTP headers to a request, pass a `dict` to the `headers` parameter:

```python
>>> url = 'https://api.github.com/some/endpoint'
>>> headers = {'user-agent': 'my-app/0.0.1'}
>>> r = requests.get(url, headers=headers)
```

Important precedence rules for headers:
- Authorization headers set with `headers=` will be overridden if credentials are specified in `.netrc`, which in turn will be overridden by the `auth=` parameter.
- Authorization headers will be removed if you get redirected off-host.
- Proxy-Authorization headers will be overridden by proxy credentials provided in the URL.
- Content-Length headers will be overridden when Requests can determine the length of the content.

All header values must be a `string`, bytestring, or unicode.
