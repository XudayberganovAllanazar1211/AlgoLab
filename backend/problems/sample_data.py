"""Original sample problems for AlgoLab (statements in Uzbek).

Every problem has a reference solution written as ``solve(data: str) -> str``.
Hidden test outputs are produced by running the reference solution on
deterministically generated inputs, so samples and hidden tests are always
consistent. The same reference code is used for demo submissions.
"""
import random

# --------------------------------------------------------------------------
# Reference solutions (kept as source text so they can also be submitted)
# --------------------------------------------------------------------------

SOLUTIONS = {
    "AL001": '''
def solve(data):
    a, b = map(int, data.split())
    return f"{a + b}\\n"
''',
    "AL002": '''
def solve(data):
    nums = list(map(int, data.split()))[1:]
    even = sum(1 for x in nums if x % 2 == 0)
    return f"{even} {len(nums) - even}\\n"
''',
    "AL003": '''
def solve(data):
    nums = list(map(int, data.split()))
    n, arr = nums[0], nums[1:]
    return f"{sum(arr) / n:.6f}\\n"
''',
    "AL004": '''
def solve(data):
    s = data.strip()
    return "HA\\n" if s == s[::-1] else "YO'Q\\n"
''',
    "AL005": '''
def solve(data):
    s = data.strip()
    return f"{sum(int(c) for c in s)}\\n"
''',
    "AL006": '''
def solve(data):
    it = iter(data.split())
    n, q = int(next(it)), int(next(it))
    pref = [0] * (n + 1)
    for i in range(n):
        pref[i + 1] = pref[i] + int(next(it))
    out = []
    for _ in range(q):
        l, r = int(next(it)), int(next(it))
        out.append(pref[r] - pref[l - 1])
    return "\\n".join(map(str, out)) + "\\n"
''',
    "AL007": '''
def solve(data):
    n = int(data.split()[0])
    if n < 2:
        return "0\\n"
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    i = 2
    while i * i <= n:
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(range(i * i, n + 1, i)))
        i += 1
    return f"{sum(sieve)}\\n"
''',
    "AL008": '''
def solve(data):
    s = data.strip()
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif not stack or stack.pop() != pairs[ch]:
            return "YO'Q\\n"
    return "HA\\n" if not stack else "YO'Q\\n"
''',
    "AL009": '''
from bisect import bisect_right

def solve(data):
    it = iter(data.split())
    n = int(next(it))
    arr = sorted(int(next(it)) for _ in range(n))
    q = int(next(it))
    return "\\n".join(str(bisect_right(arr, int(next(it)))) for _ in range(q)) + "\\n"
''',
    "AL010": '''
def solve(data):
    n = int(data.split()[0])
    mod = 10 ** 9 + 7
    ways = [1, 1, 2]
    for i in range(3, n + 1):
        ways.append((ways[-1] + ways[-2] + ways[-3]) % mod)
    return f"{ways[n]}\\n"
''',
    "AL011": '''
from bisect import bisect_left

def solve(data):
    nums = list(map(int, data.split()))[1:]
    tails = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return f"{len(tails)}\\n"
''',
    "AL012": '''
from collections import deque

def solve(data):
    lines = data.split()
    n, m = int(lines[0]), int(lines[1])
    grid = lines[2:2 + n]
    for r in range(n):
        for c in range(m):
            if grid[r][c] == "S":
                start = (r, c)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if grid[r][c] == "E":
            return f"{dist[(r, c)]}\\n"
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < m and grid[nr][nc] != "#" and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                queue.append((nr, nc))
    return "-1\\n"
''',
    "AL013": '''
def solve(data):
    it = iter(data.split())
    n, m = int(next(it)), int(next(it))
    parent = list(range(n + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    components = n
    for _ in range(m):
        a, b = find(int(next(it))), find(int(next(it)))
        if a != b:
            parent[a] = b
            components -= 1
    return f"{components}\\n"
''',
    "AL014": '''
def solve(data):
    it = iter(data.split())
    n, w = int(next(it)), int(next(it))
    best = [0] * (w + 1)
    for _ in range(n):
        weight, value = int(next(it)), int(next(it))
        for cap in range(w, weight - 1, -1):
            cand = best[cap - weight] + value
            if cand > best[cap]:
                best[cap] = cand
    return f"{best[w]}\\n"
''',
    "AL015": '''
import heapq

def solve(data):
    it = iter(data.split())
    n, m = int(next(it)), int(next(it))
    graph = [[] for _ in range(n + 1)]
    for _ in range(m):
        a, b, c = int(next(it)), int(next(it)), int(next(it))
        graph[a].append((b, c))
        graph[b].append((a, c))
    dist = [None] * (n + 1)
    dist[1] = 0
    heap = [(0, 1)]
    while heap:
        d, v = heapq.heappop(heap)
        if d != dist[v]:
            continue
        for to, cost in graph[v]:
            nd = d + cost
            if dist[to] is None or nd < dist[to]:
                dist[to] = nd
                heapq.heappush(heap, (nd, to))
    return f"{dist[n] if dist[n] is not None else -1}\\n"
''',
    "AL016": '''
from math import isqrt

def solve(data):
    return f"{isqrt(int(data.split()[0]))}\\n"
''',
    "AL017": '''
def solve(data):
    nums = list(map(int, data.split()))[1:]
    best = cur = nums[0]
    for x in nums[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return f"{best}\\n"
''',
    "AL018": '''
from collections import deque

def solve(data):
    it = iter(data.split())
    n = int(next(it))
    graph = [[] for _ in range(n + 1)]
    for _ in range(n - 1):
        a, b = int(next(it)), int(next(it))
        graph[a].append(b)
        graph[b].append(a)

    def farthest(src):
        dist = [-1] * (n + 1)
        dist[src] = 0
        queue = deque([src])
        last = src
        while queue:
            v = queue.popleft()
            last = v
            for to in graph[v]:
                if dist[to] < 0:
                    dist[to] = dist[v] + 1
                    queue.append(to)
        return last, dist[last]

    end, _ = farthest(1)
    return f"{farthest(end)[1]}\\n"
''',
}

CPP_SOLUTIONS = {
    "AL001": """#include <iostream>
using namespace std;
int main() {
    long long a, b;
    cin >> a >> b;
    cout << a + b << "\\n";
    return 0;
}
""",
    "AL002": """#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; cin >> n;
    int even = 0;
    for (int i = 0; i < n; i++) { long long x; cin >> x; if (x % 2 == 0) even++; }
    cout << even << " " << n - even << "\\n";
}
""",
    "AL010": """#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; cin >> n;
    const long long MOD = 1000000007;
    vector<long long> w(max(n + 1, 3));
    w[0] = 1; w[1] = 1; w[2] = 2;
    for (int i = 3; i <= n; i++) w[i] = (w[i-1] + w[i-2] + w[i-3]) % MOD;
    cout << w[n] << "\\n";
}
""",
}


def as_submission(code):
    """Turn a reference ``solve`` function into a complete stdin/stdout program."""
    return SOLUTIONS[code].strip() + "\n\n\nimport sys\nsys.stdout.write(solve(sys.stdin.read()))\n"


def reference(code):
    namespace = {}
    exec(SOLUTIONS[code], namespace)  # noqa: S102 - trusted, bundled reference code
    return namespace["solve"]


# --------------------------------------------------------------------------
# Test generators: return a list of hidden test inputs
# --------------------------------------------------------------------------

def _arr(rng, n, lo, hi):
    return " ".join(str(rng.randint(lo, hi)) for _ in range(n))


def gen_al001(rng):
    tests = ["0 0\n", "-1000000000000000000 1000000000000000000\n", "999999999999999999 1\n"]
    tests += [f"{rng.randint(-10**18, 10**18)} {rng.randint(-10**18, 10**18)}\n" for _ in range(5)]
    return tests


def gen_al002(rng):
    tests = ["1\n7\n", "1\n0\n"]
    for n in (10, 1000, 100000):
        tests.append(f"{n}\n{_arr(rng, n, -10**9, 10**9)}\n")
    return tests


def gen_al003(rng):
    tests = ["1\n-50\n", "3\n1 1 2\n"]
    for n in (10, 5000, 100000):
        tests.append(f"{n}\n{_arr(rng, n, -100, 100)}\n")
    return tests


def gen_al004(rng):
    tests = ["a\n", "ab\n", "abba\n", "abcba\n"]
    half = "".join(rng.choice("ab") for _ in range(50000))
    tests += [half + half[::-1] + "\n", half + "c" + half[::-1] + "\n", half + "ab" + half[::-1] + "\n"]
    return tests


def gen_al005(rng):
    tests = ["0\n", "9\n", "1000000\n"]
    tests += ["".join([str(rng.randint(1, 9))] + [str(rng.randint(0, 9)) for _ in range(n - 1)]) + "\n" for n in (50, 100000)]
    return tests


def gen_al006(rng):
    tests = ["1 1\n5\n1 1\n"]
    for n, q in ((10, 10), (1000, 1000), (100000, 100000)):
        queries = []
        for _ in range(q):
            l = rng.randint(1, n)
            queries.append(f"{l} {rng.randint(l, n)}")
        tests.append(f"{n} {q}\n{_arr(rng, n, -10**9, 10**9)}\n" + "\n".join(queries) + "\n")
    return tests


def gen_al007(rng):
    return [f"{n}\n" for n in (1, 2, 3, 100, 7919, 65536, 999983, 1000000)]


def gen_al008(rng):
    def balanced(n):
        if n == 0:
            return ""
        k = rng.randrange(0, n)
        o, c = rng.choice(["()", "[]", "{}"])
        return o + balanced(k) + c + balanced(n - 1 - k)

    tests = ["()\n", ")(\n", "([)]\n", "{[()()]}\n", "(((\n"]
    import sys

    old = sys.getrecursionlimit()
    sys.setrecursionlimit(10000)
    try:
        big = "".join(balanced(200) for _ in range(200))
    finally:
        sys.setrecursionlimit(old)
    tests += [big + "\n", big + "]\n", "(" * 50000 + ")" * 50000 + "\n"]
    return tests


def gen_al009(rng):
    tests = ["1\n5\n3\n4 5 6\n"]
    for n, q in ((10, 10), (100000, 100000)):
        tests.append(f"{n}\n{_arr(rng, n, -10**9, 10**9)}\n{q}\n{_arr(rng, q, -10**9, 10**9)}\n")
    return tests


def gen_al010(rng):
    return [f"{n}\n" for n in (1, 2, 3, 4, 10, 50, 1000, 100000)]


def gen_al011(rng):
    tests = ["1\n5\n", "5\n5 4 3 2 1\n", "5\n1 2 3 4 5\n", "6\n2 2 2 2 2 2\n"]
    for n in (100, 200000):
        tests.append(f"{n}\n{_arr(rng, n, 1, 10**9)}\n")
    return tests


def gen_al012(rng):
    def maze(n, m, wall_p):
        grid = [["#" if rng.random() < wall_p else "." for _ in range(m)] for _ in range(n)]
        cells = rng.sample([(r, c) for r in range(n) for c in range(m)], 2)
        grid[cells[0][0]][cells[0][1]] = "S"
        grid[cells[1][0]][cells[1][1]] = "E"
        return f"{n} {m}\n" + "\n".join("".join(row) for row in grid) + "\n"

    tests = ["1 2\nSE\n", "1 3\nS#E\n", "3 3\nS.#\n.#.\n..E\n"]
    tests += [maze(10, 10, 0.2), maze(50, 80, 0.3), maze(300, 300, 0.25), maze(500, 500, 0.1)]
    return tests


def gen_al013(rng):
    tests = ["1 0\n", "5 0\n", "3 3\n1 2\n2 3\n3 1\n"]
    for n, m in ((100, 50), (200000, 150000), (200000, 200000)):
        edges = "\n".join(f"{rng.randint(1, n)} {rng.randint(1, n)}" for _ in range(m))
        tests.append(f"{n} {m}\n{edges}\n")
    return tests


def gen_al014(rng):
    tests = ["1 5\n6 100\n", "1 5\n5 100\n"]
    for n, w in ((10, 50), (100, 10000), (100, 10000)):
        items = "\n".join(f"{rng.randint(1, w // 3 + 1)} {rng.randint(1, 10**6)}" for _ in range(n))
        tests.append(f"{n} {w}\n{items}\n")
    return tests


def gen_al015(rng):
    tests = ["1 0\n", "2 0\n", "3 3\n1 2 5\n2 3 5\n1 3 20\n"]
    for n, m in ((50, 100), (100000, 100000), (100000, 200000)):
        edges = "\n".join(f"{rng.randint(1, n)} {rng.randint(1, n)} {rng.randint(1, 10**6)}" for _ in range(m))
        tests.append(f"{n} {m}\n{edges}\n")
    return tests


def gen_al016(rng):
    return [f"{n}\n" for n in (1, 2, 3, 4, 99, 100, 10**12, 10**18, rng.randint(1, 10**18))]


def gen_al017(rng):
    tests = ["1\n-5\n", "3\n-1 -2 -3\n", "4\n1 2 3 4\n"]
    for n in (100, 200000):
        tests.append(f"{n}\n{_arr(rng, n, -10**9, 10**9)}\n")
    return tests


def gen_al018(rng):
    def tree(n, chain=False):
        edges = [f"{i} {i - 1 if chain else rng.randint(1, i - 1)}" for i in range(2, n + 1)]
        return f"{n}\n" + "\n".join(edges) + ("\n" if edges else "")

    return ["1\n", "2\n1 2\n", tree(10), tree(1000), tree(200000), tree(200000, chain=True)]


# --------------------------------------------------------------------------
# Statements
# --------------------------------------------------------------------------

PROBLEMS = [
    {
        "code": "AL001", "title": "Ikki son yig'indisi", "difficulty": 800, "tags": ["Matematika", "Amalga oshirish"],
        "statement": "Sizga ikkita butun son $a$ va $b$ berilgan. Ularning yig'indisini toping.\n\nBu masala platforma bilan tanishish uchun mo'ljallangan: kirish ma'lumotlarini o'qish va natijani chiqarishni mashq qiling.",
        "input_spec": "Yagona qatorda ikkita butun son $a$ va $b$ bo'sh joy bilan ajratilgan holda beriladi.",
        "output_spec": "$a + b$ qiymatini chiqaring.",
        "constraints": "- $-10^{18} \\le a, b \\le 10^{18}$",
        "notes": "Birinchi namunada $2 + 3 = 5$. C++ tilida 64 bitli `long long` turidan foydalaning.",
        "samples": ["2 3\n", "-7 10\n"], "time": 1000, "memory": 256, "gen": gen_al001,
    },
    {
        "code": "AL002", "title": "Juft va toq", "difficulty": 800, "tags": ["Amalga oshirish"],
        "statement": "Ma'ruf o'qituvchi $n$ ta butun son yozib qo'ydi. Ulardan nechtasi juft, nechtasi toq ekanini aniqlang.\n\nEslatma: $0$ juft son hisoblanadi, manfiy sonlar ham juft yoki toq bo'lishi mumkin.",
        "input_spec": "Birinchi qatorda $n$ soni. Ikkinchi qatorda $n$ ta butun son $a_1, a_2, \\ldots, a_n$.",
        "output_spec": "Ikkita son chiqaring: juft sonlar soni va toq sonlar soni.",
        "constraints": "- $1 \\le n \\le 10^5$\n- $-10^9 \\le a_i \\le 10^9$",
        "notes": "Namunada juft sonlar: $2, 4, -6$; toq sonlar: $1, 7$.",
        "samples": ["5\n1 2 4 7 -6\n"], "time": 1000, "memory": 256, "gen": gen_al002,
    },
    {
        "code": "AL003", "title": "O'rtacha harorat", "difficulty": 900, "tags": ["Matematika", "Amalga oshirish"],
        "statement": "Ob-havo stansiyasi $n$ kun davomida har kuni bir marta havo haroratini o'lchadi. Ushbu kunlardagi o'rtacha haroratni hisoblang.",
        "input_spec": "Birinchi qatorda $n$. Ikkinchi qatorda $n$ ta butun son $t_1, \\ldots, t_n$ — haroratlar.",
        "output_spec": "O'rtacha haroratni chiqaring. Javobingiz to'g'ri javobdan absolyut yoki nisbiy xatoligi $10^{-6}$ dan oshmasa, qabul qilinadi.",
        "constraints": "- $1 \\le n \\le 10^5$\n- $-100 \\le t_i \\le 100$",
        "notes": "$(1 + 2 + 4) / 3 = 2.333333...$",
        "samples": ["3\n1 2 4\n"], "time": 1000, "memory": 256, "gen": gen_al003, "checker": "float",
    },
    {
        "code": "AL004", "title": "Palindrom so'z", "difficulty": 900, "tags": ["Satrlar"],
        "statement": "Agar so'z chapdan o'ngga va o'ngdan chapga bir xil o'qilsa, u palindrom deyiladi. Masalan, \"kiyik\" palindrom, \"olma\" esa palindrom emas.\n\nBerilgan so'z palindrom ekanini aniqlang.",
        "input_spec": "Yagona qatorda kichik lotin harflaridan iborat $s$ so'zi beriladi.",
        "output_spec": "Agar $s$ palindrom bo'lsa `HA`, aks holda `YO'Q` deb chiqaring.",
        "constraints": "- $1 \\le |s| \\le 2 \\cdot 10^5$",
        "notes": "\"kiyik\" so'zi teskari tartibda ham \"kiyik\" bo'ladi.",
        "samples": ["kiyik\n", "olma\n"], "time": 1000, "memory": 256, "gen": gen_al004,
    },
    {
        "code": "AL005", "title": "Raqamlar yig'indisi", "difficulty": 1000, "tags": ["Satrlar", "Matematika"],
        "statement": "Juda katta natural son $N$ berilgan. Uning barcha raqamlari yig'indisini toping.\n\nSon shunchalik kattaki, uni oddiy butun son turida saqlab bo'lmaydi.",
        "input_spec": "Yagona qatorda $N$ soni beriladi (boshida ortiqcha nollar yo'q).",
        "output_spec": "$N$ raqamlari yig'indisini chiqaring.",
        "constraints": "- $N$ ning uzunligi $1$ dan $10^5$ gacha.",
        "notes": "$1 + 2 + 3 + 4 + 5 = 15$.",
        "samples": ["12345\n"], "time": 1000, "memory": 256, "gen": gen_al005,
    },
    {
        "code": "AL006", "title": "Bekatlar orasidagi masofa", "difficulty": 1100, "tags": ["Prefiks yig'indilar", "Massivlar"],
        "statement": "To'g'ri chiziq bo'ylab $n$ ta bekat joylashgan. $i$-bekatdan keyingi yo'l bo'lagining narxi $a_i$ ga teng (narx manfiy ham bo'lishi mumkin — bu bonus).\n\nSizga $q$ ta so'rov beriladi: har bir so'rovda $l$ va $r$ uchun $a_l + a_{l+1} + \\ldots + a_r$ yig'indisini toping.",
        "input_spec": "Birinchi qatorda $n$ va $q$. Ikkinchi qatorda $a_1, \\ldots, a_n$. Keyingi $q$ ta qatorning har birida $l$ va $r$.",
        "output_spec": "Har bir so'rov uchun javobni alohida qatorda chiqaring.",
        "constraints": "- $1 \\le n, q \\le 10^5$\n- $-10^9 \\le a_i \\le 10^9$\n- $1 \\le l \\le r \\le n$",
        "notes": "Har bir so'rovni $O(1)$ da javoblash uchun prefiks yig'indilardan foydalaning.",
        "samples": ["5 3\n1 2 3 4 5\n1 5\n2 3\n4 4\n"], "time": 2000, "memory": 256, "gen": gen_al006,
    },
    {
        "code": "AL007", "title": "Tub sonlar soni", "difficulty": 1200, "tags": ["Sonlar nazariyasi", "Matematika"],
        "statement": "Natural son tub deyiladi, agar u $1$ dan katta bo'lsa va faqat $1$ ga hamda o'ziga bo'linsa.\n\n$n$ dan oshmaydigan tub sonlar nechta?",
        "input_spec": "Yagona qatorda $n$.",
        "output_spec": "$[1, n]$ oraliqdagi tub sonlar sonini chiqaring.",
        "constraints": "- $1 \\le n \\le 10^6$",
        "notes": "$10$ gacha tub sonlar: $2, 3, 5, 7$.",
        "samples": ["10\n", "1\n"], "time": 2000, "memory": 256, "gen": gen_al007,
    },
    {
        "code": "AL008", "title": "Qavslar muvozanati", "difficulty": 1200, "tags": ["Stek", "Satrlar"],
        "statement": "Faqat `(`, `)`, `[`, `]`, `{`, `}` belgilaridan iborat satr berilgan. Satr to'g'ri qavslar ketma-ketligi ekanini aniqlang: har bir ochiluvchi qavs mos turdagi yopiluvchi qavs bilan to'g'ri tartibda yopilishi kerak.",
        "input_spec": "Yagona qatorda $s$ satri.",
        "output_spec": "To'g'ri bo'lsa `HA`, aks holda `YO'Q`.",
        "constraints": "- $1 \\le |s| \\le 10^5$",
        "notes": "`([)]` satrida qavslar soni teng, lekin tartib noto'g'ri.",
        "samples": ["{[()]}\n", "([)]\n"], "time": 1000, "memory": 256, "gen": gen_al008,
    },
    {
        "code": "AL009", "title": "Kitob javoni", "difficulty": 1300, "tags": ["Ikkilik qidiruv", "Saralash"],
        "statement": "Kutubxonada $n$ ta kitob bor, $i$-kitobning qalinligi $a_i$. Kutubxonachi $q$ ta savol beradi: qalinligi $x$ dan oshmaydigan kitoblar nechta?",
        "input_spec": "Birinchi qatorda $n$, ikkinchi qatorda $a_1, \\ldots, a_n$. Uchinchi qatorda $q$, to'rtinchi qatorda $q$ ta son $x_1, \\ldots, x_q$.",
        "output_spec": "Har bir savolga javobni alohida qatorda chiqaring.",
        "constraints": "- $1 \\le n, q \\le 10^5$\n- $-10^9 \\le a_i, x_j \\le 10^9$",
        "notes": "Massivni saralab, har bir savolga ikkilik qidiruv bilan javob bering.",
        "samples": ["5\n3 1 4 1 5\n3\n0 1 4\n"], "time": 2000, "memory": 256, "gen": gen_al009,
    },
    {
        "code": "AL010", "title": "Zinapoya", "difficulty": 1300, "tags": ["Dinamik dasturlash"],
        "statement": "Jasur $n$ pog'onali zinapoyaning tepasiga chiqmoqchi. U bir qadamda $1$, $2$ yoki $3$ pog'ona ko'tarila oladi. Tepaga chiqishning nechta turli usuli bor?\n\nJavob katta bo'lishi mumkin, shuning uchun uni $10^9 + 7$ ga bo'lgandagi qoldiqni chiqaring.",
        "input_spec": "Yagona qatorda $n$.",
        "output_spec": "Usullar sonini $10^9 + 7$ modul bo'yicha chiqaring.",
        "constraints": "- $1 \\le n \\le 10^5$",
        "notes": "$n = 3$ uchun usullar: $1+1+1$, $1+2$, $2+1$, $3$.",
        "samples": ["3\n", "4\n"], "time": 1000, "memory": 256, "gen": gen_al010,
    },
    {
        "code": "AL011", "title": "O'suvchi ketma-ketlik", "difficulty": 1700, "tags": ["Dinamik dasturlash", "Ikkilik qidiruv"],
        "statement": "$n$ ta sondan iborat massiv berilgan. Undan bir nechta elementni o'chirib (tartibni o'zgartirmasdan) qat'iy o'suvchi ketma-ketlik hosil qilish mumkin. Bunday ketma-ketlikning eng katta uzunligini toping.",
        "input_spec": "Birinchi qatorda $n$, ikkinchi qatorda $a_1, \\ldots, a_n$.",
        "output_spec": "Eng uzun qat'iy o'suvchi qism ketma-ketlik uzunligi.",
        "constraints": "- $1 \\le n \\le 2 \\cdot 10^5$\n- $1 \\le a_i \\le 10^9$",
        "notes": "Namunada eng uzun ketma-ketliklardan biri: $2, 5, 7, 101$. $O(n \\log n)$ yechim talab qilinadi.",
        "samples": ["8\n10 9 2 5 3 7 101 18\n"], "time": 2000, "memory": 256, "gen": gen_al011,
    },
    {
        "code": "AL012", "title": "Labirint", "difficulty": 1500, "tags": ["Graflar", "Kenglik bo'yicha qidiruv"],
        "statement": "$n \\times m$ o'lchamli labirint berilgan. `.` — bo'sh katak, `#` — devor, `S` — boshlang'ich katak, `E` — chiqish. Har bir qadamda qo'shni (yuqori, past, chap, o'ng) bo'sh katakka o'tish mumkin.\n\n`S` dan `E` gacha eng kam qadamlar sonini toping.",
        "input_spec": "Birinchi qatorda $n$ va $m$. Keyingi $n$ ta qatorda $m$ tadan belgi.",
        "output_spec": "Eng kam qadamlar soni yoki, agar chiqishga yetib bo'lmasa, $-1$.",
        "constraints": "- $1 \\le n, m \\le 500$\n- `S` va `E` aynan bittadan.",
        "notes": "Birinchi namunada eng qisqa yo'l 4 qadamdan iborat.",
        "samples": ["3 3\nS..\n.#.\n..E\n", "2 2\nS#\n#E\n"], "time": 2000, "memory": 256, "gen": gen_al012,
    },
    {
        "code": "AL013", "title": "Bog'langan shaharlar", "difficulty": 1600, "tags": ["Graflar", "DSU"],
        "statement": "Mamlakatda $n$ ta shahar va $m$ ta ikki tomonlama yo'l bor. Ikkita shahar bitta guruhga tegishli, agar ulardan biridan ikkinchisiga yo'llar orqali borish mumkin bo'lsa.\n\nShaharlar nechta guruhga bo'linadi?",
        "input_spec": "Birinchi qatorda $n$ va $m$. Keyingi $m$ ta qatorda yo'l bilan bog'langan $u$ va $v$ shaharlar.",
        "output_spec": "Guruhlar (bog'lanish komponentalari) soni.",
        "constraints": "- $1 \\le n \\le 2 \\cdot 10^5$\n- $0 \\le m \\le 2 \\cdot 10^5$\n- $1 \\le u, v \\le n$ (o'z-o'ziga yo'l va takroriy yo'llar bo'lishi mumkin)",
        "notes": "Namunada guruhlar: $\\{1, 2, 3\\}$ va $\\{4, 5\\}$.",
        "samples": ["5 3\n1 2\n2 3\n4 5\n"], "time": 2000, "memory": 256, "gen": gen_al013,
    },
    {
        "code": "AL014", "title": "Sayohat ryukzagi", "difficulty": 1800, "tags": ["Dinamik dasturlash"],
        "statement": "Dilnoza tog'ga sayohatga otlanmoqda. Uning ryukzagi ko'pi bilan $W$ kilogramm yuk ko'tara oladi. $n$ ta buyum bor: $i$-buyumning og'irligi $w_i$, foydaliligi $v_i$. Har bir buyumni ko'pi bilan bir marta olish mumkin.\n\nOlingan buyumlarning umumiy foydaliligi eng katta qiymatini toping.",
        "input_spec": "Birinchi qatorda $n$ va $W$. Keyingi $n$ ta qatorda $w_i$ va $v_i$.",
        "output_spec": "Eng katta umumiy foydalilik.",
        "constraints": "- $1 \\le n \\le 100$\n- $1 \\le W \\le 10^4$\n- $1 \\le w_i \\le 10^4$, $1 \\le v_i \\le 10^6$",
        "notes": "Namunada 1- va 3-buyumlarni olish optimal: og'irlik $3 + 4 = 7$, foydalilik $40 + 50 = 90$.",
        "samples": ["3 7\n3 40\n5 60\n4 50\n"], "time": 3000, "memory": 256, "gen": gen_al014,
    },
    {
        "code": "AL015", "title": "Eng arzon yo'nalish", "difficulty": 1900, "tags": ["Graflar", "Eng qisqa yo'l"],
        "statement": "$n$ ta shahar va $m$ ta ikki tomonlama aviareys mavjud. Har bir reysning narxi ma'lum. $1$-shahardan $n$-shaharga eng arzon yo'l narxini toping.",
        "input_spec": "Birinchi qatorda $n$ va $m$. Keyingi $m$ ta qatorda $a$, $b$, $c$ — $a$ va $b$ shaharlar orasidagi reys narxi $c$.",
        "output_spec": "Eng kam narx yoki, agar yo'l bo'lmasa, $-1$.",
        "constraints": "- $1 \\le n \\le 10^5$\n- $0 \\le m \\le 2 \\cdot 10^5$\n- $1 \\le c \\le 10^6$",
        "notes": "Namunada $1 \\to 2 \\to 4$ yo'li $2 + 3 = 5$ turadi va bu eng arzoni.",
        "samples": ["4 4\n1 2 2\n2 4 3\n1 3 1\n3 4 10\n"], "time": 3000, "memory": 256, "gen": gen_al015,
    },
    {
        "code": "AL016", "title": "Chiroqlar", "difficulty": 1400, "tags": ["Matematika", "Sonlar nazariyasi"],
        "statement": "Uzun yo'lakda $n$ ta chiroq bor, dastlab barchasi o'chiq. $n$ ta o'quvchi navbat bilan o'tadi: $k$-o'quvchi raqami $k$ ga karrali bo'lgan barcha chiroqlarning holatini o'zgartiradi (yoqilgan bo'lsa o'chiradi va aksincha).\n\nBarcha o'quvchilar o'tgandan keyin nechta chiroq yoniq qoladi?",
        "input_spec": "Yagona qatorda $n$.",
        "output_spec": "Yoniq chiroqlar soni.",
        "constraints": "- $1 \\le n \\le 10^{18}$",
        "notes": "$n = 10$ da $1$, $4$, $9$-chiroqlar yoniq qoladi.",
        "samples": ["10\n"], "time": 1000, "memory": 256, "gen": gen_al016, "public": False,
    },
    {
        "code": "AL017", "title": "Eng foydali davr", "difficulty": 1400, "tags": ["Dinamik dasturlash", "Massivlar"],
        "statement": "Do'kon $n$ kun ishladi, $i$-kundagi foyda $a_i$ (zarar bo'lsa manfiy). Ketma-ket kelgan kunlardan iborat bo'sh bo'lmagan davr tanlang, shunda davrdagi umumiy foyda eng katta bo'lsin.",
        "input_spec": "Birinchi qatorda $n$, ikkinchi qatorda $a_1, \\ldots, a_n$.",
        "output_spec": "Eng katta umumiy foyda.",
        "constraints": "- $1 \\le n \\le 2 \\cdot 10^5$\n- $-10^9 \\le a_i \\le 10^9$",
        "notes": "Namunada $4, -1, 2, 1$ davri $6$ foyda beradi.",
        "samples": ["9\n-2 1 -3 4 -1 2 1 -5 4\n"], "time": 2000, "memory": 256, "gen": gen_al017, "public": False,
    },
    {
        "code": "AL018", "title": "Daraxt diametri", "difficulty": 2000, "tags": ["Daraxtlar", "Graflar"],
        "statement": "$n$ ta uchli daraxt berilgan. Daraxt diametri — ikki uch orasidagi eng uzun yo'ldagi qirralar soni. Diametrni toping.",
        "input_spec": "Birinchi qatorda $n$. Keyingi $n - 1$ ta qatorda qirralar: $u$ va $v$.",
        "output_spec": "Daraxt diametri.",
        "constraints": "- $1 \\le n \\le 2 \\cdot 10^5$",
        "notes": "Namunada eng uzun yo'l $4 - 2 - 1 - 3 - 5$ bo'lib, 4 ta qirradan iborat.",
        "samples": ["5\n1 2\n1 3\n2 4\n3 5\n"], "time": 2000, "memory": 256, "gen": gen_al018, "public": False,
    },
]


def build_tests(problem):
    """Return ``[(input, output, is_sample), ...]`` for a problem definition."""
    solve = reference(problem["code"])
    rng = random.Random(f"algolab-{problem['code']}")
    tests = [(s, solve(s), True) for s in problem["samples"]]
    tests += [(t, solve(t), False) for t in problem["gen"](rng)]
    return tests
