import os

in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = os.listdir(in_dir)[0]
with open(in_dir + "/" + name, "rb") as f:
    data = f.read()
if data[-1:] == b"\n":
    data = data[:-1]
if data[-1:] == b"\r":
    data = data[:-1]

n = len(data)

# Estimate the average run length from three windows. The boundary
# count comes from a big-int XOR of the window with itself shifted by
# one byte: a zero byte marks two equal neighbours. Counting zero
# bytes is C-speed, so sampling costs almost nothing.
def equal_neighbours(window):
    x = int.from_bytes(window, "little")
    diff = (x ^ (x >> 8)).to_bytes(len(window), "little")
    return diff[:-1].count(0)


if n >= 50000:
    w = 8192
    mid = n // 2
    windows = (data[:w], data[mid:mid + w], data[-w:])
    equal = sum(equal_neighbours(win) for win in windows)
    # Runs per byte ~ 1 - equal/(3*(w-1)); interleave wins only when
    # runs are very short (average length under about 1.3).
    short_runs = equal * 10 < 3 * (w - 1) * 3
else:
    short_runs = False

if n == 0:
    result = b""
elif short_runs:
    # Start from the all-singles encoding (letter,1,letter,1,...)
    # built with strided slice assignment, then let one regex pass
    # collapse each repeated pair run into letter + true count.
    import re

    out = bytearray(2 * n)
    out[0::2] = data
    out[1::2] = b"1" * n
    result = re.sub(
        rb"([a-z])1(?:\1.)+",
        lambda m: m[1] + str(len(m[0]) // 2).encode(),
        bytes(out),
    )
else:
    # Plain loop with prebuilt letter/count byte strings: appends are
    # table lookups, and join does the concatenation in C.
    letters = [bytes([i]) for i in range(97, 123)]
    counts = [str(i).encode() for i in range(1000)]
    parts = []
    append = parts.append
    prev = data[0]
    count = 1
    for c in data[1:]:
        if c == prev:
            count += 1
        else:
            append(letters[prev - 97])
            append(counts[count] if count < 1000 else str(count).encode())
            prev = c
            count = 1
    append(letters[prev - 97])
    append(counts[count] if count < 1000 else str(count).encode())
    result = b"".join(parts)

with open(out_dir + "/" + name[:-2] + "out", "wb") as f:
    f.write(result)
