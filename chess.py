"""
Chess — Desktop App
===================
Single file. No third-party packages required.

HOW TO PLAY
-----------
• Click a white piece to select it — legal squares are highlighted.
• Drag OR click-then-click to move a piece to a highlighted square.
• The piece is STAGED (shown in green) but NOT committed yet.
• Press the green "Move — End Turn" button to confirm and let the AI reply.
• Press "Cancel" to un-stage and pick a different move.
• Buttons: Undo, Flip board, Resign.

REQUIREMENTS
------------
Python 3.8+  |  tkinter (ships with Python on Windows/macOS)
Linux: sudo apt-get install python3-tk
"""

import tkinter as tk
from tkinter import messagebox
import math, copy, random, threading, time

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS & COLOURS
# ─────────────────────────────────────────────────────────────────────────────
LIGHT_SQ   = "#d4c5a0"
DARK_SQ    = "#8b6f47"
SEL_SQ     = "#7F77DD"
STAGED_SQ  = "#1D9E75"
HINT_COL   = "#7F77DD"
LAST_LIGHT = "#b8a870"
LAST_DARK  = "#6b5030"
CHECK_SQ   = "#c0392b"

BG         = "#0f0f1e"
BG2        = "#1a1a2e"
BG3        = "#1e1e38"
ACCENT     = "#7F77DD"
ACCENT_D   = "#534AB7"
GREEN      = "#1D9E75"
GREEN_D    = "#0d2e22"
RED        = "#E24B4A"
WHITE_TXT  = "#ffffff"
GREY       = "#aaaacc"
DIM        = "#7777aa"
BORDER     = "#2a2a48"

SQ = 58          # square size in pixels
BOARD_PX = SQ * 8

# Piece unicode
GLYPHS = {
    "wK":"♔","wQ":"♕","wR":"♖","wB":"♗","wN":"♘","wP":"♙",
    "bK":"♚","bQ":"♛","bR":"♜","bB":"♝","bN":"♞","bP":"♟",
}
PIECE_COLOR = {"w": "#fffef0", "b": "#1a1520"}

# ─────────────────────────────────────────────────────────────────────────────
# BOARD REPRESENTATION
# ─────────────────────────────────────────────────────────────────────────────
def start_board():
    b = [[None]*8 for _ in range(8)]
    order = ["R","N","B","Q","K","B","N","R"]
    for c,p in enumerate(order):
        b[0][c] = "b"+p
        b[7][c] = "w"+p
    for c in range(8):
        b[1][c] = "bP"
        b[6][c] = "wP"
    return b

def piece_color(p):
    return p[0] if p else None

def opponent(color):
    return "b" if color == "w" else "w"

# ─────────────────────────────────────────────────────────────────────────────
# MOVE GENERATION
# ─────────────────────────────────────────────────────────────────────────────
def in_bounds(r, c):
    return 0 <= r < 8 and 0 <= c < 8

def pseudo_moves(board, r, c, ep_target=None, castling=None):
    """Returns list of (tr,tc) pseudo-legal moves for piece at (r,c)."""
    p = board[r][c]
    if not p:
        return []
    color = p[0]
    kind  = p[1]
    moves = []

    def slide(dirs):
        for dr,dc in dirs:
            nr,nc = r+dr,c+dc
            while in_bounds(nr,nc):
                target = board[nr][nc]
                if target is None:
                    moves.append((nr,nc))
                elif piece_color(target) != color:
                    moves.append((nr,nc)); break
                else:
                    break
                nr+=dr; nc+=dc

    if kind == "P":
        direction = -1 if color == "w" else 1
        start_row = 6 if color == "w" else 1
        # forward
        nr = r + direction
        if in_bounds(nr,c) and board[nr][c] is None:
            moves.append((nr,c))
            nr2 = r + 2*direction
            if r == start_row and in_bounds(nr2,c) and board[nr2][c] is None:
                moves.append((nr2,c))
        # captures
        for dc in [-1,1]:
            nr,nc = r+direction, c+dc
            if in_bounds(nr,nc):
                if board[nr][nc] and piece_color(board[nr][nc]) != color:
                    moves.append((nr,nc))
                elif ep_target and (nr,nc) == ep_target:
                    moves.append((nr,nc))

    elif kind == "N":
        for dr,dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            nr,nc = r+dr,c+dc
            if in_bounds(nr,nc) and piece_color(board[nr][nc]) != color:
                moves.append((nr,nc))

    elif kind == "B":
        slide([(-1,-1),(-1,1),(1,-1),(1,1)])

    elif kind == "R":
        slide([(-1,0),(1,0),(0,-1),(0,1)])

    elif kind == "Q":
        slide([(-1,-1),(-1,1),(1,-1),(1,1),(-1,0),(1,0),(0,-1),(0,1)])

    elif kind == "K":
        for dr,dc in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
            nr,nc = r+dr,c+dc
            if in_bounds(nr,nc) and piece_color(board[nr][nc]) != color:
                moves.append((nr,nc))
        # castling
        if castling:
            row = 7 if color == "w" else 0
            if r == row and c == 4:
                # kingside
                if castling.get(color+"K") and not board[row][5] and not board[row][6]:
                    if not is_attacked(board, row, 4, opponent(color)) and \
                       not is_attacked(board, row, 5, opponent(color)) and \
                       not is_attacked(board, row, 6, opponent(color)):
                        moves.append((row,6))
                # queenside
                if castling.get(color+"Q") and not board[row][3] and not board[row][2] and not board[row][1]:
                    if not is_attacked(board, row, 4, opponent(color)) and \
                       not is_attacked(board, row, 3, opponent(color)) and \
                       not is_attacked(board, row, 2, opponent(color)):
                        moves.append((row,2))
    return moves

def is_attacked(board, r, c, by_color):
    """True if square (r,c) is attacked by any piece of by_color."""
    for rr in range(8):
        for cc in range(8):
            p = board[rr][cc]
            if p and p[0] == by_color:
                if (r,c) in pseudo_moves(board, rr, cc):
                    return True
    return False

def find_king(board, color):
    for r in range(8):
        for c in range(8):
            if board[r][c] == color+"K":
                return r,c
    return None

def in_check(board, color):
    kr,kc = find_king(board, color)
    return is_attacked(board, kr, kc, opponent(color))

def legal_moves(board, r, c, ep_target=None, castling=None):
    """Filter pseudo-legal moves to only those that don't leave own king in check."""
    p = board[r][c]
    if not p:
        return []
    color = p[0]
    result = []
    for tr,tc in pseudo_moves(board, r, c, ep_target, castling):
        nb = apply_move(board, r, c, tr, tc)
        if not in_check(nb, color):
            result.append((tr,tc))
    return result

def apply_move(board, fr, fc, tr, tc, promote_to="Q"):
    """Returns new board after moving piece from (fr,fc) to (tr,tc)."""
    nb = copy.deepcopy(board)
    piece = nb[fr][fc]
    color = piece[0]
    kind  = piece[1]
    nb[tr][tc] = piece
    nb[fr][fc] = None

    # pawn promotion
    if kind == "P" and (tr == 0 or tr == 7):
        nb[tr][tc] = color + promote_to

    # en passant capture
    if kind == "P" and fc != tc and board[tr][tc] is None:
        cap_row = fr
        nb[cap_row][tc] = None

    # castling rook move
    if kind == "K":
        row = fr
        if tc == fc + 2:    # kingside
            nb[row][5] = nb[row][7]; nb[row][7] = None
        elif tc == fc - 2:  # queenside
            nb[row][3] = nb[row][0]; nb[row][0] = None

    return nb

def all_legal_moves(board, color, ep_target=None, castling=None):
    moves = []
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if p and p[0] == color:
                for tr,tc in legal_moves(board, r, c, ep_target, castling):
                    moves.append((r,c,tr,tc))
    return moves

# ─────────────────────────────────────────────────────────────────────────────
# PIECE EVALUATION TABLE (for AI)
# ─────────────────────────────────────────────────────────────────────────────
PIECE_VALUE = {"P":100,"N":320,"B":330,"R":500,"Q":900,"K":20000}

PST = {
    "P": [
        [ 0,  0,  0,  0,  0,  0,  0,  0],
        [50, 50, 50, 50, 50, 50, 50, 50],
        [10, 10, 20, 30, 30, 20, 10, 10],
        [ 5,  5, 10, 25, 25, 10,  5,  5],
        [ 0,  0,  0, 20, 20,  0,  0,  0],
        [ 5, -5,-10,  0,  0,-10, -5,  5],
        [ 5, 10, 10,-20,-20, 10, 10,  5],
        [ 0,  0,  0,  0,  0,  0,  0,  0],
    ],
    "N": [
        [-50,-40,-30,-30,-30,-30,-40,-50],
        [-40,-20,  0,  0,  0,  0,-20,-40],
        [-30,  0, 10, 15, 15, 10,  0,-30],
        [-30,  5, 15, 20, 20, 15,  5,-30],
        [-30,  0, 15, 20, 20, 15,  0,-30],
        [-30,  5, 10, 15, 15, 10,  5,-30],
        [-40,-20,  0,  5,  5,  0,-20,-40],
        [-50,-40,-30,-30,-30,-30,-40,-50],
    ],
    "B": [
        [-20,-10,-10,-10,-10,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0,  5, 10, 10,  5,  0,-10],
        [-10,  5,  5, 10, 10,  5,  5,-10],
        [-10,  0, 10, 10, 10, 10,  0,-10],
        [-10, 10, 10, 10, 10, 10, 10,-10],
        [-10,  5,  0,  0,  0,  0,  5,-10],
        [-20,-10,-10,-10,-10,-10,-10,-20],
    ],
    "R": [
        [ 0,  0,  0,  0,  0,  0,  0,  0],
        [ 5, 10, 10, 10, 10, 10, 10,  5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [ 0,  0,  0,  5,  5,  0,  0,  0],
    ],
    "Q": [
        [-20,-10,-10, -5, -5,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0,  5,  5,  5,  5,  0,-10],
        [ -5,  0,  5,  5,  5,  5,  0, -5],
        [  0,  0,  5,  5,  5,  5,  0, -5],
        [-10,  5,  5,  5,  5,  5,  0,-10],
        [-10,  0,  5,  0,  0,  0,  0,-10],
        [-20,-10,-10, -5, -5,-10,-10,-20],
    ],
    "K": [
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-20,-30,-30,-40,-40,-30,-30,-20],
        [-10,-20,-20,-20,-20,-20,-20,-10],
        [ 20, 20,  0,  0,  0,  0, 20, 20],
        [ 20, 30, 10,  0,  0, 10, 30, 20],
    ],
}

def evaluate(board, color):
    score = 0
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if not p:
                continue
            v = PIECE_VALUE[p[1]]
            pst_r = r if p[0] == "b" else 7 - r
            pst_val = PST.get(p[1], [[0]*8]*8)[pst_r][c]
            total = v + pst_val
            score += total if p[0] == color else -total
    return score

def minimax(board, depth, alpha, beta, maximizing, color, ep=None, castling=None):
    if depth == 0:
        return evaluate(board, color), None

    turn = color if maximizing else opponent(color)
    moves = all_legal_moves(board, turn, ep, castling)
    if not moves:
        if in_check(board, turn):
            return (-99999 if maximizing else 99999), None
        return 0, None

    random.shuffle(moves)
    best_move = moves[0]

    if maximizing:
        best = -math.inf
        for fr,fc,tr,tc in moves:
            nb = apply_move(board, fr, fc, tr, tc)
            val,_ = minimax(nb, depth-1, alpha, beta, False, color, None, castling)
            if val > best:
                best = val; best_move = (fr,fc,tr,tc)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best, best_move
    else:
        best = math.inf
        for fr,fc,tr,tc in moves:
            nb = apply_move(board, fr, fc, tr, tc)
            val,_ = minimax(nb, depth-1, alpha, beta, True, color, None, castling)
            if val < best:
                best = val; best_move = (fr,fc,tr,tc)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best, best_move

# ─────────────────────────────────────────────────────────────────────────────
# MAIN APPLICATION
# ─────────────────────────────────────────────────────────────────────────────
class ChessApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Chess")
        self.resizable(False, False)
        self.configure(bg=BG)
        self._show_menu()

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    # ── MAIN MENU ─────────────────────────────────────────────────────────────
    def _show_menu(self):
        self._clear()
        self.title("Chess")
        self.geometry("480x420")

        outer = tk.Frame(self, bg=BG)
        outer.place(relx=.5, rely=.5, anchor="center")

        # Logo
        logo = tk.Frame(outer, bg=BG)
        logo.pack(pady=(0,6))
        tk.Label(logo, text="Chess", font=("Arial",34,"bold"),
                 fg=WHITE_TXT, bg=BG).pack(side="left")
        tk.Label(logo, text=".", font=("Arial",34,"bold"),
                 fg=ACCENT, bg=BG).pack(side="left")

        tk.Label(outer, text="Play against a friend or the computer",
                 font=("Arial",12), fg=DIM, bg=BG).pack(pady=(0,28))

        # Mode cards
        modes = tk.Frame(outer, bg=BG)
        modes.pack()

        def card(parent, title, sub, cmd, col_span=1):
            f = tk.Frame(parent, bg=BG2, padx=18, pady=14,
                         highlightbackground=BORDER, highlightthickness=1)
            f.grid(row=0, column=0 if col_span==1 else 0,
                   columnspan=col_span, sticky="nsew", padx=5, pady=4)
            tk.Label(f, text=title, font=("Arial",13,"bold"),
                     fg=WHITE_TXT, bg=BG2).pack(anchor="w")
            tk.Label(f, text=sub, font=("Arial",10),
                     fg=DIM, bg=BG2, wraplength=160).pack(anchor="w", pady=(3,10))
            tk.Button(f, text="Play", font=("Arial",11,"bold"),
                      bg=ACCENT, fg="#000000", relief="flat", cursor="hand2",
                      activebackground=ACCENT_D, activeforeground="#000000",
                      padx=14, pady=5, command=cmd).pack(anchor="w")
            return f

        cf = tk.Frame(modes, bg=BG)
        cf.pack()

        # VS Computer card
        c1 = tk.Frame(cf, bg=BG2, padx=18, pady=14,
                      highlightbackground=BORDER, highlightthickness=1)
        c1.grid(row=0, column=0, padx=5, pady=4, sticky="nsew")
        tk.Label(c1, text="vs Computer", font=("Arial",13,"bold"),
                 fg=WHITE_TXT, bg=BG2).pack(anchor="w")
        tk.Label(c1, text="Play against an AI.\nChoose your difficulty.",
                 font=("Arial",10), fg=DIM, bg=BG2, justify="left").pack(anchor="w", pady=(3,10))

        # Difficulty selector
        diff_f = tk.Frame(c1, bg=BG2)
        diff_f.pack(anchor="w", pady=(0,10))
        self._diff_var = tk.StringVar(value="Medium")
        for d in ["Easy","Medium","Hard"]:
            rb = tk.Radiobutton(diff_f, text=d, variable=self._diff_var, value=d,
                                bg=BG2, fg=GREY, selectcolor=ACCENT_D,
                                activebackground=BG2, font=("Arial",10), cursor="hand2")
            rb.pack(side="left", padx=(0,6))

        tk.Button(c1, text="Play vs AI", font=("Arial",11,"bold"),
                  bg=ACCENT, fg="#000000", relief="flat", cursor="hand2",
                  activebackground=ACCENT_D, activeforeground="#000000",
                  padx=14, pady=5,
                  command=self._start_vs_ai).pack(anchor="w")

        # 2-player card
        c2 = tk.Frame(cf, bg=BG2, padx=18, pady=14,
                      highlightbackground=BORDER, highlightthickness=1)
        c2.grid(row=0, column=1, padx=5, pady=4, sticky="nsew")
        tk.Label(c2, text="2 Players", font=("Arial",13,"bold"),
                 fg=WHITE_TXT, bg=BG2).pack(anchor="w")
        tk.Label(c2, text="Pass & play on\none device.",
                 font=("Arial",10), fg=DIM, bg=BG2, justify="left").pack(anchor="w", pady=(3,10))
        tk.Button(c2, text="Play local", font=("Arial",11,"bold"),
                  bg=ACCENT, fg="#000000", relief="flat", cursor="hand2",
                  activebackground=ACCENT_D, activeforeground="#000000",
                  padx=14, pady=5,
                  command=self._start_two_player).pack(anchor="w")

    def _start_vs_ai(self):
        diff = self._diff_var.get()
        depth = {"Easy":1,"Medium":2,"Hard":3}[diff]
        self._start_game(vs_ai=True, ai_depth=depth, ai_label=f"Computer ({diff})")

    def _start_two_player(self):
        self._start_game(vs_ai=False)

    # ── GAME SETUP ────────────────────────────────────────────────────────────
    def _start_game(self, vs_ai=True, ai_depth=2, ai_label="Computer"):
        self._clear()
        self.geometry("1020x760")

        # Game state
        self.board     = start_board()
        self.turn      = "w"
        self.vs_ai     = vs_ai
        self.ai_depth  = ai_depth
        self.ai_label  = ai_label
        self.flipped   = False
        self.selected  = None          # (r,c) of selected piece
        self.hints     = []            # list of (r,c) legal destinations
        self.staged    = None          # ((fr,fc),(tr,tc)) staged but not committed
        self.last_move = None          # ((fr,fc),(tr,tc))
        self.ep_target = None          # en passant target square
        self.castling  = {"wK":True,"wQ":True,"bK":True,"bQ":True}
        self.move_log  = []            # list of notation strings
        self.in_check_sq = None
        self.drag_piece  = None        # piece being dragged
        self.drag_origin = None        # (r,c) drag started
        self.drag_item   = None        # canvas item id of drag ghost
        self.ai_thinking = False

        # Clocks (seconds remaining)
        self.clocks    = {"w": 600, "b": 600}
        self.clock_running = True
        self._last_tick = time.time()

        self._build_game_ui()
        self._draw_board()
        self._update_status()
        self._tick_clock()

    # ── GAME UI ───────────────────────────────────────────────────────────────
    def _build_game_ui(self):
        self.title("Chess")

        # ── Use grid for the top-level so sidebar fills height ──
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        # ── left column: everything board-related ──
        left = tk.Frame(self, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=16, pady=14)

        # Black player strip
        self.black_strip = self._make_player_strip(left, "b")
        self.black_strip.pack(fill="x", pady=(0,8))

        # Board + rank labels side by side
        board_area = tk.Frame(left, bg=BG)
        board_area.pack(anchor="w")

        self.rank_canvas = tk.Canvas(board_area, width=20, height=BOARD_PX,
                                      bg=BG, highlightthickness=0)
        self.rank_canvas.pack(side="left")

        self.canvas = tk.Canvas(board_area, width=BOARD_PX, height=BOARD_PX,
                                 bg=BG, highlightthickness=0, cursor="hand2")
        self.canvas.pack(side="left")

        # File labels below board, aligned with board (not rank labels)
        file_row = tk.Frame(left, bg=BG)
        file_row.pack(anchor="w")
        tk.Frame(file_row, width=20, bg=BG).pack(side="left")  # spacer = rank label width
        self.file_canvas = tk.Canvas(file_row, width=BOARD_PX, height=20,
                                      bg=BG, highlightthickness=0)
        self.file_canvas.pack(side="left")

        # White player strip
        self.white_strip = self._make_player_strip(left, "w")
        self.white_strip.pack(fill="x", pady=(8,0))

        # ── Move/status bar ──
        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(fill="x", pady=(10,0))

        self.status_lbl = tk.Label(btn_row, text="", font=("Arial",11),
                                    fg=DIM, bg=BG, anchor="w")
        self.status_lbl.pack(side="left", fill="x", expand=True)

        self.cancel_btn = tk.Button(btn_row, text="Cancel",
                                     font=("Arial",11), bg=BG2, fg="#EF9F27",
                                     activebackground=BG3, activeforeground="#EF9F27",
                                     relief="flat", cursor="hand2", padx=12, pady=8,
                                     highlightbackground="#854F0B", highlightthickness=1,
                                     command=self._cancel_staged)
        self.cancel_btn.pack(side="right", padx=(6,0))
        self.cancel_btn.pack_forget()

        self.move_btn = tk.Button(btn_row, text="Move — End Turn",
                                   font=("Arial",12,"bold"),
                                   bg="#2a2a40", fg="#555577",
                                   activebackground=GREEN, activeforeground=WHITE_TXT,
                                   relief="flat", cursor="hand2", padx=18, pady=8,
                                   state="disabled", command=self._commit_move)
        self.move_btn.pack(side="right")

        # ── right column: sidebar ──
        sidebar = tk.Frame(self, bg="#141420")
        sidebar.grid(row=0, column=1, sticky="nsew")

        self._build_sidebar(sidebar)

        # ── canvas bindings ──
        self.canvas.bind("<Button-1>",       self._on_click)
        self.canvas.bind("<B1-Motion>",      self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_drop)

    def _make_player_strip(self, parent, color):
        f = tk.Frame(parent, bg=BG2, padx=12, pady=10,
                     highlightbackground=BORDER, highlightthickness=1)

        av_color = ACCENT_D if color == "w" else "#2a2a48"
        av = tk.Frame(f, bg=av_color, width=34, height=34)
        av.pack(side="left", padx=(0,10))
        av.pack_propagate(False)
        initials = "Y" if (color == "w" and not self.flipped) else \
                   ("AI" if self.vs_ai else "P2")
        tk.Label(av, text=initials, bg=av_color,
                 fg=WHITE_TXT, font=("Arial",10,"bold")).place(relx=.5, rely=.5, anchor="center")

        name = self.ai_label if (color == "b" and self.vs_ai) else \
               ("You" if color == "w" else "Player 2")
        inner = tk.Frame(f, bg=BG2)
        inner.pack(side="left", fill="x", expand=True)

        name_lbl = tk.Label(inner, text=name, font=("Arial",12,"bold"),
                             fg=WHITE_TXT, bg=BG2, anchor="w")
        name_lbl.pack(anchor="w")

        cap = tk.Label(inner, text="", font=("Arial",12),
                       fg=GREY, bg=BG2, anchor="w")
        cap.pack(anchor="w")

        clock = tk.Label(f, text="10:00", font=("Arial",15,"bold"),
                         fg=ACCENT, bg=BG2, width=6, anchor="e")
        clock.pack(side="right")

        if color == "w":
            self.w_clock_lbl = clock
            self.w_cap_lbl   = cap
            self.w_name_lbl  = name_lbl
        else:
            self.b_clock_lbl = clock
            self.b_cap_lbl   = cap
            self.b_name_lbl  = name_lbl
        return f

    def _build_sidebar(self, parent):
        SB = "#141420"
        P  = dict(padx=16, pady=(0, 8))

        def section_label(text):
            tk.Label(parent, text=text, font=("Arial",9,"bold"),
                     fg=DIM, bg=SB).pack(anchor="w", padx=16, pady=(12,4))

        def divider():
            tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(4,4))

        # ── Evaluation bar ──
        section_label("EVALUATION")
        eval_bg = tk.Frame(parent, bg="#1a1a2e", height=10)
        eval_bg.pack(fill="x", padx=16, pady=(0,2))
        eval_bg.pack_propagate(False)
        self.eval_fill = tk.Frame(eval_bg, bg=LIGHT_SQ)
        self.eval_fill.place(relx=0, rely=0, relwidth=0.5, relheight=1)
        self.eval_lbl = tk.Label(parent, text="Equal", font=("Arial",9),
                                  fg=DIM, bg=SB, anchor="w")
        self.eval_lbl.pack(anchor="w", **P)

        divider()

        # ── Move history (scrollable) ──
        section_label("MOVE HISTORY")
        log_outer = tk.Frame(parent, bg="#0f0f1e",
                              highlightbackground=BORDER, highlightthickness=1)
        log_outer.pack(fill="x", padx=16, pady=(0,8))

        log_scroll = tk.Scrollbar(log_outer, orient="vertical", width=10)
        log_scroll.pack(side="right", fill="y")

        self.log_canvas = tk.Canvas(log_outer, bg="#0f0f1e",
                                     height=160, highlightthickness=0,
                                     yscrollcommand=log_scroll.set)
        self.log_canvas.pack(side="left", fill="x", expand=True)
        log_scroll.config(command=self.log_canvas.yview)

        self.log_frame = tk.Frame(self.log_canvas, bg="#0f0f1e")
        self._log_window = self.log_canvas.create_window(
            (0, 0), window=self.log_frame, anchor="nw")
        self.log_frame.bind("<Configure>", lambda e: (
            self.log_canvas.configure(
                scrollregion=self.log_canvas.bbox("all")),
            self.log_canvas.itemconfig(self._log_window,
                                        width=self.log_canvas.winfo_width())
        ))
        self.log_canvas.bind("<Configure>", lambda e:
            self.log_canvas.itemconfig(self._log_window, width=e.width))

        divider()

        # ── Controls ──
        section_label("CONTROLS")

        ctrl = tk.Frame(parent, bg=SB)
        ctrl.pack(fill="x", padx=16, pady=(0,6))
        tk.Button(ctrl, text="Flip board", font=("Arial",10),
                  bg="#1a1a2e", fg="#000000",
                  activebackground=BG3, activeforeground="#000000",
                  relief="flat", cursor="hand2", padx=10, pady=6,
                  highlightbackground=BORDER, highlightthickness=1,
                  command=self._flip_board).pack(side="left", padx=(0,6))

        tk.Button(parent, text="Resign", font=("Arial",10),
                  bg="#2a0d0d", fg="#000000",
                  activebackground="#3a1515", activeforeground="#000000",
                  relief="flat", cursor="hand2", padx=10, pady=6,
                  highlightbackground="#a32d2d", highlightthickness=1,
                  command=self._resign).pack(anchor="w", padx=16, pady=(0,8))

        divider()

        tk.Button(parent, text="← Main Menu", font=("Arial",10),
                  bg=SB, fg="#000000",
                  activebackground="#1a1a2e", activeforeground="#000000",
                  relief="flat", cursor="hand2", padx=10, pady=6,
                  command=self._show_menu).pack(anchor="w", padx=16, pady=(4,0))

    # ── BOARD DRAWING ─────────────────────────────────────────────────────────
    def _rc_to_xy(self, r, c):
        """Row/col to canvas (x,y) top-left of square, respecting flip."""
        dr = 7 - r if self.flipped else r
        dc = 7 - c if self.flipped else c
        return dc * SQ, dr * SQ

    def _xy_to_rc(self, x, y):
        """Canvas (x,y) to board (row,col), respecting flip."""
        dc = max(0, min(7, x // SQ))
        dr = max(0, min(7, y // SQ))
        r = 7 - dr if self.flipped else dr
        c = 7 - dc if self.flipped else dc
        return int(r), int(c)

    def _draw_board(self):
        self.canvas.delete("all")
        self.rank_canvas.delete("all")
        self.file_canvas.delete("all")

        # king in check?
        check_sq = None
        if in_check(self.board, self.turn):
            check_sq = find_king(self.board, self.turn)

        last_squares = set()
        if self.last_move:
            (fr,fc),(tr,tc) = self.last_move
            last_squares = {(fr,fc),(tr,tc)}
        if self.staged:
            (fr,fc),(tr,tc) = self.staged
            staged_from = (fr,fc)
            staged_to   = (tr,tc)
        else:
            staged_from = staged_to = None

        hint_set = set(self.hints)

        for r in range(8):
            for c in range(8):
                x, y = self._rc_to_xy(r, c)
                light = (r + c) % 2 == 0

                # square color
                if staged_from and (r,c) == staged_from:
                    color = "#2a4a3a"
                elif staged_to and (r,c) == staged_to:
                    color = STAGED_SQ
                elif check_sq and (r,c) == check_sq:
                    color = CHECK_SQ
                elif self.selected and (r,c) == self.selected:
                    color = SEL_SQ
                elif (r,c) in last_squares:
                    color = LAST_LIGHT if light else LAST_DARK
                else:
                    color = LIGHT_SQ if light else DARK_SQ

                self.canvas.create_rectangle(x, y, x+SQ, y+SQ, fill=color, outline="")

                # legal move hints
                if (r,c) in hint_set:
                    p = self.board[r][c]
                    if p and piece_color(p) != self.turn:
                        self.canvas.create_rectangle(x+2, y+2, x+SQ-2, y+SQ-2,
                                                      outline=HINT_COL, width=3, fill="")
                    else:
                        cx, cy = x + SQ//2, y + SQ//2
                        self.canvas.create_oval(cx-11, cy-11, cx+11, cy+11,
                                                 fill=HINT_COL, stipple="gray50", outline="")

                # piece
                p = self.board[r][c]
                if p and not (self.drag_origin == (r,c) and self.drag_item):
                    fc_col = PIECE_COLOR[p[0]]
                    self.canvas.create_text(x + SQ//2, y + SQ//2,
                                             text=GLYPHS[p],
                                             font=("Arial", int(SQ*0.58)),
                                             fill=fc_col)

        # rank labels
        for i in range(8):
            dr = i if not self.flipped else 7-i
            rank = str(8 - dr)
            y = i * SQ + SQ // 2
            self.rank_canvas.create_text(9, y, text=rank,
                                          font=("Arial",9), fill=DIM)

        # file labels
        files = "abcdefgh"
        for i in range(8):
            dc = i if not self.flipped else 7-i
            x = i * SQ + SQ // 2
            self.file_canvas.create_text(x, 9, text=files[dc],
                                          font=("Arial",9), fill=DIM)

        self._update_eval_bar()
        self._update_move_log()

    # ── INTERACTION ───────────────────────────────────────────────────────────
    def _on_click(self, event):
        if self.ai_thinking:
            return
        if self.vs_ai and self.turn == "b":
            return
        r, c = self._xy_to_rc(event.x, event.y)
        self._handle_square(r, c)
        self.drag_origin = (r, c)

    def _handle_square(self, r, c):
        p = self.board[r][c]

        # clicking a hint square → stage the move
        if self.selected and (r,c) in self.hints:
            self._stage_move(self.selected[0], self.selected[1], r, c)
            return

        # clicking own piece → select it
        if p and piece_color(p) == self.turn and not self.staged:
            self.selected = (r,c)
            self.hints = legal_moves(self.board, r, c, self.ep_target, self.castling)
            self._draw_board()
            return

        # clicking elsewhere → deselect
        self.selected = None
        self.hints = []
        self._draw_board()

    def _on_drag(self, event):
        if self.ai_thinking:
            return
        if self.vs_ai and self.turn == "b":
            return
        if not self.drag_origin:
            return
        r, c = self.drag_origin
        p = self.board[r][c]
        if not p or piece_color(p) != self.turn or self.staged:
            return

        # create drag ghost on first motion
        if not self.drag_item:
            self.hints = legal_moves(self.board, r, c, self.ep_target, self.castling)
            self.selected = (r,c)
            self._draw_board()
            self.drag_item = self.canvas.create_text(
                event.x, event.y,
                text=GLYPHS[p],
                font=("Arial", int(SQ*0.65)),
                fill=PIECE_COLOR[p[0]],
                tags="drag"
            )
        else:
            self.canvas.coords(self.drag_item, event.x, event.y)

    def _on_drop(self, event):
        if not self.drag_item:
            self.drag_origin = None
            return
        self.canvas.delete(self.drag_item)
        self.drag_item = None
        r, c = self._xy_to_rc(event.x, event.y)
        origin = self.drag_origin
        self.drag_origin = None
        if origin and (r,c) in self.hints:
            self._stage_move(origin[0], origin[1], r, c)
        else:
            self._draw_board()

    def _stage_move(self, fr, fc, tr, tc):
        """Stage a move without committing — shows green highlight, enables Move button."""
        self.staged   = ((fr,fc),(tr,tc))
        self.selected = None
        self.hints    = []
        self._draw_board()

        # update status
        p = self.board[fr][fc]
        files = "abcdefgh"
        notation = f"{GLYPHS[p]}  {files[fc]}{8-fr} → {files[tc]}{8-tr}"
        self.status_lbl.configure(text=f"Staged: {notation}", fg=GREEN)

        # enable Move button
        self.move_btn.configure(state="normal", bg=GREEN,
                                 fg="#000000", text="Move — End Turn",
                                 activebackground="#0F6E56", activeforeground="#000000")
        self.cancel_btn.pack(side="right", padx=(6,0), before=self.move_btn)

    def _cancel_staged(self):
        self.staged   = None
        self.selected = None
        self.hints    = []
        self._reset_move_btn()
        self._draw_board()

    def _reset_move_btn(self):
        self.move_btn.configure(state="disabled", bg="#2a2a40",
                                 fg="#555577", text="Move — End Turn",
                                 activebackground=GREEN)
        self.cancel_btn.pack_forget()
        self.status_lbl.configure(text="", fg=DIM)

    def _commit_move(self):
        """Player confirms staged move."""
        if not self.staged:
            return
        (fr,fc),(tr,tc) = self.staged
        self._execute_move(fr, fc, tr, tc)

    def _execute_move(self, fr, fc, tr, tc):
        p = self.board[fr][fc]
        kind = p[1]
        color = p[0]

        # check pawn promotion
        if kind == "P" and (tr == 0 or tr == 7):
            self.staged = None
            self._reset_move_btn()
            self._show_promotion_dialog(fr, fc, tr, tc)
            return

        # update en passant
        if kind == "P" and abs(tr - fr) == 2:
            self.ep_target = ((fr+tr)//2, tc)
        else:
            self.ep_target = None

        # update castling rights
        if kind == "K":
            self.castling[color+"K"] = False
            self.castling[color+"Q"] = False
        if kind == "R":
            if fc == 0: self.castling[color+"Q"] = False
            if fc == 7: self.castling[color+"K"] = False

        # record notation
        files = "abcdefgh"
        nb = apply_move(self.board, fr, fc, tr, tc)
        cap = "x" if self.board[tr][tc] else ""
        note = f"{GLYPHS[p]}{files[fc]}{8-fr}{cap}{files[tc]}{8-tr}"

        # apply
        self.board     = nb
        self.last_move = ((fr,fc),(tr,tc))
        self.staged    = None
        self.move_log.append((color, note))

        self._reset_move_btn()
        self._switch_turn()

    def _show_promotion_dialog(self, fr, fc, tr, tc):
        """Modal dialog for pawn promotion."""
        color = self.board[fr][fc][0]
        choices = [color+"Q", color+"R", color+"B", color+"N"]
        modal = tk.Toplevel(self)
        modal.title("Promote pawn")
        modal.configure(bg=BG2)
        modal.resizable(False, False)
        modal.grab_set()
        modal.geometry("+%d+%d" % (self.winfo_rootx()+300, self.winfo_rooty()+250))

        tk.Label(modal, text="Choose promotion piece",
                 font=("Arial",13,"bold"), fg=WHITE_TXT, bg=BG2).pack(pady=(16,10), padx=20)

        row = tk.Frame(modal, bg=BG2)
        row.pack(padx=20, pady=(0,16))

        def pick(piece_code):
            promote_to = piece_code[1]
            nb = apply_move(self.board, fr, fc, tr, tc, promote_to)
            files = "abcdefgh"
            orig_piece = self.board[fr][fc]
            note = f"{GLYPHS[orig_piece]}={GLYPHS[piece_code]}{files[tc]}{8-tr}"
            self.board = nb
            self.last_move = ((fr,fc),(tr,tc))
            self.ep_target = None
            self.move_log.append((color, note))
            self._reset_move_btn()
            modal.destroy()
            self._switch_turn()

        for pc in choices:
            btn = tk.Button(row, text=GLYPHS[pc],
                            font=("Arial",28),
                            bg="#0f0f1e", fg=PIECE_COLOR[color],
                            activebackground=ACCENT_D,
                            relief="flat", cursor="hand2",
                            width=2, height=1,
                            highlightbackground=BORDER, highlightthickness=1,
                            command=lambda p=pc: pick(p))
            btn.pack(side="left", padx=5)

    def _switch_turn(self):
        self.turn = opponent(self.turn)
        self._draw_board()
        self._update_status()

        # check game over
        moves = all_legal_moves(self.board, self.turn, self.ep_target, self.castling)
        if not moves:
            if in_check(self.board, self.turn):
                winner = opponent(self.turn)
                self._game_over("checkmate", winner)
            else:
                self._game_over("stalemate", None)
            return

        if self.vs_ai and self.turn == "b":
            self.ai_thinking = True
            self._update_status()
            threading.Thread(target=self._ai_move, daemon=True).start()

    def _ai_move(self):
        depth = self.ai_depth
        _, move = minimax(self.board, depth, -math.inf, math.inf,
                           True, "b", self.ep_target, self.castling)
        time.sleep(0.3)  # brief pause so it doesn't feel instant
        if move:
            fr,fc,tr,tc = move
            self.after(0, lambda: self._execute_move_ai(fr,fc,tr,tc))
        self.ai_thinking = False

    def _execute_move_ai(self, fr, fc, tr, tc):
        self.ai_thinking = False
        p = self.board[fr][fc]
        color = p[0]
        kind = p[1]

        if kind == "P" and abs(tr-fr) == 2:
            self.ep_target = ((fr+tr)//2, tc)
        else:
            self.ep_target = None

        if kind == "K":
            self.castling[color+"K"] = False
            self.castling[color+"Q"] = False
        if kind == "R":
            if fc == 0: self.castling[color+"Q"] = False
            if fc == 7: self.castling[color+"K"] = False

        files = "abcdefgh"
        cap = "x" if self.board[tr][tc] else ""
        note = f"{GLYPHS[p]}{files[fc]}{8-fr}{cap}{files[tc]}{8-tr}"

        promote_to = "Q"
        if kind == "P" and (tr == 0 or tr == 7):
            promote_to = "Q"

        self.board = apply_move(self.board, fr, fc, tr, tc, promote_to)
        self.last_move = ((fr,fc),(tr,tc))
        self.move_log.append((color, note))
        self._switch_turn()

    # ── CONTROLS ──────────────────────────────────────────────────────────────
    def _undo(self):
        # Simple undo: restart with same settings (full undo needs history stack)
        messagebox.showinfo("Undo", "Full undo coming soon!\n(Tip: use Cancel to un-stage a move before committing.)")

    def _flip_board(self):
        self.flipped = not self.flipped
        self.selected = None
        self.hints = []
        self._draw_board()

    def _resign(self):
        if messagebox.askyesno("Resign", "Are you sure you want to resign?"):
            winner = "b" if self.turn == "w" else "w"
            self._game_over("resign", winner)

    # ── STATUS & UI UPDATES ───────────────────────────────────────────────────
    def _update_status(self):
        if self.ai_thinking:
            self.status_lbl.configure(text="Computer is thinking…", fg=DIM)
            return
        if self.staged:
            return  # handled by _stage_move

        if self.turn == "w":
            self.white_strip.configure(highlightbackground=ACCENT)
            self.black_strip.configure(highlightbackground=BORDER)
            msg = "Your turn"
            self.w_name_lbl.configure(fg=WHITE_TXT)
            self.b_name_lbl.configure(fg=GREY)
        else:
            self.black_strip.configure(highlightbackground=ACCENT)
            self.white_strip.configure(highlightbackground=BORDER)
            msg = self.ai_label if self.vs_ai else "Player 2's turn"
            self.b_name_lbl.configure(fg=WHITE_TXT)
            self.w_name_lbl.configure(fg=GREY)

        if in_check(self.board, self.turn):
            msg += " · CHECK"
            self.status_lbl.configure(text=msg, fg=RED)
        else:
            self.status_lbl.configure(text=msg, fg=GREY)

    def _update_eval_bar(self):
        try:
            score = evaluate(self.board, "w")
            frac = 0.5 + score / 3000
            frac = max(0.05, min(0.95, frac))
            # use place relwidth so it fills proportionally regardless of sidebar width
            self.eval_fill.place(relx=0, rely=0, relwidth=frac, relheight=1)
            diff = score / 100
            if abs(diff) < 0.3:
                self.eval_lbl.configure(text="Equal")
            elif diff > 0:
                self.eval_lbl.configure(text=f"White +{diff:.1f}")
            else:
                self.eval_lbl.configure(text=f"Black +{-diff:.1f}")
        except Exception:
            pass

    def _update_move_log(self):
        for w in self.log_frame.winfo_children():
            w.destroy()
        white_moves = [m for c,m in self.move_log if c=="w"]
        black_moves = [m for c,m in self.move_log if c=="b"]
        n_turns = max(len(white_moves), len(black_moves), 1)

        for i in range(n_turns):
            wm = white_moves[i] if i < len(white_moves) else ""
            bm = black_moves[i] if i < len(black_moves) else ""
            turn_n = i + 1
            row = tk.Frame(self.log_frame, bg="#0f0f1e")
            row.pack(fill="x", pady=1, padx=4)
            tk.Label(row, text=f"{turn_n}.", font=("Arial",10),
                     fg=DIM, bg="#0f0f1e", width=3, anchor="e").pack(side="left")
            is_last_w = (i == len(white_moves)-1 and self.turn == "b")
            is_last_b = (i == len(black_moves)-1 and self.turn == "w")
            for txt, highlight in [(wm, is_last_w), (bm, is_last_b)]:
                bg_ = "#2a2a48" if highlight else "#0f0f1e"
                fg_ = WHITE_TXT if highlight else GREY
                tk.Label(row, text=txt, font=("Arial",10),
                         fg=fg_, bg=bg_, width=7, anchor="w").pack(side="left", padx=2)

        # auto-scroll to bottom
        try:
            self.log_canvas.update_idletasks()
            self.log_canvas.yview_moveto(1.0)
        except Exception:
            pass

    # ── CLOCK ─────────────────────────────────────────────────────────────────
    def _tick_clock(self):
        if not self.clock_running:
            return
        now = time.time()
        elapsed = now - self._last_tick
        self._last_tick = now
        if not self.ai_thinking:
            self.clocks[self.turn] = max(0, self.clocks[self.turn] - elapsed)
        self._refresh_clocks()
        if self.clocks[self.turn] <= 0:
            self._game_over("timeout", opponent(self.turn))
            return
        self.after(500, self._tick_clock)

    def _refresh_clocks(self):
        def fmt(s):
            m, sec = int(s) // 60, int(s) % 60
            return f"{m}:{sec:02d}"
        try:
            self.w_clock_lbl.configure(text=fmt(self.clocks["w"]),
                                        fg=ACCENT if self.turn=="w" else DIM)
            self.b_clock_lbl.configure(text=fmt(self.clocks["b"]),
                                        fg=ACCENT if self.turn=="b" else DIM)
        except Exception:
            pass

    # ── GAME OVER ─────────────────────────────────────────────────────────────
    def _game_over(self, reason, winner):
        self.clock_running = False
        self.selected = None
        self.hints = []
        self.staged = None
        self._draw_board()

        # count moves
        total_moves = len(self.move_log)
        w_time = 600 - self.clocks["w"]
        time_str = f"{int(w_time)//60}m {int(w_time)%60}s"

        if reason == "checkmate":
            title = "You win!" if winner == "w" else \
                    ("Computer wins" if self.vs_ai else "Player 2 wins")
            sub = "Checkmate"
        elif reason == "stalemate":
            title = "Draw"
            sub = "Stalemate — no legal moves"
        elif reason == "resign":
            title = "You win!" if winner == "w" else "Computer wins"
            sub = "Opponent resigned"
        elif reason == "timeout":
            title = "You win!" if winner == "w" else "Time out!"
            sub = "Clock ran out"
        else:
            title = "Game over"
            sub = ""

        # overlay modal
        overlay = tk.Frame(self, bg="#0f0f1e")
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)

        modal = tk.Frame(overlay, bg=BG2, padx=28, pady=24,
                         highlightbackground=BORDER, highlightthickness=1)
        modal.place(relx=.42, rely=.5, anchor="center")

        crown = "♔" if winner == "w" else ("♚" if winner == "b" else "=")
        tk.Label(modal, text=crown, font=("Arial",40),
                 fg=WHITE_TXT, bg=BG2).pack()
        tk.Label(modal, text=title, font=("Arial",22,"bold"),
                 fg=WHITE_TXT, bg=BG2).pack(pady=(0,4))
        tk.Label(modal, text=sub, font=("Arial",12),
                 fg=DIM, bg=BG2).pack(pady=(0,20))

        stats = tk.Frame(modal, bg=BG2)
        stats.pack(pady=(0,20))
        for i, (label, val) in enumerate([("Moves", str(total_moves)),
                                            ("Time", time_str)]):
            sf = tk.Frame(stats, bg="#0f0f1e", padx=14, pady=8)
            sf.grid(row=0, column=i, padx=4)
            tk.Label(sf, text=label, font=("Arial",9),
                     fg=DIM, bg="#0f0f1e").pack()
            tk.Label(sf, text=val, font=("Arial",14,"bold"),
                     fg=GREY, bg="#0f0f1e").pack()

        btns = tk.Frame(modal, bg=BG2)
        btns.pack()
        tk.Button(btns, text="Play Again", font=("Arial",12,"bold"),
                  bg=ACCENT, fg=WHITE_TXT, activebackground=ACCENT_D,
                  relief="flat", cursor="hand2", padx=20, pady=8,
                  command=lambda: (overlay.destroy(), self._start_game(
                      self.vs_ai, self.ai_depth, self.ai_label))).pack(side="left", padx=6)
        tk.Button(btns, text="Main Menu", font=("Arial",12),
                  bg=BG2, fg=ACCENT, activebackground=BG3,
                  relief="flat", cursor="hand2", padx=16, pady=8,
                  highlightbackground=ACCENT_D, highlightthickness=1,
                  command=self._show_menu).pack(side="left", padx=6)


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = ChessApp()
    app.mainloop()
