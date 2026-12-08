from hashlib import blake2b


def height(key, layers):
    value = int.from_bytes(blake2b(key.encode('utf-8'), digest_size=8, person=b'neighbor-level').digest(), 'little')
    level = 0
    while level + 1 < layers and value & 3 == 0:
        level += 1
        value >>= 2
    return level
