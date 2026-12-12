"""
AI Police vs. Thief - the police brain (Minimax + Alpha-Beta Pruning).

The police is the maximizer: it chooses the move with the highest score.
The thief is the minimizer: the police assumes the thief will always
play its best move, that is, minimize the score.

Alpha-Beta Pruning cuts off branches that are not worth checking,
so fewer nodes are evaluated and the AI becomes faster.
"""

import time

from game_logic import EXIT, bfs_distance, evaluate, legal_moves


class PoliceAI:
    def __init__(self, use_pruning=True):
        self.use_pruning = use_pruning
        self.nodes_evaluated = 0

    def minimax(self, police, thief, depth, police_turn, alpha, beta, ply):
        self.nodes_evaluated += 1

        # Game over: a faster capture is better; a faster escape is better
        # for the thief. The small distance term breaks ties between equally
        # losing moves, so the police keeps chasing and guarding the exit
        # instead of oscillating in one place when escape looks unavoidable.
        if police == thief:
            return 1000 - ply * 10
        if thief == EXIT:
            return (-1000 + ply * 10
                    - bfs_distance(police, thief)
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
                    break  # this branch is not worth checking further
            return best if best != float("-inf") else evaluate(police, thief)
        else:
            best = float("inf")
            for move in legal_moves(thief, is_police=False):
                score = self.minimax(police, move, depth - 1, True,
                                     alpha, beta, ply + 1)
                best = min(best, score)
                beta = min(beta, best)
                if self.use_pruning and beta <= alpha:
                    break
            return best if best != float("inf") else evaluate(police, thief)

    def choose_move(self, police, thief, depth):
        """
        Choose the best police move.
        Return: (move, nodes_evaluated, time_ms, score)
        """
        self.nodes_evaluated = 0
        start_time = time.perf_counter()

        best_score = float("-inf")
        best_move = None
        alpha = float("-inf")

        for move in legal_moves(police, is_police=True):
            score = self.minimax(move, thief, depth - 1, False,
                                 alpha, float("inf"), 1)
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, best_score)

        time_ms = (time.perf_counter() - start_time) * 1000
        return best_move, self.nodes_evaluated, round(time_ms, 2), best_score


if __name__ == "__main__":
    # Small test: show nodes and time for all three difficulties,
    # with and without pruning, so the report table can be built from it.
    from game_logic import POLICE_START, THIEF_START

    for depth in (2, 4, 6):
        for pruning in (False, True):
            ai = PoliceAI(use_pruning=pruning)
            move, nodes, time_ms, score = ai.choose_move(
                POLICE_START, THIEF_START, depth)
            label = "Alpha-Beta" if pruning else "Minimax   "
            print(f"Depth {depth} | {label} | move={move} "
                  f"nodes={nodes} time={time_ms} ms score={score}")
