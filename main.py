import os

in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
name = next(n for n in os.listdir(in_dir) if n.endswith(".in"))
with open(os.path.join(in_dir, name), "rb") as f:
    data = f.read().rstrip(b"\r\n")
n = len(data)

if n == 0:
    out = b""
else:
    # Byte i of e is 1 exactly when data[i] == data[i + 1] (little-endian
    # big integers act as byte-parallel SIMD registers throughout).
    x = int.from_bytes(data, "little")
    e_bytes = (x ^ (x >> 8)).to_bytes(n, "little").translate(
        b"\x01" + b"\x00" * 255
    )
    e = int.from_bytes(e_bytes, "little")
    if e == 0:
        # Every run has length 1.
        buf = bytearray(2 * n)
        buf[::2] = data
        buf[1::2] = b"1" * n
        out = bytes(buf)
    elif e_bytes == b"\x01" * (n - 1) + b"\x00":
        # One run spanning the whole line.
        out = data[:1] + str(n).encode()
    else:
        ones01 = int.from_bytes(b"\x01" * n, "little")
        # 0xFF in byte i exactly when a run starts at i: byte 0 always
        # starts a run, and byte i > 0 starts one iff e byte i - 1 is 0.
        starts = (1 + ((ones01 ^ e) << 8)) * 255
        # inc byte i counts the equal neighbours following i, capped at
        # 9, so the digit at a run start is '1' + inc: '1'..'9' for run
        # lengths 1..9 and ':' as a marker for lengths of 10 or more.
        inc = e
        c = e
        e_shift = e
        c9 = 0
        for k in range(2, 10):
            e_shift >>= 8
            c &= e_shift
            if not c:
                break
            inc += c
            if k == 9:
                c9 = c
        digits = (
            ((ones01 * 0x31 + inc) & starts)
            .to_bytes(n, "little")
            .translate(None, b"\x00")
        )
        letters = (x & starts).to_bytes(n, "little").translate(None, b"\x00")
        buf = bytearray(2 * len(letters))
        buf[::2] = letters
        buf[1::2] = digits
        out = bytes(buf)
        if b":" in digits:
            # Replace each ':' marker with the true run length. A long
            # run starts where c9 and starts overlap; it ends at the
            # first index from its start whose e byte is 0.
            long_mask = (c9 & starts).to_bytes(n, "little")
            lengths = []
            p = long_mask.find(b"\x01")
            while p != -1:
                lengths.append(str(e_bytes.find(b"\x00", p) - p + 1).encode())
                p = long_mask.find(b"\x01", p + 1)
            pieces = out.split(b":")
            joined = [pieces[0]]
            for length, piece in zip(lengths, pieces[1:]):
                joined.append(length)
                joined.append(piece)
            out = b"".join(joined)

os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
    f.write(out)
    f.write(b"\n")
