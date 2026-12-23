"""IITG.ai Square One, Task 2. Public interface: get_move(fen) -> UCI."""
from time import perf_counter

# A 10 x 12 mailbox puts a border around the 64 squares. a1 is 21.
# White pieces have positive signs. Black pieces have negative signs.
PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING = range(1, 7)
OFF = 9
FILES = "abcdefgh"
SQUARES = tuple(r * 10 + f for r in range(2, 10) for f in range(1, 9))
LABEL = [""] * 120
for sq in SQUARES:
    LABEL[sq] = FILES[sq % 10 - 1] + str(sq // 10 - 1)

DIAGONALS = (-11, -9, 9, 11)
STRAIGHTS = (-10, -1, 1, 10)
ALL_DIRS = DIAGONALS + STRAIGHTS
KNIGHT_STEPS = (-21, -19, -12, -8, 8, 12, 19, 21)
SLIDE = ((), (), (), DIAGONALS, STRAIGHTS, ALL_DIRS, ())
KNIGHT_TO = [tuple(i + d for d in KNIGHT_STEPS if i + d in SQUARES)
             for i in range(120)]
KING_TO = [tuple(i + d for d in ALL_DIRS if i + d in SQUARES)
           for i in range(120)]
# Clear castling rights if a king or rook moves, or a home rook is captured.
RETAIN = [15] * 120
RETAIN[21], RETAIN[25], RETAIN[28] = 13, 12, 14
RETAIN[91], RETAIN[95], RETAIN[98] = 7, 3, 11


def parse(fen):
    layout, turn, castles, ep, half, _ = fen.split()
    board = [OFF] * 120
    for i in SQUARES:
        board[i] = 0
    for row, rank in enumerate(layout.split("/")):
        index = 91 - row * 10
        for ch in rank:
            if ch.isdigit():
                index += int(ch)
            else:
                sign = 1 if ch.isupper() else -1
                board[index] = sign * " pnbrqk".index(ch.lower())
                index += 1
    side = 1 if turn == "w" else -1
    rights = sum(1 << i for i, ch in enumerate("KQkq") if ch in castles)
    target = LABEL.index(ep) if ep != "-" else 0
    # Store the two kings from the perspective of the player to move.
    return (board, side, board.index(side * KING), board.index(-side * KING),
            rights, target, int(half))


def uci(move):
    src, dst, promo = move
    return LABEL[src] + LABEL[dst] + ("  nbrq"[promo] if promo else "")


def attacked(b, sq, by):
    origin = sq - 10 * by
    if b[origin - 1] == by or b[origin + 1] == by:
        return True
    knight, king = by * KNIGHT, by * KING
    for i in KNIGHT_TO[sq]:
        if b[i] == knight:
            return True
    for i in KING_TO[sq]:
        if b[i] == king:
            return True
    queen, bishop, rook = by * QUEEN, by * BISHOP, by * ROOK
    for d in DIAGONALS:
        i = sq + d
        while b[i] == 0:
            i += d
        if b[i] == bishop or b[i] == queen:
            return True
    for d in STRAIGHTS:
        i = sq + d
        while b[i] == 0:
            i += d
        if b[i] == rook or b[i] == queen:
            return True
    return False


def candidates(pos, tactical=False):
    """Generate moves before checking whether they expose our own king."""
    b, side, own, _, rights, ep, _ = pos
    step = side * 10
    start_rank = 3 if side == 1 else 8
    for src in SQUARES:
        kind = b[src] * side
        if kind <= 0:
            continue
        if kind == PAWN:
            dst = src + step
            promote = dst >= 91 or dst <= 28
            if not b[dst]:
                if promote:
                    for piece in (QUEEN, KNIGHT, ROOK, BISHOP):
                        yield src, dst, piece
                elif not tactical:
                    yield src, dst, 0
                    if src // 10 == start_rank and not b[dst + step]:
                        yield src, dst + step, 0
            for to in (dst - 1, dst + 1):
                if -KING < side * b[to] < 0 or (to == ep and b[to - step] == -side):
                    if promote:
                        for piece in (QUEEN, KNIGHT, ROOK, BISHOP):
                            yield src, to, piece
                    else:
                        yield src, to, 0
        elif kind == KNIGHT or kind == KING:
            for to in (KNIGHT_TO[src] if kind == KNIGHT else KING_TO[src]):
                taken = side * b[to]
                if -KING < taken < 0 or (not tactical and not taken):
                    yield src, to, 0
        else:
            for d in SLIDE[kind]:
                to = src + d
                while not b[to]:
                    if not tactical:
                        yield src, to, 0
                    to += d
                if -KING < side * b[to] < 0:
                    yield src, to, 0
    if tactical or not rights:
        return
    home, short, long = (25, 1, 2) if side == 1 else (95, 4, 8)
    if own != home or not rights & (short | long) or attacked(b, home, -side):
        return
    # Check the transit square here. play() checks the destination.
    if (rights & short and b[home + 3] == side * ROOK and
            not (b[home + 1] or b[home + 2]) and not attacked(b, home + 1, -side)):
        yield home, home + 2, 0
    if (rights & long and b[home - 4] == side * ROOK and
            not (b[home - 1] or b[home - 2] or b[home - 3]) and
            not attacked(b, home - 1, -side)):
        yield home, home - 2, 0


def play(pos, move):
    """Try a generated move on a copy. Reject self-check, including en passant pins."""
    b, side, own, other, rights, ep, half = pos
    src, dst, promo = move
    kind = b[src] * side
    board = b.copy()
    board[src] = 0
    board[dst] = side * promo if promo else b[src]
    target = 0
    if kind == PAWN:
        if dst == ep:
            board[dst - side * 10] = 0
        elif abs(dst - src) == 20:
            target = (src + dst) // 2
    elif kind == KING:
        own = dst
        if dst - src == 2:
            board[src + 3], board[src + 1] = 0, side * ROOK
        elif dst - src == -2:
            board[src - 4], board[src - 1] = 0, side * ROOK
    if attacked(board, own, -side):
        return None
    rights &= RETAIN[src] & RETAIN[dst]
    clock = 0 if kind == PAWN or b[dst] else half + 1
    return board, -side, other, own, rights, target, clock


def in_check(pos):
    return attacked(pos[0], pos[2], -pos[1])


def legal(pos):
    for move in candidates(pos):
        nxt = play(pos, move)
        if nxt is not None:
            yield move, nxt


# Small hand-designed evaluation. All geometry below concerns individual
# squares. There is no book, position database or transposition cache.
VALUE = (0, 100, 320, 335, 510, 945, 20000)
PHASE = (0, 0, 1, 1, 2, 4, 0)
MG = [[0] * 120 for _ in range(13)]
EG = [[0] * 120 for _ in range(13)]
EDGE = [0] * 120
for sq in SQUARES:
    file = sq % 10
    x = min(file - 1, 8 - file)
    for side in (1, -1):
        rank = sq // 10 - 1 if side == 1 else 10 - sq // 10
        y = min(rank - 1, 8 - rank)
        center = x + y
        EDGE[sq] = 6 - center
        # Bonuses in hundredths of a pawn. Rank is relative to the mover.
        mid = (0,
               (0, 0, 1, 4, 9, 16, 30, 60, 0)[rank] + x * 3
               + (14 if file in (4, 5) and rank in (4, 5) else 0)
               - (14 if file in (4, 5) and rank == 2 else 0),
               12 * center - 46 - (13 if rank == 1 else 0),
               6 * center - 20 - (12 if rank == 1 else 0),
               3 * x + (21 if rank == 7 else 0),
               3 * center - 9 - (9 if rank > 2 else 0),
               -13 * y - 7 * x - (18 if rank > 2 else 0)
               + (34 if rank == 1 and file in (2, 3, 7) else 0))
        end = (0, (0, 0, 0, 8, 14, 26, 50, 92, 0)[rank],
               9 * center - 34, 5 * center - 14,
               3 * center + (14 if rank == 7 else 0),
               5 * center - 12, 13 * center - 34)
        for k in range(1, 7):
            material = VALUE[k] if k != KING else 0
            MG[side * k][sq] = side * (material + mid[k])
            EG[side * k][sq] = side * (material + end[k])


def evaluate(pos):
    b, side, own, other, _, _, _ = pos
    mg = eg = phase = bishops_w = bishops_b = 0
    # Track the rearmost pawn of each colour on each file.
    white = [100] * 10
    black = [0] * 10
    pawns = []
    rooks = []
    for i in SQUARES:
        piece = b[i]
        if not piece:
            continue
        mg += MG[piece][i]
        eg += EG[piece][i]
        k = abs(piece)
        phase += PHASE[k]
        if k == PAWN:
            f = i % 10
            pawns.append(i)
            if piece == PAWN:
                if white[f] == 100:
                    white[f] = i
                else:
                    mg -= 12
                    eg -= 17
            else:
                if black[f]:
                    mg += 12
                    eg += 17
                black[f] = i
        elif k == BISHOP:
            if piece > 0:
                bishops_w += 1
            else:
                bishops_b += 1
        elif k == ROOK:
            rooks.append(i)
    if not pawns and phase <= 1:
        return 0
    pair = int(bishops_w >= 2) - int(bishops_b >= 2)
    mg += 28 * pair
    eg += 42 * pair
    for i in pawns:
        f = i % 10
        if b[i] > 0:
            if white[f - 1] == white[f + 1] == 100:
                mg -= 12
                eg -= 9
            if max(black[f - 1], black[f], black[f + 1]) // 10 <= i // 10:
                advance = i // 10 - 3
                mg += 3 * advance * advance
                eg += 6 * advance * advance
        else:
            if black[f - 1] == black[f + 1] == 0:
                mg += 12
                eg += 9
            if min(white[f - 1], white[f], white[f + 1]) // 10 >= i // 10:
                advance = 8 - i // 10
                mg -= 3 * advance * advance
                eg -= 6 * advance * advance
    for i in rooks:
        f = i % 10
        if b[i] > 0 and white[f] == 100:
            mg += 12 if black[f] else 23
        if b[i] < 0 and not black[f]:
            mg -= 12 if white[f] < 100 else 23

    wk, bk = (own, other) if side == 1 else (other, own)
    if phase > 6:
        for d in (9, 10, 11):
            if b[wk + d] == PAWN:
                mg += 12
            if b[bk - d] == -PAWN:
                mg -= 12
    # Convert a material advantage by bringing the king closer in an ending.
    if phase <= 5 and abs(eg) > 240:
        distance = max(abs(wk % 10 - bk % 10), abs(wk // 10 - bk // 10))
        if eg > 0:
            eg += 13 * EDGE[bk] - 10 * distance
        else:
            eg -= 13 * EDGE[wk] - 10 * distance
    phase = min(phase, 24)
    return side * (mg * phase + eg * (24 - phase)) // 24 + 7


MATE = 30000
INF = 32000
MAX_PLY = 60
BUDGET = 0.72


class TimeUp(Exception):
    pass


class Search:
    """Search-local state only. A new object is created for every FEN."""
    def __init__(self, deadline):
        self.deadline = deadline
        self.nodes = 0
        self.depth = 0
        self.killers = [[None, None] for _ in range(MAX_PLY)]
        self.history = [[0] * 120 for _ in range(120)]
        self.path = [None] * MAX_PLY

    def tick(self):
        self.nodes += 1
        if perf_counter() >= self.deadline:
            raise TimeUp

    def order(self, pos, ply, tactical=False):
        b, side, _, _, _, ep, _ = pos
        first, second = self.killers[ply]
        ranked = []
        for move in candidates(pos, tactical):
            src, dst, promo = move
            piece = b[src]
            victim = abs(b[dst])
            if not victim and dst == ep and abs(piece) == PAWN:
                victim = PAWN
            if victim or promo:
                score = 100000 + 16 * (VALUE[victim] + VALUE[promo]) - VALUE[abs(piece)]
            elif move == first:
                score = 80000
            elif move == second:
                score = 70000
            else:
                score = side * (MG[piece][dst] - MG[piece][src])
                score += min(20000, self.history[src][dst])
                if abs(piece) == KING and abs(dst - src) == 2:
                    score += 65
                elif abs(piece) != PAWN:
                    ahead = dst + 10 * side
                    if b[ahead - 1] == -side or b[ahead + 1] == -side:
                        score -= 70
            ranked.append((score, move))
        ranked.sort(reverse=True)
        return ranked

    def quiet(self, pos, alpha, beta, ply, left):
        # Only search captures and promotions at a normal leaf. In check the
        # player must escape, even when the only defence is a quiet move.
        self.tick()
        checked = in_check(pos)
        if pos[6] >= 100:
            return -MATE + ply if checked and next(legal(pos), None) is None else 0
        if ply >= MAX_PLY - 1 or left <= 0:
            if next(legal(pos), None) is None:
                return -MATE + ply if checked else 0
            return evaluate(pos)
        if not checked:
            stand = evaluate(pos)
            if stand >= beta:
                # Guard against counting a stalemate as a material win.
                return stand if next(legal(pos), None) is not None else 0
            alpha = max(alpha, stand)
        found = False
        for _, move in self.order(pos, ply, not checked):
            child = play(pos, move)
            if child is None:
                continue
            found = True
            if not checked and not move[2]:
                gain = VALUE[abs(pos[0][move[1]])] or 100
                if stand + gain + 160 < alpha and not in_check(child):
                    continue
            score = -self.quiet(child, -beta, -alpha, ply + 1, left - 1)
            if score >= beta:
                return score
            if score > alpha:
                alpha = score
        if not found:
            if checked:
                return -MATE + ply
            if next(legal(pos), None) is None:
                return 0
        return alpha

    def search(self, pos, depth, alpha, beta, ply, can_pass=True):
        self.tick()
        b, side, own, other, rights, ep, half = pos
        if half >= 100:
            return -MATE + ply if in_check(pos) and next(legal(pos), None) is None else 0
        # Discourage reversible cycles in this variation. A lone FEN does
        # not tell us which positions were visited before this call.
        if half >= 4:
            for i in range(ply - 4, max(-1, ply - half - 1), -2):
                prev = self.path[i]
                if prev[0] == b and prev[4] == rights and prev[5] == ep:
                    return 0
        self.path[ply] = pos
        if depth <= 0 or ply >= MAX_PLY - 2:
            return self.quiet(pos, alpha, beta, ply, 14)
        checked = in_check(pos)
        narrow = beta == alpha + 1
        # A reduced search after a hypothetical pass can show that a move
        # already beats the cutoff. Avoid it in check and pawn endings.
        if (can_pass and narrow and depth >= 3 and not checked and abs(beta) < 25000
                and evaluate(pos) >= beta and
                (side * ROOK in b or side * QUEEN in b) and half < 90):
            passed = (b, -side, other, own, rights, 0, 0)
            score = -self.search(passed, depth - 3 - depth // 6, -beta, 1 - beta,
                                 ply + 1, False)
            if score >= beta:
                return beta
        best = -INF
        count = 0
        for priority, move in self.order(pos, ply):
            child = play(pos, move)
            if child is None:
                continue
            count += 1
            if count == 1:
                score = -self.search(child, depth - 1, -beta, -alpha, ply + 1)
            else:
                # Probe late quiet moves cheaply, then verify improvements.
                reduction = 0
                if (depth >= 3 and count > 4 and not checked and priority < 70000
                        and not in_check(child)):
                    reduction = 2 if depth >= 5 and count > 10 else 1
                score = -self.search(child, depth - 1 - reduction, -alpha - 1, -alpha, ply + 1)
                if reduction and score > alpha:
                    score = -self.search(child, depth - 1, -alpha - 1, -alpha, ply + 1)
                if alpha < score < beta:
                    score = -self.search(child, depth - 1, -beta, -alpha, ply + 1)
            if score > best:
                best = score
            if score >= beta:
                if priority < 100000:
                    pair = self.killers[ply]
                    if move != pair[0]:
                        pair[1], pair[0] = pair[0], move
                    self.history[move[0]][move[1]] += depth * depth
                return score
            alpha = max(alpha, score)
        if count == 0:
            return -MATE + ply if checked else 0
        return best

    def pick(self, pos, limit=24):
        self.path[0] = pos
        options = []
        for _, move in self.order(pos, 0):
            child = play(pos, move)
            if child is not None:
                options.append((move, child))
        if not options:
            raise ValueError("Position must have at least one legal move")
        chosen = options[0][0]
        if len(options) == 1:
            return chosen
        try:
            for move, child in options:
                self.tick()
                if in_check(child) and next(legal(child), None) is None:
                    return move
            for depth in range(1, limit + 1):
                alpha = -INF
                scored = []
                for n, (move, child) in enumerate(options):
                    self.tick()
                    if n == 0:
                        value = -self.search(child, depth - 1, -INF, INF, 1)
                    else:
                        value = -self.search(child, depth - 1, -alpha - 1, -alpha, 1)
                        if value > alpha:
                            value = -self.search(child, depth - 1, -INF, -alpha, 1)
                    scored.append((value, move, child))
                    alpha = max(alpha, value)
                scored.sort(key=lambda row: row[0], reverse=True)
                chosen = scored[0][1]
                self.depth = depth
                if alpha >= MATE - MAX_PLY:
                    break
                options = [(m, p) for _, m, p in scored]
        except TimeUp:
            # Discard partial iterations. The fallback was already checked.
            pass
        return chosen


def get_move(fen: str) -> str:
    """Return one legal UCI move for a non-terminal standard chess FEN."""
    deadline = perf_counter() + BUDGET
    return uci(Search(deadline).pick(parse(fen)))
