# Cookies in Requests

Source: https://requests.readthedocs.io/en/latest/user/quickstart/

## Reading Cookies from a Response

If a response contains cookies, you can access them directly:

```python
>>> url = 'http://example.com/some/cookie/setting/url'
>>> r = requests.get(url)
>>> r.cookies['example_cookie_name']
'example_cookie_value'
```

## Sending Cookies with a Request

To send your own cookies to the server, use the `cookies` parameter:

```python
>>> url = 'https://httpbin.org/cookies'
>>> cookies = dict(cookies_are='working')
>>> r = requests.get(url, cookies=cookies)
>>> r.text
'{"cookies": {"cookies_are": "working"}}'
```

## RequestsCookieJar

Cookies are returned in a `RequestsCookieJar`, which acts like a `dict` but also offers a more complete interface, suitable for use over multiple domains or paths:

```python
>>> jar = requests.cookies.RequestsCookieJar()
>>> jar.set('tasty_cookie', 'yum', domain='httpbin.org', path='/cookies')
>>> jar.set('gross_cookie', 'blech', domain='httpbin.org', path='/elsewhere')
>>> url = 'https://httpbin.org/cookies'
>>> r = requests.get(url, cookies=jar)
>>> r.text
'{"cookies": {"tasty_cookie": "yum"}}'
```

Note how only `tasty_cookie` was sent — `gross_cookie` was set on the `/elsewhere` path and does not match the `/cookies` path of the request. The `RequestsCookieJar` handles path-scoped cookies correctly.

Cookie jars can be passed in to requests just like a plain dict.

## Cookies in Sessions

Sessions automatically persist cookies across all requests made from the Session instance. This means you don't need to manually track cookies between requests:

```python
s = requests.Session()
s.get('https://httpbin.org/cookies/set/sessioncookie/123456789')
r = s.get('https://httpbin.org/cookies')
print(r.text)
# '{"cookies": {"sessioncookie": "123456789"}}'
```

Note: method-level `cookies` parameters are NOT persisted across requests, even when using a session. Only session-level cookies persist:

```python
s = requests.Session()

r = s.get('https://httpbin.org/cookies', cookies={'from-my': 'browser'})
print(r.text)
# '{"cookies": {"from-my": "browser"}}'

r = s.get('https://httpbin.org/cookies')
print(r.text)
# '{"cookies": {}}'    <-- the method-level cookie did not persist
```

To manually add cookies to a session, use the Cookie utility functions to manipulate `Session.cookies`.
