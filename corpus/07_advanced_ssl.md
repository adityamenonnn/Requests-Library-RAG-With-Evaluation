# SSL Certificate Verification

Source: https://requests.readthedocs.io/en/latest/user/advanced/

## SSL Cert Verification

Requests verifies SSL certificates for HTTPS requests, just like a web browser. By default, SSL verification is **enabled**. Requests will throw a `SSLError` if it's unable to verify the certificate:

```python
>>> requests.get('https://requestb.in')
requests.exceptions.SSLError: hostname 'requestb.in' doesn't match either of '*.herokuapp.com', 'herokuapp.com'
```

A site with a valid, trusted certificate works fine:

```python
>>> requests.get('https://github.com')
<Response [200]>
```

## The `verify` Parameter

### Disabling SSL Verification

You can disable SSL verification by setting `verify=False`:

```python
>>> requests.get('https://kennethreitz.org', verify=False)
<Response [200]>
```

**Warning:** When `verify=False`, requests will accept **any** TLS certificate presented by the server, including expired certificates and hostname mismatches. This makes your application vulnerable to man-in-the-middle (MitM) attacks. Only use this during local development or testing.

By default, `verify` is set to `True`. The `verify` option only applies to host certificates.

### Custom CA Bundle

You can pass `verify` the path to a CA_BUNDLE file or directory with certificates of trusted CAs:

```python
>>> requests.get('https://github.com', verify='/path/to/certfile')
```

Or set it persistently on a session:

```python
s = requests.Session()
s.verify = '/path/to/certfile'
```

**Note:** If `verify` is set to a path to a directory, the directory must have been processed using the `c_rehash` utility supplied with OpenSSL.

### Environment Variables for CA Bundles

The trusted CA list can also be specified through the `REQUESTS_CA_BUNDLE` environment variable. If `REQUESTS_CA_BUNDLE` is not set, `CURL_CA_BUNDLE` will be used as fallback.

## Client Side Certificates

You can specify a local certificate to use as a client-side certificate, either as a single file (containing the private key and the certificate) or as a tuple of both files' paths:

```python
>>> requests.get('https://kennethreitz.org', cert=('/path/client.cert', '/path/client.key'))
<Response [200]>
```

Or persistent on a session:

```python
s = requests.Session()
s.cert = '/path/client.cert'
```

If you specify a wrong path or invalid cert, you get a `SSLError`:

```python
>>> requests.get('https://kennethreitz.org', cert='/wrong_path/client.pem')
SSLError: [Errno 336265225] _ssl.c:347: error:140B0009:SSL routines:SSL_CTX_use_PrivateKey_file:PEM lib
```

**Warning:** The private key to your local certificate **must** be unencrypted. Requests does not support using encrypted keys.

## CA Certificates

Requests uses certificates from the package `certifi`. This allows users to update their trusted certificates without changing the version of Requests.

Before version 2.16, Requests bundled a set of root CAs from the Mozilla trust store, updated only once per Requests version. Since then, Requests uses `certifi` for up-to-date CA certificates. For security, upgrading `certifi` frequently is recommended.

## SSL in Proxies

When using a proxy for HTTPS connections, your local machine typically needs to trust the proxy's root certificate. The default certificate bundle path can be found with:

```python
from requests.utils import DEFAULT_CA_BUNDLE_PATH
print(DEFAULT_CA_BUNDLE_PATH)
```

You can override this default by setting the `REQUESTS_CA_BUNDLE` (or `CURL_CA_BUNDLE`) environment variable:

```bash
$ export REQUESTS_CA_BUNDLE="/usr/local/myproxy_info/cacert.pem"
```
