import os
from math import gcd, isqrt


def sieve_primes(limit):
    # Bytearray sieve: slice assignment does the marking in C.
    flags = bytearray(b"\x01") * (limit + 1)
    flags[0] = 0
    flags[1] = 0
    for i in range(2, isqrt(limit) + 1):
        if flags[i]:
            start = i * i
            flags[start::i] = b"\x00" * ((limit - start) // i + 1)
    return [i for i in range(2, limit + 1) if flags[i]]


# Trial division works in three prime ranges. One gcd against a range's
# primorial tells whether any prime of that range divides the number, so
# ranges with no factor cost a single C-level gcd instead of many mods.
def prime_chunks(primes, cuts):
    chunks = []
    lo = 0
    for hi in cuts:
        part = primes[lo:hi]
        product = 1
        for p in part:
            product *= p
        chunks.append((part, product))
        lo = hi
    return chunks


PRIMES = sieve_primes(997)
CHUNKS = prime_chunks(PRIMES, (15, 53, len(PRIMES)))

# Deterministic Miller-Rabin bases: (2, 7, 61) decides below 2^32 and
# the seven-base set decides below 2^64, covering every input here.
BASES_32 = (2, 7, 61)
BASES_64 = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    # Callers only pass numbers with no prime factor below 1000, so
    # anything under 1009^2 that reaches here is already prime.
    if n < 1018081:
        return True
    n1 = n - 1
    d = n1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in BASES_32 if n < 4294967296 else BASES_64:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n1:
                break
        else:
            return False
    return True


def pollard_brent(n):
    # Brent cycle search; the batch product q is reduced modulo n only
    # every fourth step, which keeps the inner loop in small integers
    # while cutting three of four modular reductions.
    c = 1 + n % 251
    batch = 128 if n > 281474976710656 else 64
    while True:
        y = (n // 2 + c) % n
        span = 1
        q = 1
        g = 1
        x = y
        ys = y
        while g == 1:
            x = y
            for _ in range(span):
                y = (y * y + c) % n
            done = 0
            while done < span and g == 1:
                ys = y
                take = batch if batch < span - done else span - done
                quads, rest = divmod(take, 4)
                for _ in range(quads):
                    y = (y * y + c) % n
                    q *= x - y
                    y = (y * y + c) % n
                    q *= x - y
                    y = (y * y + c) % n
                    q *= x - y
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                for _ in range(rest):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                done += batch
            span <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        c += 1


def factor_into(n, out):
    # Split a leftover with no small factor until every piece is prime.
    # A square shortcut keeps prime squares away from the rho search.
    stack = [n]
    push = stack.append
    pop = stack.pop
    while stack:
        m = pop()
        if m == 1:
            continue
        if is_prime(m):
            out.append(m)
            continue
        root = isqrt(m)
        if root * root == m:
            push(root)
            push(root)
            continue
        d = pollard_brent(m)
        push(d)
        push(m // d)


def factorize(n):
    out = []
    m = n
    for part, product in CHUNKS:
        if m == 1:
            break
        if gcd(m, product) == 1:
            continue
        for p in part:
            if m == 1:
                break
            if p * p > m:
                # No factor at or below p remains, so m itself is prime.
                out.append(m)
                m = 1
                break
            while m % p == 0:
                out.append(p)
                m //= p
    if m > 1:
        factor_into(m, out)
    out.sort()
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = next(e for e in os.listdir(in_dir) if e.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        tokens = fh.read().split()
    count = int(tokens[0])
    cache = {}
    lines = []
    append = lines.append
    for token in tokens[1:1 + count]:
        value = int(token)
        answer = cache.get(value)
        if answer is None:
            answer = " ".join(map(str, factorize(value)))
            cache[value] = answer
        append(answer)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
