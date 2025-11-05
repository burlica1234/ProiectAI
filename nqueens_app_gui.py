import tkinter as tk
from tkinter import messagebox
import random, time, math
from collections import defaultdict
import threading

# ---------------- Solvers ----------------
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

def solve_min_conflicts(N, max_steps_factor=50, time_limit=10.0):
    if N == 1:
        return {"success": True, "time": 0.0}
    if N in (2,3):
        return {"success": False, "time": 0.0, "reason": "no solution for N=2 or 3"}
    start = time.time()
    max_steps = max_steps_factor * N
    board = [random.randrange(N) for _ in range(N)]
    rows = defaultdict(int); d1 = defaultdict(int); d2 = defaultdict(int)
    for c,r in enumerate(board):
        rows[r]+=1; d1[r-c]+=1; d2[r+c]+=1

    def total_conflicts():
        tot=0
        for c,r in enumerate(board):
            tot += (rows[r]-1)+(d1[r-c]-1)+(d2[r+c]-1)
        return tot//2

    steps = 0
    while time.time() - start < time_limit and steps < max_steps:
        steps += 1
        conflicted = [c for c in range(N) if (rows[board[c]]>1 or d1[board[c]-c]>1 or d2[board[c]+c]>1)]
        if not conflicted:
            return {"success": True, "time": time.time()-start}
        col = random.choice(conflicted)
        best_conf = None; best_rows = []
        for r in range(N):
            conf = (rows[r]+d1[r-col]+d2[r+col]-(1 if board[col]==r else 0))
            if best_conf is None or conf<best_conf:
                best_conf=conf; best_rows=[r]
            elif conf==best_conf:
                best_rows.append(r)
        new_row = random.choice(best_rows)
        old_row = board[col]
        if new_row != old_row:
            rows[old_row]-=1; d1[old_row-col]-=1; d2[old_row+col]-=1
            board[col]=new_row
            rows[new_row]+=1; d1[new_row-col]+=1; d2[new_row+col]+=1
        if total_conflicts()==0:
            return {"success": True, "time": time.time()-start}
    return {"success": False, "time": time.time()-start, "reason": "no solution"}

def solve_hill_climb(N, restarts=20, max_iter_per_restart=5000, time_limit=10.0):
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
                board[col]=r; c=conflicts(board)
                if c<best_conf: best_conf=c; best_move=r
            if best_move is None: break
            board[col]=best_move; curr=best_conf
            if curr==0: return {"success": True, "time": time.time()-start}
    return {"success": False, "time": time.time()-start, "reason": "no solution"}

def choose_best(results):
    successes = [(name, r) for name,r in results.items() if r.get('success')]
    if successes:
        best = min(successes, key=lambda x: x[1].get('time', float('inf')))
        return best[0]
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

    def start_question(self):
        self.result_label.config(text="")
        self.question_label.config(text="Se generează întrebarea și se rulează algoritmii...")
        self.start_button.config(state="disabled")
        self.entry.delete(0, tk.END)
        threading.Thread(target=self.generate_question).start()

    def generate_question(self):
        self.N = random.randint(1, 1000)
        self.results = {
            "Backtracking": solve_backtracking(self.N),
            "Min-Conflicts": solve_min_conflicts(self.N),
            "Hill-Climbing": solve_hill_climb(self.N)
        }
        self.correct_algorithm = choose_best(self.results)
        self.root.after(0, self.display_question)

    def display_question(self):
        self.question_label.config(
            text=f"Care este cea mai potrivită strategie pentru problema N-Queens cu N = {self.N}?"
        )
        self.start_button.config(state="normal")

    def submit_answer(self):
        user_answer = self.entry.get().strip().lower()
        correct = self.correct_algorithm.lower()

        if user_answer == correct:
            text = f"✅ Corect! ({self.correct_algorithm}) este cea mai potrivită strategie."
            color = "#00ff99"
        else:
            text = f"❌ Greșit! Răspunsul corect era: {self.correct_algorithm}."
            color = "#ff5555"

        self.result_label.config(text=text, fg=color)

        # popup cu timpi și rezultate
        res_text = "\n".join([
            f"{k}: success={v['success']} time={round(v['time'],3)}s reason={v.get('reason','ok')}"
            for k,v in self.results.items()
        ])
        messagebox.showinfo("Rezultate algoritmi", res_text)


if __name__ == "__main__":
    root = tk.Tk()
    app = NQueensTextApp(root)
    root.mainloop()
