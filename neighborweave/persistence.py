from hashlib import sha256
import json
from tempfile import SpooledTemporaryFile

from .exporting import encode_layout
from .importing import decode_layout

# A single accepted segment may sit in memory together with the decoded index.
# Keeping the in-memory spool cap close to one serialized snapshot means the
# takeover node never has to hold the whole export plus an extra full copy.
DEFAULT_SPOOL_LIMIT = 1 << 20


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


class SegmentRestore:
    """Reassemble an export produced by :func:`dump` from arbitrary byte slices.

    Segments may be cut at *any* byte boundary; they are appended verbatim and
    nothing is decoded until the snapshot is complete. Bytes are spooled to a
    temporary file once they exceed ``spool_limit`` so the takeover node keeps
    only one pending segment plus the eventual index in memory instead of the
    whole serialized snapshot on top of it.

    The live index is never touched until :meth:`finish` (or
    :meth:`Index.restore`) verifies the envelope, digest and graph invariants.
    An incomplete stream, a bad checksum or an invalid layout all raise and
    leave the previously published snapshot answering online queries.
    """

    def __init__(self, spool_limit=DEFAULT_SPOOL_LIMIT):
        if type(spool_limit) is not int or spool_limit < 1:
            raise ValueError('spool_limit must be a positive integer')
        self._spool = SpooledTemporaryFile(max_size=spool_limit, mode='wb+')
        self._received = 0
        self._closed = False
        self._snapshot = None

    @property
    def received(self):
        """Number of bytes accepted so far."""
        return self._received

    @property
    def complete(self):
        """Whether a verified snapshot has already been produced."""
        return self._snapshot is not None

    def accept(self, segment):
        """Append one byte slice of the export.

        The slice may start and end at any byte; callers only have to preserve
        the original order. Returns the running byte count.
        """
        if self._closed:
            raise ValueError('restore session is closed')
        if self._snapshot is not None:
            raise ValueError('snapshot is already complete')
        if not isinstance(segment, (bytes, bytearray, memoryview)):
            raise TypeError('segments must be byte-like slices of the export')
        view = memoryview(segment)
        if view:
            self._spool.write(view)
            self._received += len(view)
        return self._received

    def _materialize(self):
        if self._snapshot is not None:
            return self._snapshot
        if self._closed:
            raise ValueError('restore session is closed')
        spool = self._spool
        spool.flush()
        spool.seek(0)
        try:
            envelope = json.load(spool)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError('incomplete or malformed snapshot export') from exc
        if not isinstance(envelope, dict) or type(envelope.get('format')) is not int or envelope['format'] != 1:
            raise ValueError('unknown layout format')
        data = envelope['contents']
        if envelope.get('digest') != sha256(canonical(data)).hexdigest():
            raise ValueError('layout digest does not match')
        # decode_layout runs the full graph invariant check before returning.
        self._snapshot = decode_layout(data)
        return self._snapshot

    def finish(self):
        """Validate the reassembled export and return the decoded snapshot.

        Raises ``ValueError`` while segments are missing, the digest fails or
        the graph is invalid; the caller's live index stays untouched.
        """
        return self._materialize()

    def close(self):
        """Release the spool; safe to call more than once."""
        if not self._closed:
            self._spool.close()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
        return False
