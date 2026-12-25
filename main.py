import os
import sys

sys.setrecursionlimit(100000)

BIT_IDX = {1 << i: i for i in range(64)}


def solve(U, subs):
    full = (1 << U) - 1

    union = 0
    for s in subs:
        union |= s
    if union != full:
        return -1

    subs = [s for s in set(subs) if s]
    if not subs:
        return 0

    subs.sort(key=int.bit_count, reverse=True)
    kept = []
    for s in subs:
        for k in kept:
            if s & k == s:
                break
        else:
            kept.append(s)
    subs = kept
    M = len(subs)
    if M == 1:
        return 1

    cov_mask = [0] * U
    for i, s in enumerate(subs):
        bit_i = 1 << i
        r = s
        while r:
            lb = r & -r
            e = BIT_IDX[lb]
            cov_mask[e] |= bit_i
            r ^= lb

    # Element dominance: if cov_mask[e1] ⊆ cov_mask[e2], e2 is redundant.
    elem_order = sorted(range(U), key=lambda e: cov_mask[e].bit_count())
    keep_elem = [True] * U
    for idx2 in range(U):
        e2 = elem_order[idx2]
        cm2 = cov_mask[e2]
        for idx1 in range(idx2):
            e1 = elem_order[idx1]
            cm1 = cov_mask[e1]
            if cm1 & cm2 == cm1:
                keep_elem[e2] = False
                break

    new_id = {}
    nU = 0
    for e in range(U):
        if keep_elem[e]:
            new_id[e] = nU
            nU += 1

    if nU == 0:
        return 1
    if nU < U:
        new_subs = []
        for s in subs:
            ns = 0
            r = s
            while r:
                lb = r & -r
                e = BIT_IDX[lb]
                if keep_elem[e]:
                    ns |= 1 << new_id[e]
                r ^= lb
            if ns:
                new_subs.append(ns)
        subs = new_subs
        U = nU
        full = (1 << U) - 1
        subs = [s for s in set(subs) if s]
        subs.sort(key=int.bit_count, reverse=True)
        kept = []
        for s in subs:
            for k in kept:
                if s & k == s:
                    break
            else:
                kept.append(s)
        subs = kept
        M = len(subs)
        if M == 1:
            return 1
        cov_mask = [0] * U
        for i, s in enumerate(subs):
            bit_i = 1 << i
            r = s
            while r:
                lb = r & -r
                e = BIT_IDX[lb]
                cov_mask[e] |= bit_i
                r ^= lb

    # Forced subset extraction.
    avail = (1 << M) - 1
    remaining = full
    forced = 0
    while True:
        found = False
        r = remaining
        while r:
            lb = r & -r
            e = BIT_IDX[lb]
            c = cov_mask[e] & avail
            if c and (c & (c - 1)) == 0:
                i = BIT_IDX[c]
                s = subs[i]
                forced += 1
                remaining &= ~s
                avail &= ~c
                found = True
                break
            r ^= lb
        if not found:
            break

    if remaining == 0:
        return forced

    # Rebuild for remaining problem.
    avail_list = []
    r = avail
    while r:
        lb = r & -r
        avail_list.append(BIT_IDX[lb])
        r ^= lb
    M2 = len(avail_list)
    if M2 == 1:
        return forced + 1

    sub2 = [subs[i] for i in avail_list]
    cov2 = [0] * U
    conf2 = [0] * U
    for i, s in enumerate(sub2):
        bit_i = 1 << i
        r = s & remaining
        while r:
            lb = r & -r
            e = BIT_IDX[lb]
            cov2[e] |= bit_i
            conf2[e] |= s
            r ^= lb

    max_size2 = 0
    for s in sub2:
        c = (s & remaining).bit_count()
        if c > max_size2:
            max_size2 = c

    order = sorted(range(U), key=lambda e: conf2[e].bit_count())

    best = [U + 1]

    def greedy(rem):
        count = 0
        r = rem
        while r:
            best_c = 0
            best_s = 0
            for s in sub2:
                c = (s & r).bit_count()
                if c > best_c:
                    best_c = c
                    best_s = s
            if best_c == 0:
                return U + 1
            count += 1
            r &= ~best_s
        return count

    best[0] = greedy(remaining)

    pack_cache = {}

    def packing(rem):
        cached = pack_cache.get(rem)
        if cached is not None:
            return cached
        cnt = 0
        r = rem
        for e in order:
            if r >> e & 1:
                cnt += 1
                r &= ~conf2[e]
                if not r:
                    break
        pack_cache[rem] = cnt
        return cnt

    sub_local = sub2
    cov_local = cov2
    bit_idx = BIT_IDX
    M_local = M2
    ms = max_size2

    def dfs(rem, av, depth):
        if rem == 0:
            if depth < best[0]:
                best[0] = depth
            return
        pb = packing(rem)
        cb = (rem.bit_count() + ms - 1) // ms
        lb = pb if pb > cb else cb
        if depth + lb >= best[0]:
            return
        r = rem
        best_e = -1
        best_c = M_local + 1
        while r:
            lb_bit = r & -r
            e = bit_idx[lb_bit]
            c = (cov_local[e] & av).bit_count()
            if c < best_c:
                best_c = c
                best_e = e
                if c == 1:
                    break
            r ^= lb_bit
        cands = cov_local[best_e] & av
        while cands:
            lb_bit = cands & -cands
            i = bit_idx[lb_bit]
            s = sub_local[i]
            dfs(rem & ~s, av ^ lb_bit, depth + 1)
            cands ^= lb_bit

    dfs(remaining, (1 << M2) - 1, 0)
    return forced + best[0]


def main():
    inp_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')

    fn = None
    for f in os.listdir(inp_dir):
        if f.endswith('.in'):
            fn = f
            break
    if fn is None:
        return

    with open(os.path.join(inp_dir, fn), 'rb') as f:
        data = list(map(int, f.read().split()))

    out = []
    idx = 0
    T = data[idx]
    idx += 1
    for _ in range(T):
        U = data[idx]
        M = data[idx + 1]
        idx += 2
        subs = []
        for _ in range(M):
            k = data[idx]
            idx += 1
            mask = 0
            for _ in range(k):
                mask |= 1 << data[idx]
                idx += 1
            subs.append(mask)
        out.append(str(solve(U, subs)))

    out_fn = fn[:-3] + '.out'
    with open(os.path.join(out_dir, out_fn), 'w') as f:
        f.write('\n'.join(out) + '\n')


main()
