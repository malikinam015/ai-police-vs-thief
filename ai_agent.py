"""Police AI using Minimax with Alpha-Beta Pruning.

The police maximizes the position score and the thief minimizes it.
Alpha-Beta keeps track of score bounds and skips branches that cannot
change the best decision.
"""

import time

from game_logic import EXIT, bfs_distance, evaluate, legal_moves


class PoliceAI:
    """Choose a police move by searching possible future turns."""

    def __init__(self, use_pruning=True):
        self.use_pruning = use_pruning
        self.nodes_evaluated = 0
        self.teammates = ()

    def minimax(self, police, thief, depth, police_turn, alpha, beta, ply):
        """Score a future position by assuming both sides play optimally.

        ``depth`` is the number of moves left to search. ``alpha`` is the
        best score found for police; ``beta`` is the best found for thief.
        """
        self.nodes_evaluated += 1
        if police == thief:
            return 1000 - ply * 10
        if thief == EXIT:
            # Reward a quick escape while still encouraging police pursuit.
            return (-1000 + ply * 10 - bfs_distance(police, thief)
                    - bfs_distance(police, EXIT))
        if depth == 0:
            return evaluate(police, thief)

        if police_turn:
            best = float("-inf")
            for move in legal_moves(police, is_police=True):
                score = self.minimax(move, thief, depth - 1, False,
                                     alpha, beta, ply + 1)
                best = max(best, score)
                alpha = max(alpha, best)
                if self.use_pruning and beta <= alpha:
                    break
            return evaluate(police, thief) if best == float("-inf") else best

        best = float("inf")
        for move in legal_moves(thief, is_police=False):
            score = self.minimax(police, move, depth - 1, True,
                                 alpha, beta, ply + 1)
            best = min(best, score)
            beta = min(beta, best)
            if self.use_pruning and beta <= alpha:
                break
        return evaluate(police, thief) if best == float("inf") else best

    def choose_move(self, police, thief, depth, previous=None, teammates=()):
        """Return the chosen move, node count, search time, and score.

        Equal-scoring moves prefer avoiding the previous cell, spreading
        away from teammates, guarding the exit, and closing on the thief.
        """
        self.nodes_evaluated = 0
        self.teammates = tuple(teammates)
        start = time.perf_counter()

        # Avoid stacking officers unless every legal move is occupied.
        moves = legal_moves(police, is_police=True, occupied=self.teammates) \
            or legal_moves(police, is_police=True)

        best_move = best_key = None
        best_score = float("-inf")
        for move in moves:
            # A full window gives an exact score for each root move.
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
