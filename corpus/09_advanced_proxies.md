# Proxy Configuration

Source: https://requests.readthedocs.io/en/latest/user/advanced/

## Proxies

If you need to use a proxy, configure individual requests with the `proxies` argument:

```python
import requests

proxies = {
  'http': 'http://10.10.1.10:3128',
  'https': 'http://10.10.1.10:1080',
}

requests.get('http://example.org', proxies=proxies)
```

Alternatively, configure it once for an entire Session:

```python
import requests

proxies = {
  'http': 'http://10.10.1.10:3128',
  'https': 'http://10.10.1.10:1080',
}
session = requests.Session()
session.proxies.update(proxies)

session.get('http://example.org')
```

**Warning:** Setting `session.proxies` may behave differently than expected. Values provided will be overwritten by environmental proxies (those returned by `urllib.request.getproxies`). To ensure proxy usage in the presence of environment proxies, explicitly specify the `proxies` argument on all individual requests.

## Environment Variable Proxies

When the proxies configuration is not overridden per request, Requests relies on proxy configuration defined by standard environment variables:

```bash
$ export HTTP_PROXY="http://10.10.1.10:3128"
$ export HTTPS_PROXY="http://10.10.1.10:1080"
$ export ALL_PROXY="socks5://10.10.1.10:3434"
```

Uppercase variants (`HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`, `ALL_PROXY`) are also supported.

## HTTP Basic Auth with Proxies

Use the `http://user:password@host/` syntax:

```bash
$ export HTTPS_PROXY="http://user:pass@10.10.1.10:1080"
```

Or in code:

```python
proxies = {'http': 'http://user:pass@10.10.1.10:3128/'}
```

**Warning:** Storing sensitive username and password information in an environment variable or a version-controlled file is a security risk and is highly discouraged.

## Proxy for a Specific Scheme and Host

To give a proxy for a specific scheme and host, use the `scheme://hostname` form for the key:

```python
proxies = {'http://10.20.1.128': 'http://10.10.1.10:5323'}
```

This will match for any request to the given scheme and exact hostname. Note that proxy URLs must include the scheme.

## SOCKS Proxies

Added in version 2.10.0. Requests also supports proxies using the SOCKS protocol (optional feature requiring additional libraries):

```bash
$ python -m pip install 'requests[socks]'
```

Using a SOCKS proxy:

```python
proxies = {
    'http': 'socks5://user:pass@host:port',
    'https': 'socks5://user:pass@host:port'
}
```

Using `socks5` causes DNS resolution to happen on the **client**. To resolve domains on the **proxy server** instead, use `socks5h` as the scheme.

## HTTPS Proxies and Certificates

When using a proxy for HTTPS connections, your local machine typically needs to trust the proxy's root certificate. By default, the certificate bundle used by Requests can be found with:

```python
from requests.utils import DEFAULT_CA_BUNDLE_PATH
print(DEFAULT_CA_BUNDLE_PATH)
```

Override the default certificate bundle:

```bash
$ export REQUESTS_CA_BUNDLE="/usr/local/myproxy_info/cacert.pem"
$ export https_proxy="http://10.10.1.10:1080"
```
