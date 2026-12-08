"""Tiny QR code generator (byte mode, error correction level M, versions 1 to 6).

Standard library only, so the menu board needs nothing extra installed.
Good for short text such as a web address (up to about 100 characters).
"""

# Error correction level M: version -> (ec codewords per block, [(block count, data codewords), ...])
_BLOCKS_M = {
    1: (10, [(1, 16)]),
    2: (16, [(1, 28)]),
    3: (26, [(1, 44)]),
    4: (18, [(2, 32)]),
    5: (24, [(2, 43)]),
    6: (16, [(4, 27)]),
}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
_FORMAT_M = 0  # format bits for level M


def _gf_mul(x, y):
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z & 0xFF


def _rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 0x02)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for b in data:
        factor = b ^ result.pop(0)
        result.append(0)
        for i, coef in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


def _encode_codewords(payload):
    for version in range(1, 7):
        ec_len, groups = _BLOCKS_M[version]
        capacity = sum(n * d for n, d in groups)
        if 4 + 8 + 8 * len(payload) <= capacity * 8:
            break
    else:
        raise ValueError("Text is too long for this QR generator")

    bits = []
    def put(value, length):
        for i in reversed(range(length)):
            bits.append((value >> i) & 1)
    put(0b0100, 4)
    put(len(payload), 8)
    for b in payload:
        put(b, 8)
    put(0, min(4, capacity * 8 - len(bits)))
    put(0, (-len(bits)) % 8)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(data) < capacity:
        data.append(pad)
        pad ^= 0xEC ^ 0x11

    blocks, k = [], 0
    for count, dlen in groups:
        for _ in range(count):
            blocks.append(data[k:k + dlen])
            k += dlen
    divisor = _rs_divisor(ec_len)
    ecs = [_rs_remainder(b, divisor) for b in blocks]
    out = []
    for i in range(max(len(b) for b in blocks)):
        for b in blocks:
            if i < len(b):
                out.append(b[i])
    for i in range(ec_len):
        for e in ecs:
            out.append(e[i])
    return version, out


def _mask_bit(mask, x, y):
    return [
        (x + y) % 2 == 0,
        y % 2 == 0,
        x % 3 == 0,
        (x + y) % 3 == 0,
        (x // 3 + y // 2) % 2 == 0,
        x * y % 2 + x * y % 3 == 0,
        (x * y % 2 + x * y % 3) % 2 == 0,
        ((x + y) % 2 + x * y % 3) % 2 == 0,
    ][mask]


class _Grid:
    def __init__(self, version):
        self.size = size = version * 4 + 17
        self.m = [[False] * size for _ in range(size)]
        self.fn = [[False] * size for _ in range(size)]
        for i in range(size):
            self.set_fn(6, i, i % 2 == 0)
            self.set_fn(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < size and 0 <= y < size:
                        self.set_fn(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        pos = _ALIGN[version]
        for i, a in enumerate(pos):
            for j, b in enumerate(pos):
                if (i == 0 and j == 0) or (i == 0 and j == len(pos) - 1) or (i == len(pos) - 1 and j == 0):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.set_fn(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)
        self.draw_format(0)

    def set_fn(self, x, y, dark):
        self.m[y][x] = dark
        self.fn[y][x] = True

    def draw_format(self, mask):
        data = _FORMAT_M << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        bit = lambda i: ((bits >> i) & 1) != 0
        size = self.size
        for i in range(6):
            self.set_fn(8, i, bit(i))
        self.set_fn(8, 7, bit(6))
        self.set_fn(8, 8, bit(7))
        self.set_fn(7, 8, bit(8))
        for i in range(9, 15):
            self.set_fn(14 - i, 8, bit(i))
        for i in range(8):
            self.set_fn(size - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.set_fn(8, size - 15 + i, bit(i))
        self.set_fn(8, size - 8, True)

    def place(self, codewords):
        size, i, total = self.size, 0, len(codewords) * 8
        right = size - 1
        while right >= 1:
            if right == 6:
                right = 5
            for vert in range(size):
                for j in range(2):
                    x = right - j
                    upward = ((right + 1) & 2) == 0
                    y = size - 1 - vert if upward else vert
                    if not self.fn[y][x] and i < total:
                        self.m[y][x] = ((codewords[i >> 3] >> (7 - (i & 7))) & 1) != 0
                        i += 1
            right -= 2

    def apply_mask(self, mask):
        for y in range(self.size):
            for x in range(self.size):
                if not self.fn[y][x] and _mask_bit(mask, x, y):
                    self.m[y][x] = not self.m[y][x]


def _penalty(m):
    n, score = len(m), 0
    lines = [row for row in m] + [[m[y][x] for y in range(n)] for x in range(n)]
    for line in lines:
        run = 1
        for i in range(1, n + 1):
            if i < n and line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + run - 5
                run = 1
        s = "".join("1" if v else "0" for v in line)
        score += 40 * (s.count("10111010000") + s.count("00001011101"))
    for y in range(n - 1):
        for x in range(n - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                score += 3
    dark = sum(sum(row) for row in m)
    score += int(abs(dark * 100 / (n * n) - 50) // 5) * 10
    return score


def make(text):
    """Return the QR code for text as a square list of rows (True = dark)."""
    version, codewords = _encode_codewords(text.encode("utf-8"))
    best = None
    for mask in range(8):
        g = _Grid(version)
        g.place(codewords)
        g.apply_mask(mask)
        g.draw_format(mask)
        p = _penalty(g.m)
        if best is None or p < best[0]:
            best = (p, g.m)
    return best[1]


def to_terminal(matrix, border=2):
    """Draw with half-block characters: dark text on a light background."""
    n = len(matrix)
    size = n + border * 2
    get = lambda x, y: 0 <= x - border < n and 0 <= y - border < n and matrix[y - border][x - border]
    lines = []
    for y in range(0, size, 2):
        row = ""
        for x in range(size):
            top, bottom = get(x, y), get(x, y + 1)
            # Light modules are drawn as filled blocks so the code is dark-on-light
            # even in a dark terminal window.
            row += {(False, False): "█", (True, True): " ", (False, True): "▀", (True, False): "▄"}[(top, bottom)]
        lines.append(row)
    return "\n".join(lines)


def to_svg(matrix, scale=8, border=4):
    n = len(matrix)
    size = (n + border * 2) * scale
    rects = "".join(
        '<rect x="%d" y="%d" width="%d" height="%d"/>' % ((x + border) * scale, (y + border) * scale, scale, scale)
        for y in range(n) for x in range(n) if matrix[y][x]
    )
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" shape-rendering="crispEdges">'
            '<rect width="100%%" height="100%%" fill="#fff"/><g fill="#000">%s</g></svg>') % (size, size, size, size, rects)
