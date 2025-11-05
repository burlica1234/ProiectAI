# nqueens_competitor.py
# Solvers: backtracking (exact), min-conflicts, hill-climbing with restarts
# Demo runner: genereaza N random intre 1 si 1000 si comapara solvers.

import random, time, math
from collections import defaultdict

random.seed()  # remove or set seed for reproducibility

def generate_question():
    N = random.randint(1, 1000)
    q = f"Care este cea mai potrivită strategie (Backtracking, Min-Conflicts, Hill-Climbing cu restart) pentru N-Queens cu N = {N}? Rulați toți algoritmii și decideți care e optim (timp vs. rate de succes)."
    return N, q

# ---------------- Backtracking (exact) ----------------
def solve_backtracking(N, time_limit=5.0):
    start = time.time()
    if N > 14:
        return {"success": False, "time": 0.0, "reason": f"skipped (N={N} too large for exact backtracking)"}
    cols = set(); d1 = set(); d2 = set()
    sol = [-1] * N
    found = False

    def bt(r):
        nonlocal found
        if found: return True
        if time.time() - start > time_limit:
            return False
        if r == N:
            found = True
            return True
        for c in range(N):
            if c in cols or (r-c) in d1 or (r+c) in d2:
                continue
            cols.add(c); d1.add(r-c); d2.add(r+c)
            sol[r] = c
            if bt(r+1):
                return True
            cols.remove(c); d1.remove(r-c); d2.remove(r+c)
        return False

    bt(0)
    elapsed = time.time() - start
    return {"success": found, "time": elapsed, "solution": sol if found else None,
            "reason": (None if found else "no solution found within time_limit")}

# ---------------- Min-Conflicts ----------------
def solve_min_conflicts(N, max_steps_factor=50, time_limit=10.0):
    if N == 1:
        return {"success": True, "time": 0.0, "solution": [0]}
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution for N (2 or 3)"}
    start = time.time()
    max_steps = max_steps_factor * N
    board = [random.randrange(N) for _ in range(N)]  # board[col] = row
    rows = defaultdict(int); d1 = defaultdict(int); d2 = defaultdict(int)
    for c,r in enumerate(board):
        rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1

    def total_conflicts():
        tot=0
        for c,r in enumerate(board):
            tot += (rows[r]-1) + (d1[r-c]-1) + (d2[r+c]-1)
        return tot//2

    if total_conflicts() == 0:
        return {"success": True, "time": 0.0, "solution": board[:]}

    steps = 0
    while time.time() - start < time_limit and steps < max_steps:
        steps += 1
        conflicted = [c for c in range(N) if (rows[board[c]]>1 or d1[board[c]-c]>1 or d2[board[c]+c]>1)]
        if not conflicted:
            break
        col = random.choice(conflicted)
        best_conf = None; best_rows = []
        for r in range(N):
            # conflicts if queen at (col, r)
            conf = (rows[r] + d1[r-col] + d2[r+col] - (1 if board[col]==r else 0))
            if best_conf is None or conf < best_conf:
                best_conf = conf; best_rows = [r]
            elif conf == best_conf:
                best_rows.append(r)
        new_row = random.choice(best_rows)
        old_row = board[col]
        if new_row != old_row:
            rows[old_row] -= 1; d1[old_row-col] -= 1; d2[old_row+col] -= 1
            board[col] = new_row
            rows[new_row] += 1; d1[new_row-col] += 1; d2[new_row+col] += 1
        if total_conflicts() == 0:
            return {"success": True, "time": time.time() - start, "steps": steps, "solution": board[:]}

    return {"success": False, "time": time.time() - start, "steps": steps, "reason": "no solution found within limits", "conflicts": total_conflicts()}

# ---------------- Hill-climbing with restarts ----------------
def solve_hill_climb(N, restarts=20, max_iter_per_restart=5000, time_limit=10.0):
    if N == 1:
        return {"success": True, "time": 0.0, "solution": [0]}
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution for N (2 or 3)"}
    start = time.time()

    def conflicts_of(board):
        rows=defaultdict(int); d1=defaultdict(int); d2=defaultdict(int)
        for c,r in enumerate(board): rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1
        tot=0
        for c,r in enumerate(board):
            tot += (rows[r]-1) + (d1[r-c]-1) + (d2[r+c]-1)
        return tot//2

    for attempt in range(restarts):
        if time.time() - start > time_limit:
            break
        board = [random.randrange(N) for _ in range(N)]
        curr_conf = conflicts_of(board)
        if curr_conf == 0:
            return {"success": True, "time": time.time()-start, "solution": board}
        for it in range(max_iter_per_restart):
            if time.time() - start > time_limit:
                break
            col = random.randrange(N)
            old_row = board[col]
            best_conf = curr_conf; best_move = None
            for r in range(N):
                if r == old_row: continue
                board[col] = r
                c = conflicts_of(board)
                if c < best_conf:
                    best_conf = c; best_move = r
            if best_move is None:
                break  # local minima, restart
            board[col] = best_move
            curr_conf = best_conf
            if curr_conf == 0:
                return {"success": True, "time": time.time()-start, "solution": board}
    return {"success": False, "time": time.time()-start, "reason": "no solution found within restarts/time", "conflicts": conflicts_of(board)}

# ---------------- Runner / comparator ----------------
def choose_best(results):
    successes = [(name, r) for name,r in results.items() if r.get('success')]
    if successes:
        # choose min time among successes
        best = min(successes, key=lambda x: x[1].get('time', float('inf')))
        return {"best": best[0], "reason": "successful solution with minimal runtime", "details": best[1]}
    # none succeeded: choose least bad by time + conflicts heuristic
    def score_fail(r):
        t = r.get('time', 0.0)
        conf = r.get('conflicts', math.inf)
        if 'skipped' in r.get('reason',''):
            conf = math.inf; t += 1000
        return t + (conf if conf is not None else 0)
    best = min(results.items(), key=lambda kv: score_fail(kv[1]))
    return {"best": best[0], "reason": "no solver found; least-bad chosen", "details": best[1]}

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
