"""
AI Police vs. Thief - police ka dimagh (Minimax + Alpha-Beta Pruning).

Police maximizer hai: wo move chunti hai jis ka score sab se zyada ho.
Thief minimizer hai: police ye maan kar chalti hai ke thief hamesha
apni sab se achi move khelega, yani score sab se kam karega.

Alpha-Beta Pruning un branches ko kaat deti hai jinhein check karne ka
koi faida nahi, is liye nodes kam evaluate hote hain aur AI tez ho jati hai.
"""

import time

from game_logic import EXIT, evaluate, legal_moves


class PoliceAI:
    def __init__(self, use_pruning=True):
        self.use_pruning = use_pruning
        self.nodes_evaluated = 0

    def minimax(self, police, thief, depth, police_turn, alpha, beta, ply):
        self.nodes_evaluated += 1

        # Game khatam: jaldi pakarna zyada acha, jaldi bhaagna thief ke liye acha.
        if police == thief:
            return 1000 - ply * 10
        if thief == EXIT:
            return -1000 + ply * 10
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
                    break  # ye branch aagay check karne ka faida nahi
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
        Police ki best move chunta hai.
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
    # Chota sa test: teeno difficulties par nodes aur time dekho,
    # aur pruning ke baghair bhi, taake report ki table ban sakay.
    from game_logic import POLICE_START, THIEF_START

    for depth in (2, 4, 6):
        for pruning in (False, True):
            ai = PoliceAI(use_pruning=pruning)
            move, nodes, time_ms, score = ai.choose_move(
                POLICE_START, THIEF_START, depth)
            label = "Alpha-Beta" if pruning else "Minimax   "
            print(f"Depth {depth} | {label} | move={move} "
                  f"nodes={nodes} time={time_ms} ms score={score}")
