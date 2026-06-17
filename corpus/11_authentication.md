# Authentication

Source: https://requests.readthedocs.io/en/latest/user/authentication/

## Basic Authentication

Many web services that require authentication accept HTTP Basic Auth. Requests supports it out of the box.

Using `HTTPBasicAuth` explicitly:

```python
>>> from requests.auth import HTTPBasicAuth
>>> basic = HTTPBasicAuth('user', 'pass')
>>> requests.get('https://httpbin.org/basic-auth/user/pass', auth=basic)
<Response [200]>
```

Shorthand — passing credentials as a tuple works identically:

```python
>>> requests.get('https://httpbin.org/basic-auth/user/pass', auth=('user', 'pass'))
<Response [200]>
```

### netrc Authentication

If no `auth` argument is provided, Requests attempts to get authentication credentials for the URL's hostname from the user's `netrc` file. The netrc file overrides raw HTTP authentication headers set with `headers=`.

If credentials for the hostname are found, the request is sent with HTTP Basic Auth.

Requests will search for the netrc file at `~/.netrc`, `~/_netrc`, or at the path specified by the `NETRC` environment variable.

netrc can be disabled per-session:

```python
>>> s = requests.Session()
>>> s.trust_env = False
```

## Digest Authentication

Requests supports Digest Authentication out of the box:

```python
>>> from requests.auth import HTTPDigestAuth
>>> url = 'https://httpbin.org/digest-auth/auth/user/pass'
>>> requests.get(url, auth=HTTPDigestAuth('user', 'pass'))
<Response [200]>
```

## OAuth 1 Authentication

OAuth 1 is supported via the `requests-oauthlib` library:

```python
>>> import requests
>>> from requests_oauthlib import OAuth1

>>> url = 'https://api.twitter.com/1.1/account/verify_credentials.json'
>>> auth = OAuth1('YOUR_APP_KEY', 'YOUR_APP_SECRET',
...               'USER_OAUTH_TOKEN', 'USER_OAUTH_TOKEN_SECRET')

>>> requests.get(url, auth=auth)
<Response [200]>
```

## OAuth 2 and OpenID Connect Authentication

The `requests-oauthlib` library also handles OAuth 2, the authentication mechanism underpinning OpenID Connect. Available flows:
- Web Application Flow
- Mobile Application Flow
- Legacy Application Flow
- Backend Application Flow

## Custom Authentication with AuthBase

Requests allows you to specify your own authentication mechanism. Any callable passed as the `auth` argument can modify the request before it is dispatched.

Authentication implementations are subclasses of `AuthBase` and must implement `__call__()`.

Example — a custom auth that sets a custom header:

```python
from requests.auth import AuthBase

class PizzaAuth(AuthBase):
    """Attaches HTTP Pizza Authentication to the given Request object."""
    def __init__(self, username):
        self.username = username

    def __call__(self, r):
        # Modify and return the request
        r.headers['X-Pizza'] = self.username
        return r
```

Using the custom auth:

```python
>>> requests.get('http://pizzabin.org/admin', auth=PizzaAuth('kenneth'))
<Response [200]>
```

The minimal form using an anonymous class:

```python
>>> class MyAuth(requests.auth.AuthBase):
...     def __call__(self, r):
...         # Implement my authentication
...         return r
...
>>> requests.get('https://httpbin.org/get', auth=MyAuth())
<Response [200]>
```

When an authentication handler is attached to a request, it is called during request setup. The `__call__` method must do whatever is required to make the authentication work. Some forms of authentication additionally add hooks to provide further functionality.

## Other Authentication

Other community-maintained authentication handlers include:
- Kerberos: `requests-kerberos`
- NTLM: `requests-ntlm`
