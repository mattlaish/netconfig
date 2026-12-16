"""Bounded single-request HTTPS for approved management interfaces.

No redirects, proxies, insecure TLS or automatic reconnection. Pin the leaf
*before* writing the HTTP request (and its credentials). Callers own total
execution deadlines; the collector uses the existing isolated network worker.
"""
import hashlib
import http.client
import json
import re
import ssl


def strict_json(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('Duplicate JSON member')
            result[k] = v
        return result
    def invalid(_):
        raise ValueError('Invalid JSON number')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def post(host, port, path, payload, *, pin, headers=None, cafile=None,
         certfile=None, keyfile=None, limit=65536, timeout=3, custodian_write=False):
    if (not isinstance(pin,str) or not re.fullmatch('[a-f0-9]{64}',pin)
            or type(port) is not int or not 1<=port<=65535
            or not isinstance(host,str) or not host or any(c in host for c in '/\\?#@%\r\n')
            or (path not in {'/ins','/v3/kv/range'} and not (path=='/v3/kv/txn' and custodian_write is True))):
        raise ValueError('Invalid trusted HTTPS endpoint')
    context=ssl.create_default_context(cafile=cafile)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    if certfile is not None:
        context.load_cert_chain(certfile,keyfile)
    conn=http.client.HTTPSConnection(host,port,context=context,timeout=timeout)
    conn.auto_open=False
    try:
        conn.connect()
        if hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()!=pin:
            raise ValueError('Management endpoint certificate mismatch')
        conn.request('POST',path,json.dumps(payload,allow_nan=False).encode('utf-8'),
                     headers={'Content-Type':'application/json','Accept':'application/json','Accept-Encoding':'identity',**(headers or {})})
        with conn.getresponse() as reply:
            if reply.status!=200 or reply.getheader('Content-Encoding','identity').lower()!='identity':
                raise ValueError('Management endpoint request refused')
            declared=reply.length
            if declared is not None and not 0<declared<=limit:
                raise ValueError('Management response exceeds budget')
            raw=reply.read(limit+1)
            if not raw or len(raw)>limit or (declared is not None and len(raw)!=declared):
                raise ValueError('Management response exceeds budget')
        return strict_json(raw),hashlib.sha256(raw).hexdigest()
    finally:
        conn.close()
