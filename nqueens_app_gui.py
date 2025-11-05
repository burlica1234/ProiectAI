import tkinter as tk
from tkinter import messagebox
import random, time, math
from collections import defaultdict, deque
import threading

random.seed()

# ---------------- Utilitare N-Queens ----------------
def is_safe_partial(cols, r, c):
    """Verifică dacă putem pune o regină pe (r,c) având o plasare parțială 'cols' (cols[i]=row pentru coloana i < c)."""
    for pc, pr in enumerate(cols):
        if pr == r or abs(pr - r) == abs(pc - c):
            return False
    return True

def expand_partial(cols, N):
    """Succesorii pentru stare parțială: adăugăm regină în următoarea coloană, doar poziții valide."""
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

# ---------------- Solvers (PDF) ----------------

# 1) Backtracking (exact)
def solve_backtracking(N, time_limit=5.0):
    start = time.time()
    if N > 14:
        return {"success": False, "time": 0.0, "reason": f"skipped (N={N} too large)"}
    cols = set(); d1 = set(); d2 = set()
    sol = [-1] * N
    found = False

    def bt(r):
        nonlocal found
        if found: return True
        if time.time() - start > time_limit: return False
        if r == N:
            found = True
            return True
        for c in range(N):
            if c in cols or (r-c) in d1 or (r+c) in d2:
                continue
            cols.add(c); d1.add(r-c); d2.add(r+c)
            sol[r] = c
            if bt(r+1): return True
            cols.remove(c); d1.remove(r-c); d2.remove(r+c)
        return False

    bt(0)
    return {"success": found, "time": time.time()-start, "reason": None if found else "no solution"}

# 2) BFS pe stări parțiale
def solve_bfs(N, time_limit=3.0, max_nodes=200_000):
    start = time.time()
    q = deque([[]])
    nodes = 0
    while q and time.time()-start < time_limit and nodes < max_nodes:
        s = q.popleft(); nodes += 1
        if len(s) == N:
            return {"success": True, "time": time.time()-start, "nodes": nodes}
        for ns in expand_partial(s, N):
            q.append(ns)
    return {"success": False, "time": time.time()-start, "reason": "timeout/node cap", "nodes": nodes}

# 3) DFS pe stări parțiale
def solve_dfs(N, time_limit=3.0, max_nodes=200_000):
    start = time.time()
    stack = [[]]
    nodes = 0
    while stack and time.time()-start < time_limit and nodes < max_nodes:
        s = stack.pop(); nodes += 1
        if len(s) == N:
            return {"success": True, "time": time.time()-start, "nodes": nodes}
        for ns in expand_partial(s, N):
            stack.append(ns)
    return {"success": False, "time": time.time()-start, "reason": "timeout/node cap", "nodes": nodes}

# 4) IDDFS (DFS limitat în adâncime crescută)
def solve_iddfs(N, time_limit=3.0, depth_cap=None):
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
            return {"success": True, "time": time.time()-start, "nodes": nodes, "depth": depth}
        if time.time()-start > time_limit: break
    return {"success": False, "time": time.time()-start, "reason": "timeout", "nodes": nodes}

# 5) Uniform Cost Search (cost unitar -> echivalent cu BFS)
def solve_ucs(N, time_limit=3.0, max_nodes=200_000):
    return solve_bfs(N, time_limit=time_limit, max_nodes=max_nodes)

# 6) Bidirectional (nu are tranziții inverse naturale la N-Queens) -> skip
def solve_bidirectional_skip(N, time_limit=0.0):
    return {"success": False, "time": 0.0, "reason": "skipped (no natural reverse transitions)"}

# 7) Greedy Best-First (constructiv)
def solve_greedy_constructive(N, time_limit=2.0):
    start = time.time()
    state = []
    for c in range(N):
        if time.time()-start > time_limit:
            return {"success": False, "time": time.time()-start, "reason": "timeout"}
        best_r = None; best_cost = None
        for r in range(N):
            if is_safe_partial(state, r, c):
                cost = 0
            else:
                cost = 1_000_000
            if best_cost is None or cost < best_cost:
                best_cost = cost; best_r = r
        if best_cost >= 1_000_000:
            return {"success": False, "time": time.time()-start, "reason": "dead end"}
        state.append(best_r)
    return {"success": True, "time": time.time()-start}

# 8) Hill-Climbing (cu restarts)
def solve_hill_climb(N, restarts=20, max_iter_per_restart=5000, time_limit=5.0):
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution"}
    start = time.time()

    def conflicts(board):
        rows=defaultdict(int); d1=defaultdict(int); d2=defaultdict(int)
        for c,r in enumerate(board): rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1
        tot=0
        for c,r in enumerate(board):
            tot += (rows[r]-1)+(d1[r-c]-1)+(d2[r+c]-1)
        return tot//2

    for _ in range(restarts):
        if time.time()-start>time_limit: break
        board=[random.randrange(N) for _ in range(N)]
        curr=conflicts(board)
        if curr==0: return {"success": True, "time": time.time()-start}
        for _ in range(max_iter_per_restart):
            if time.time()-start>time_limit: break
            col=random.randrange(N)
            best_conf=curr; best_move=None
            for r in range(N):
                if r==board[col]: continue
                old=board[col]; board[col]=r; c=conflicts(board); board[col]=old
                if c<best_conf: best_conf=c; best_move=r
            if best_move is None: break
            board[col]=best_move; curr=best_conf
            if curr==0: return {"success": True, "time": time.time()-start}
    return {"success": False, "time": time.time()-start, "reason": "no solution"}

# 9) Simulated Annealing
def solve_simulated_annealing(N, time_limit=5.0, T0=None, cooling=0.995):
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution"}
    start = time.time()
    board=[random.randrange(N) for _ in range(N)]
    curr=conflicts_full(board)
    if curr==0: return {"success": True, "time": 0.0}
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
            board[col]=old
        T *= cooling
        if curr==0:
            return {"success": True, "time": time.time()-start}
    return {"success": False, "time": time.time()-start, "reason": "stuck"}

# 10) Beam Search (k-candidates)
def solve_beam_search(N, k=20, time_limit=3.0):
    start=time.time()
    def h_partial(state):
        rows=defaultdict(int); d1=defaultdict(int); d2=defaultdict(int)
        for c,r in enumerate(state): rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1
        tot=0
        for c,r in enumerate(state):
            tot += (rows[r]-1)+(d1[r-c]-1)+(d2[r+c]-1)
        return tot//2

    beam=[[]]
    while beam and time.time()-start<time_limit:
        for s in beam:
            if len(s)==N: return {"success": True, "time": time.time()-start}
        new_candidates=[]
        for s in beam:
            for ns in expand_partial(s, N):
                new_candidates.append(ns)
        if not new_candidates: break
        new_candidates.sort(key=h_partial)
        beam = new_candidates[:k]
    return {"success": False, "time": time.time()-start, "reason": "timeout/empty beam"}

# 11) A* (varianta "repair" pe tablă completă)
def solve_a_star_repair(N, time_limit=3.0):
    from heapq import heappush, heappop
    start=time.time()

    def neighbors(board):
        for c in range(N):
            old=board[c]
            for r in range(N):
                if r==old: continue
                nb=board[:] ; nb[c]=r
                yield nb

    init=[random.randrange(N) for _ in range(N)]
    g_cost={tuple(init):0}
    pq=[]
    heappush(pq, (conflicts_full(init), init))
    visited=set()

    while pq and time.time()-start<time_limit:
        f_val, state = heappop(pq)
        key=tuple(state)
        if key in visited: continue
        visited.add(key)
        h=conflicts_full(state)
        if h==0:
            return {"success": True, "time": time.time()-start}
        for nb in neighbors(state):
            k=tuple(nb)
            if k in visited: continue
            tentative_g=g_cost[key]+1
            if tentative_g < g_cost.get(k, 1e18):
                g_cost[k]=tentative_g
                heappush(pq, (tentative_g + conflicts_full(nb), nb))
    return {"success": False, "time": time.time()-start, "reason": "timeout"}




# ---------------- Alegerea câștigătorului ----------------
def choose_best(results):
    successes = [(name, r) for name,r in results.items() if r.get('success')]
    if successes:
        best = min(successes, key=lambda x: x[1].get('time', float('inf')))
        return best[0]
    # dacă nimeni nu reușește, alegem cel mai scurt timp (fallback)
    return min(results.items(), key=lambda kv: kv[1].get('time', float('inf')))[0]

# ---------------- GUI ----------------
class NQueensTextApp:

    def __init__(self, root):
        self.root = root
        self.root.title("N-Queens Quiz Text Input")
        self.root.geometry("700x450")
        self.root.config(bg="#1e1e2f")

        self.title_label = tk.Label(root, text="AI Quiz: Problema N-Queens", font=("Segoe UI", 18, "bold"), fg="white", bg="#1e1e2f")
        self.title_label.pack(pady=20)

        self.question_label = tk.Label(root, text="", font=("Segoe UI", 14), wraplength=600, fg="#f2f2f2", bg="#1e1e2f")
        self.question_label.pack(pady=20)

        self.entry = tk.Entry(root, font=("Segoe UI", 14))
        self.entry.pack(pady=10)

        self.submit_button = tk.Button(root, text="Trimite răspuns", font=("Segoe UI", 12), bg="#0078D7", fg="white",
                                       command=self.submit_answer)
        self.submit_button.pack(pady=5)

        self.result_label = tk.Label(root, text="", font=("Segoe UI", 13, "bold"), fg="#00ff99", bg="#1e1e2f")
        self.result_label.pack(pady=15)

        self.start_button = tk.Button(root, text="Generează întrebare", font=("Segoe UI", 12), bg="#0078D7", fg="white",
                                      command=self.start_question)
        self.start_button.pack(pady=10)

        self.N = None
        self.correct_algorithm = None
        self.results = None

    def _compute_leaderboard(self):
        """Clasament după timp. Preferă doar reușitele; dacă nu există, folosește toți (fallback)."""
        items = []
        # întâi, încearcă doar succesurile
        for name, res in (self.results or {}).items():
            if res.get("success"):
                items.append((name, res.get("time", float("inf"))))

        if not items:
            # fallback: nimeni n-a reușit -> ordonăm toți după timp, ca să poți da % relativ
            for name, res in (self.results or {}).items():
                items.append((name, res.get("time", float("inf"))))

        items.sort(key=lambda x: x[1])  # cel mai rapid primul
        self.leaderboard = items

    def _score_answer(self, user_text):
        if not getattr(self, "leaderboard", None):
            return 0, "Niciun algoritm nu a reușit; nu există clasament."

        name_map = {name.lower(): name for name, _ in self.leaderboard}
        aliases = {
            "a*": "A*", "a-star": "A*", "astar": "A*",
            "ucs": "UCS", "greedy": "Greedy Best-First",
            "hill climbing": "Hill-Climbing", "hill-climbing": "Hill-Climbing",
            "simulated annealing": "Simulated Annealing",
            "beam": "Beam Search", "beam search": "Beam Search",
            "backtracking": "Backtracking", "bkt": "Backtracking",
            "bfs": "BFS", "dfs": "DFS", "iddfs": "IDDFS",
        }

        key = user_text.strip().lower()
        chosen = name_map.get(key) or name_map.get(aliases.get(key, "").lower())
        if not chosen:
            return 0, "Algoritmul indicat nu se află în clasament (n-a găsit soluție sau nume necunoscut)."

        m = len(self.leaderboard)
        best_name, best_time = self.leaderboard[0]

        # --- TOLERANȚĂ DE EGALITATE ---
        # Folosim și toleranță absolută, și relativă ca să acoperim timpi foarte mici.
        abs_tol = 1e-5  # 0.0005s (0.5 ms)
        rel_tol = 0.001  # 1%

        winners = [n for (n, t) in self.leaderboard
                   if t <= best_time * (1 + rel_tol) + abs_tol]

        # poziția & timpul pentru algoritmul ales
        rank, t_i = None, None
        for idx, (n, t) in enumerate(self.leaderboard):
            if n == chosen:
                rank, t_i = idx, t
                break
        if rank is None:
            return 0, "Algoritmul indicat nu se află în clasament."

        # dacă e în setul câștigătorilor la egalitate ⇒ 100%
        if chosen in winners:
            if len(winners) == 1:
                return 100, f"E primul în clasament cu {t_i:.3f}s."
            else:
                return 100, f"E pe locul 1 la egalitate (t={t_i:.3f}s; {len(winners)} algoritmi au același timp)."

        # altfel, scor parțial în funcție de loc + raport de timp
        eps = 1e-6
        best_time_eps = max(best_time, eps)
        t_i_eps = max(t_i, best_time_eps)
        time_component = best_time_eps / t_i_eps  # (0,1]
        rank_component = 1 - (rank / m)  # (0,1)
        w_rank, w_time = 0.5, 0.5
        score = round(100 * (w_rank * rank_component + w_time * time_component))
        score = max(score, 5)  # podea minimă pentru răspuns valid
        expl = f"Locul {rank + 1} din {m} (t={t_i:.3f}s; cel mai bun {best_time:.3f}s)."
        return score, expl

    def start_question(self):
        self.result_label.config(text="")
        self.entry.delete(0, tk.END)
        # 1) generează întrebarea imediat
        self.N = random.randint(4, 15)
        self.question_label.config(
            text=f"Care este cea mai potrivită strategie pentru problema N-Queens cu N = {self.N}?"
        )
        self.correct_algorithm = None
        self.results = None

        # 2) pornește benchmark-ul în fundal
        self.start_button.config(state="disabled")
        self.question_label.config(text=self.question_label.cget("text") + "\n\n(Calculez algoritmii în fundal...)")
        threading.Thread(target=self._run_algorithms_bg, daemon=True).start()

    def _run_algorithms_bg(self):
        self.results = {
            "Backtracking": solve_backtracking(self.N, time_limit=5.0),
            "BFS": solve_bfs(self.N, time_limit=3.0),
            "UCS": solve_ucs(self.N, time_limit=3.0),
            "DFS": solve_dfs(self.N, time_limit=3.0),
            "IDDFS": solve_iddfs(self.N, time_limit=3.0),
            "Bidirectional": solve_bidirectional_skip(self.N),
            "Greedy Best-First": solve_greedy_constructive(self.N, time_limit=2.0),
            "Hill-Climbing": solve_hill_climb(self.N, time_limit=5.0),
            "Simulated Annealing": solve_simulated_annealing(self.N, time_limit=5.0),
            "Beam Search": solve_beam_search(self.N, k=20, time_limit=3.0),
            "A*": solve_a_star_repair(self.N, time_limit=3.0),
            # dacă ai scos Min-Conflicts, nu-l adăuga aici
        }
        # ➊ construim clasamentul (cu fallback) și ➋ setăm câștigătorul
        self._compute_leaderboard()
        self.correct_algorithm = self.leaderboard[0][0] if self.leaderboard else None

        self.root.after(0, lambda: (
            self.start_button.config(state="normal"),
            self.question_label.config(
                text=f"Care este cea mai potrivită strategie pentru problema N-Queens cu N = {self.N}?"
            )
        ))

    def display_question(self):
        self.question_label.config(
            text=f"Care este cea mai potrivită strategie pentru problema N-Queens cu N = {self.N}?"
        )
        self.start_button.config(state="normal")

    def submit_answer(self):
        # dacă încă nu avem rezultate/clasament
        if self.results is None or not hasattr(self, "leaderboard"):
            messagebox.showinfo("Se calculează", "Încă rulez algoritmii pentru instanța curentă. Mai așteaptă puțin 😊")
            return
        if not self.leaderboard:
            messagebox.showerror("Eroare", "Nu am putut construi clasamentul (nici rezultate disponibile).")
            return

        user_answer = self.entry.get().strip()
        score, expl = self._score_answer(user_answer)

        if score == 100:
            text = f"✅ Corect! {score}% — {expl}"
            color = "#00ff99"
        elif score > 0:
            text = f"🟨 Parțial corect: {score}% — {expl}"
            color = "#ffcc00"
        else:
            text = f"❌ Greșit: {score}% — {expl}"
            color = "#ff5555"

        self.result_label.config(text=text, fg=color)

        # popup cu CLASAMENT
        lines = []
        for idx, (name, t) in enumerate(self.leaderboard, start=1):
            mark = "🥇" if idx == 1 else " "
            lines.append(f"{mark} {idx}. {name}: {t:.3f}s (success={self.results[name].get('success')})")
        messagebox.showinfo("Clasament algoritmi", "\n".join(lines))


if __name__ == "__main__":
    root = tk.Tk()
    app = NQueensTextApp(root)
    root.mainloop()
