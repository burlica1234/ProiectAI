# nqueens_competitor.py
# Solvers: backtracking (exact), min-conflicts, hill-climbing with restarts
# Demo runner: genereaza N random intre 1 si 1000 si comapara solvers.

import random, time, math
from collections import defaultdict, deque

random.seed()  # remove or set seed for reproducibility

def generate_question():
    N = random.randint(1, 10)
    q = f"Care este cea mai potrivită strategie (Backtracking, Min-Conflicts, Hill-Climbing cu restart) pentru N-Queens cu N = {N}? Rulați toți algoritmii și decideți care e optim (timp vs. rate de succes)."
    return N, q

# ---------------- Backtracking (exact) ----------------
def is_safe_partial(cols, r, c):
    """verifică dacă putem pune o regină pe (r,c) având o plasare parțială 'cols' (cols[i]=row pentru coloana i < c)."""
    for pc, pr in enumerate(cols):
        if pr == r or abs(pr - r) == abs(pc - c):
            return False
    return True

def expand_partial(cols, N):
    """succesorii pentru stare parțială: adăugăm regină în următoarea coloană, doar poziții valide"""
    c = len(cols)
    for r in range(N):
        if is_safe_partial(cols, r, c):
            yield cols + [r]

def conflicts_full(board):
    rows=defaultdict(int); d1=defaultdict(int); d2=defaultdict(int)
    for c,r in enumerate(board): rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1
    tot=0
    for c,r in enumerate(board):
        tot += (rows[r]-1)+(d1[r-c]-1)+(d2[r+c]-1)
    return tot//2

# ------------ 1) Backtracking (exact) ------------
def solve_backtracking(N, time_limit=5.0):
    start = time.time()
    if N > 14:
        return {"success": False, "time": 0.0, "reason": f"skipped (N={N} too large for exact backtracking)"}
    sol = []

    def bt(c):
        if time.time() - start > time_limit: return False
        if c == N: return True
        for r in range(N):
            if is_safe_partial(sol, r, c):
                sol.append(r)
                if bt(c+1): return True
                sol.pop()
        return False

    ok = bt(0)
    return {"success": ok, "time": time.time()-start, "solution": sol[:] if ok else None,
            "reason": None if ok else "no solution within limits"}

# ------------ 2) BFS pe stări parțiale ------------
def solve_bfs(N, time_limit=5.0, max_nodes=200_000):
    start = time.time()
    q = deque([[]])  # fiecare stare = listă de rânduri pentru coloanele [0..len-1]
    nodes = 0
    while q and time.time()-start < time_limit and nodes < max_nodes:
        s = q.popleft(); nodes += 1
        if len(s) == N:
            return {"success": True, "time": time.time()-start, "solution": s, "nodes": nodes}
        for ns in expand_partial(s, N):
            q.append(ns)
    return {"success": False, "time": time.time()-start, "reason": "timeout or node cap", "nodes": nodes}

# ------------ 3) DFS pe stări parțiale ------------
def solve_dfs(N, time_limit=5.0, max_nodes=200_000):
    start = time.time()
    stack = [[]]
    nodes = 0
    while stack and time.time()-start < time_limit and nodes < max_nodes:
        s = stack.pop(); nodes += 1
        if len(s) == N:
            return {"success": True, "time": time.time()-start, "solution": s, "nodes": nodes}
        # push succesorii (LIFO)
        for ns in expand_partial(s, N):
            stack.append(ns)
    return {"success": False, "time": time.time()-start, "reason": "timeout or node cap", "nodes": nodes}

# ------------ 4) IDDFS (DFS cu limită de adâncime crescută) ------------
def solve_iddfs(N, time_limit=5.0, depth_cap=None):
    start = time.time()
    if depth_cap is None: depth_cap = N
    nodes = 0
    def dls(state, limit):
        nonlocal nodes
        if time.time()-start > time_limit: return None
        if len(state) == N: return state
        if len(state) == limit: return None
        for ns in expand_partial(state, N):
            nodes += 1
            res = dls(ns, limit)
            if res is not None: return res
        return None

    for depth in range(depth_cap+1):
        res = dls([], depth)
        if res is not None:
            return {"success": True, "time": time.time()-start, "solution": res, "nodes": nodes, "depth": depth}
        if time.time()-start > time_limit: break
    return {"success": False, "time": time.time()-start, "reason": "timeout", "nodes": nodes}

# ------------ 5) Uniform Cost Search ------------
# Cu cost unitar pe tranziții, UCS == BFS (observația din curs). :contentReference[oaicite:3]{index=3}
def solve_ucs(N, time_limit=5.0, max_nodes=200_000):
    return solve_bfs(N, time_limit=time_limit, max_nodes=max_nodes)

# ------------ 6) Bidirectional (skip justificat) ------------
def solve_bidirectional_skip(N, time_limit=5.0):
    # Conform cursului, e dificil de definit tranziții inverse pentru reconstrucție la N-Queens;
    # în practică nu îl folosim aici. :contentReference[oaicite:4]{index=4}
    return {"success": False, "time": 0.0, "reason": "skipped (no natural reverse transitions for N-Queens)"}

# ------------ 7) Greedy Best-First (constructiv) ------------
def solve_greedy_constructive(N, time_limit=3.0):
    start = time.time()
    state = []
    for c in range(N):
        if time.time()-start > time_limit:
            return {"success": False, "time": time.time()-start, "reason": "timeout"}
        # alegem rândul cu cele mai puține conflicte adăugate
        best_r = None; best_cost = None
        for r in range(N):
            if is_safe_partial(state, r, c):
                # cost = 0 pentru plasări valide (greedy pur)
                cost = 0
            else:
                # invalid -> cost mare
                cost = 1e9
            if best_cost is None or cost < best_cost:
                best_cost = cost; best_r = r
        if best_cost >= 1e9:
            return {"success": False, "time": time.time()-start, "reason": "dead end"}
        state.append(best_r)
    return {"success": True, "time": time.time()-start, "solution": state}

# ------------ 8) Hill-Climbing (cu restarts) ------------
def solve_hill_climb(N, restarts=20, max_iter_per_restart=5000, time_limit=10.0):
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution"}
    start = time.time()

    def conf(board): return conflicts_full(board)

    for _ in range(restarts):
        if time.time()-start>time_limit: break
        board=[random.randrange(N) for _ in range(N)]
        curr=conf(board)
        if curr==0: return {"success": True, "time": time.time()-start, "solution": board}
        for _ in range(max_iter_per_restart):
            if time.time()-start>time_limit: break
            col=random.randrange(N)
            best_conf=curr; best_move=None
            for r in range(N):
                if r==board[col]: continue
                old=board[col]; board[col]=r; c=conf(board); board[col]=old
                if c<best_conf: best_conf=c; best_move=r
            if best_move is None: break
            board[col]=best_move; curr=best_conf
            if curr==0: return {"success": True, "time": time.time()-start, "solution": board}
    return {"success": False, "time": time.time()-start, "reason": "no solution"}

# ------------ 9) Simulated Annealing (trajecorie) ------------
def solve_simulated_annealing(N, time_limit=10.0, T0=None, cooling=0.995):
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution"}
    start = time.time()
    board=[random.randrange(N) for _ in range(N)]
    curr=conflicts_full(board)
    if curr==0: return {"success": True, "time": 0.0, "solution": board}
    if T0 is None: T0 = max(1.0, N/2)
    T=T0
    while time.time()-start<time_limit and T>1e-6:
        col=random.randrange(N)
        r_new=random.randrange(N)
        old=board[col]
        if r_new==old: continue
        board[col]=r_new
        new_conf=conflicts_full(board)
        delta=new_conf - curr
        if delta<=0 or random.random() < math.exp(-delta/max(T,1e-9)):
            curr=new_conf
        else:
            board[col]=old  # revert
        T *= cooling
        if curr==0:
            return {"success": True, "time": time.time()-start, "solution": board}
    return {"success": False, "time": time.time()-start, "reason": "stuck"}

# ------------ 10) Beam Search (k-candidates) ------------
def solve_beam_search(N, k=20, time_limit=5.0):
    start=time.time()
    # beam rulează pe stări parțiale; scor = euristica (atacuri potențiale la plasarea curentă)
    def h_partial(state):
        # scor mai mic e mai bun
        # număr de conflicte între reginele plasate
        rows=defaultdict(int); d1=defaultdict(int); d2=defaultdict(int)
        for c,r in enumerate(state): rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1
        tot=0
        for c,r in enumerate(state):
            tot += (rows[r]-1)+(d1[r-c]-1)+(d2[r+c]-1)
        return tot//2

    beam=[[]]  # începem cu stare goală
    while beam and time.time()-start<time_limit:
        # final?
        for s in beam:
            if len(s)==N: return {"success": True, "time": time.time()-start, "solution": s}
        new_candidates=[]
        for s in beam:
            for ns in expand_partial(s, N):
                new_candidates.append(ns)
        if not new_candidates: break
        # top-k după euristică (mic mai bun)
        new_candidates.sort(key=h_partial)
        beam = new_candidates[:k]
    return {"success": False, "time": time.time()-start, "reason": "timeout/empty beam"}

# ------------ 11) A* (repair pe tablă completă) ------------
def solve_a_star_repair(N, time_limit=5.0):
    # Stare = board complet (o regină/coloană); operator = mută o regină pe alt rând în aceeași coloană
    # g = #mutări, h = #conflicte (admisibil – subestimează mutările necesare pentru a elimina conflicte).
    start=time.time()
    from heapq import heappush, heappop

    def neighbors(board):
        for c in range(N):
            old=board[c]
            for r in range(N):
                if r==old: continue
                nb=board[:] ; nb[c]=r
                yield nb

    init=[random.randrange(N) for _ in range(N)]
    g={tuple(init):0}
    f_heap=[]
    heappush(f_heap, (conflicts_full(init), init))

    visited=set()
    while f_heap and time.time()-start<time_limit:
        f_val, state = heappop(f_heap)
        key=tuple(state)
        if key in visited: continue
        visited.add(key)
        h=conflicts_full(state)
        if h==0:
            return {"success": True, "time": time.time()-start, "solution": state}
        for nb in neighbors(state):
            k=tuple(nb)
            if k in visited: continue
            tentative_g=g[key]+1
            if tentative_g < g.get(k, 1e18):
                g[k]=tentative_g
                heappush(f_heap, (tentative_g + conflicts_full(nb), nb))
    return {"success": False, "time": time.time()-start, "reason": "timeout"}


# ------------ Comparator / alegerea “corectului” ------------
def choose_best(results):
    successes = [(name, r) for name,r in results.items() if r.get('success')]
    if successes:
        best = min(successes, key=lambda x: x[1].get('time', float('inf')))
        return best[0]
    # dacă niciunul n-a reușit: alegem cel “mai puțin rău” după timp + conflicte (unde avem)
    def score_fail(r):
        t = r.get('time', 0.0)
        conf = r.get('conflicts', math.inf)
        if 'skipped' in r.get('reason',''):  # penalizează skip
            conf = math.inf; t += 1000
        return t + (conf if conf is not None else 0)
    return min(results.items(), key=lambda kv: score_fail(kv[1]))[0]

def run_demo_once(seed=None):
    if seed is not None:
        random.seed(seed)
    N, question = generate_question()
    print("Întrebarea:", question)
    results = {}
    results['backtracking'] = solve_backtracking(N, time_limit=5.0)
    results['min_conflicts'] = solve_min_conflicts(N, max_steps_factor=50, time_limit=10.0)
    results['hill_climbing'] = solve_hill_climb(N, restarts=20, max_iter_per_restart=5000, time_limit=10.0)
    print("\nRezultate:")
    for k,v in results.items():
        print(f"{k}: {v}")
    best = choose_best(results)
    print("\nRecomandare:", best)
    return {"N": N, "results": results, "best": best}

if __name__ == "__main__":
    summary = run_demo_once()
