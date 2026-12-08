from hashlib import sha256
import json

from .exporting import encode_layout
from .importing import decode_layout


def canonical(data):
    return json.dumps(data, ensure_ascii=True, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()


def dump(snapshot):
    data = encode_layout(snapshot)
    return canonical({'format': 1, 'contents': data, 'digest': sha256(canonical(data)).hexdigest()})


def load(serialized):
    envelope = json.loads(serialized)
    if type(envelope.get('format')) is not int or envelope['format'] != 1:
        raise ValueError('unknown layout format')
    data = envelope['contents']
    if envelope['digest'] != sha256(canonical(data)).hexdigest():
        raise ValueError('layout digest does not match')
    return decode_layout(data)
