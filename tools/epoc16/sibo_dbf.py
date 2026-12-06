"""Record container used by Psion SIBO (Series 3 family) database files."""
import struct

AGENDA_3A = b"AgendaFileType*\0"      # Series 3a, 3c, 3mx, Siena
AGENDA_3 = b"OPLDatabaseFile\0"       # original Series 3 (also used by Data files)
MAX_DATA = 4094


class FormatError(ValueError):
    pass


class Record:
    def __init__(self, offset, rtype, data):
        self.offset, self.type, self.data = offset, rtype, data

    def __repr__(self):
        return f"Record(@{self.offset}, type={self.type}, len={len(self.data)})"


class Dbf:
    """A whole file. `raw` is kept so unchanged bytes are written back unchanged."""

    def __init__(self, raw):
        raw = bytes(raw)
        if len(raw) < 22:
            raise FormatError("file is shorter than the 22-byte header")
        self.signature = raw[:16]
        if self.signature not in (AGENDA_3A, AGENDA_3):
            raise FormatError(f"not a SIBO Agenda or database file: {self.signature!r}")
        self.created_version, self.header_size, self.read_version = struct.unpack_from("<3H", raw, 16)
        if not 22 <= self.header_size <= len(raw):
            raise FormatError(f"bad header size {self.header_size}")
        self.records = []
        self.warnings = []
        o = self.header_size
        while o < len(raw):
            if o + 2 > len(raw):
                self.warnings.append(f"1 trailing byte at offset {o}")
                break
            word = struct.unpack_from("<H", raw, o)[0]
            if word == 0xFFFF:  # unwritten Flash
                self.warnings.append(f"unwritten Flash data from offset {o}")
                break
            length, rtype = word & 0x0FFF, word >> 12
            if o + 2 + length > len(raw):
                self.warnings.append(f"truncated record at offset {o} (type {rtype}, length {length})")
                break
            self.records.append(Record(o, rtype, raw[o + 2:o + 2 + length]))
            o += 2 + length
        self.end = o
        self.raw = bytearray(raw[:o])

    def append(self, rtype, data):
        """Append a record and return its file offset."""
        if not 0 <= rtype <= 15 or len(data) > MAX_DATA:
            raise FormatError(f"record type {rtype} length {len(data)} cannot be stored")
        offset = len(self.raw)
        self.raw += struct.pack("<H", rtype << 12 | len(data)) + data
        self.records.append(Record(offset, rtype, bytes(data)))
        self.end = len(self.raw)
        return offset

    def delete(self, offset):
        """Mark the record at `offset` deleted (type nibble becomes 0)."""
        for r in self.records:
            if r.offset == offset:
                r.type = 0
                self.raw[offset + 1] &= 0x0F
                return
        raise FormatError(f"no record at offset {offset}")

    def to_bytes(self):
        return bytes(self.raw)


def subrecords(data):
    """Split a descriptive record into (type, data) pairs; same framing as records."""
    o = 0
    while o < len(data):
        if o + 2 > len(data):
            raise FormatError("truncated subrecord header")
        word = struct.unpack_from("<H", data, o)[0]
        length, stype = word & 0x0FFF, word >> 12
        if o + 2 + length > len(data):
            raise FormatError("truncated subrecord")
        yield stype, data[o + 2:o + 2 + length]
        o += 2 + length
