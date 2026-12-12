"""Police brain: Minimax with Alpha-Beta Pruning.

Police is the maximizer (highest score), thief is the minimizer
(lowest score). Alpha-Beta cuts branches that cannot change the
result, so fewer nodes are checked and the AI is faster.
"""

import time

from game_logic import EXIT, bfs_distance, evaluate, legal_moves


class PoliceAI:
    def __init__(self, use_pruning=True):
        self.use_pruning = use_pruning
        self.nodes_evaluated = 0
        self.teammates = ()

    def minimax(self, police, thief, depth, police_turn, alpha, beta, ply):
        self.nodes_evaluated += 1
        if police == thief:
            return 1000 - ply * 10          # faster capture is better
        if thief == EXIT:
            # Faster escape is better for the thief. The distance terms
            # keep police chasing/guarding instead of oscillating.
            return (-1000 + ply * 10 - bfs_distance(police, thief)
                    - bfs_distance(police, EXIT))
        if depth == 0:
            return evaluate(police, thief)

        if police_turn:                     # maximizer
            best = float("-inf")
            for move in legal_moves(police, is_police=True):
                score = self.minimax(move, thief, depth - 1, False,
                                     alpha, beta, ply + 1)
                best = max(best, score)
                alpha = max(alpha, best)
                if self.use_pruning and beta <= alpha:
                    break                   # prune: branch cannot help
            return evaluate(police, thief) if best == float("-inf") else best

        best = float("inf")                 # thief: minimizer
        for move in legal_moves(thief, is_police=False):
            score = self.minimax(police, move, depth - 1, True,
                                 alpha, beta, ply + 1)
            best = min(best, score)
            beta = min(beta, best)
            if self.use_pruning and beta <= alpha:
                break                       # prune
        return evaluate(police, thief) if best == float("inf") else best

    def choose_move(self, police, thief, depth, previous=None, teammates=()):
        """Return (move, nodes_evaluated, time_ms, score)."""
        self.nodes_evaluated = 0
        self.teammates = tuple(teammates)
        start = time.perf_counter()

        # Never move onto a teammate's cell (officers would stack).
        moves = legal_moves(police, is_police=True, occupied=self.teammates) \
            or legal_moves(police, is_police=True)

        best_move = best_key = None
        best_score = float("-inf")
        for move in moves:
            # Full window at the root = exact score for every move;
            # Alpha-Beta still prunes inside each branch. Ties are
            # broken by: no bouncing back, spreading from teammates,
            # guarding the exit, best immediate score, closing on thief.
            score = self.minimax(move, thief, depth - 1, False,
                                 float("-inf"), float("inf"), 1)
            spread = min((bfs_distance(move, mate) for mate in self.teammates),
                         default=99)
            key = (score, 0 if move == previous else 1, min(spread, 4),
                   -bfs_distance(move, EXIT), evaluate(move, thief),
                   -bfs_distance(move, thief))
            if best_key is None or key > best_key:
                best_key, best_score, best_move = key, score, move

        time_ms = (time.perf_counter() - start) * 1000
        return best_move, self.nodes_evaluated, round(time_ms, 2), best_score


if __name__ == "__main__":
    # Report table: Minimax vs Alpha-Beta nodes and time.
    from game_logic import POLICE_START, THIEF_START

    for depth in (2, 4, 6):
        for pruning in (False, True):
            move, nodes, time_ms, score = PoliceAI(pruning).choose_move(
                POLICE_START, THIEF_START, depth)
            label = "Alpha-Beta" if pruning else "Minimax   "
            print(f"Depth {depth} | {label} | move={move} "
                  f"nodes={nodes} time={time_ms} ms score={score}")
