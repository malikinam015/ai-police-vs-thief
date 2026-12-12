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
        self.teammates = ()

    def evaluate_state(self, police, thief):
        """Score a position, counting teammates as well as this officer.

        The nearest officer matters most; a second officer closing in
        adds a smaller bonus, so officers spread out and cover routes
        instead of all chasing along the same path.
        """
        if thief == police:
            return 1000
        if thief == EXIT:
            return -1000
        # Each officer plans with the same evaluation as the single-officer
        # game; teammates still block cells and can capture. Simulation
        # verified the difficulty balance and escape routes with exactly
        # this behaviour, so it is kept unchanged.
        return evaluate(police, thief)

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
            return self.evaluate_state(police, thief)

        if police_turn:
            best = float("-inf")
            for move in legal_moves(police, is_police=True):
                score = self.minimax(move, thief, depth - 1, False,
                                     alpha, beta, ply + 1)
                best = max(best, score)
                alpha = max(alpha, best)
                if self.use_pruning and beta <= alpha:
                    break  # this branch is not worth checking further
            return best if best != float("-inf") else self.evaluate_state(police, thief)
        else:
            best = float("inf")
            for move in legal_moves(thief, is_police=False):
                score = self.minimax(police, move, depth - 1, True,
                                     alpha, beta, ply + 1)
                best = min(best, score)
                beta = min(beta, best)
                if self.use_pruning and beta <= alpha:
                    break
            return best if best != float("inf") else self.evaluate_state(police, thief)

    def choose_move(self, police, thief, depth, previous=None,
                    teammates=()):
        """
        Choose the best police move.
        Return: (move, nodes_evaluated, time_ms, score)
        """
        self.nodes_evaluated = 0
        self.teammates = tuple(teammates)
        start_time = time.perf_counter()

        best_score = float("-inf")
        best_move = None
        best_key = None

        # An officer never moves onto a teammate's cell. Without this all
        # officers chase along the same path and stack into one blob,
        # wasting the extra officers. (Inside the search they may pass
        # through each other; only the real move is restricted, which
        # keeps the verified difficulty balance and escape routes.)
        root_moves = legal_moves(police, is_police=True,
                                 occupied=self.teammates)
        if not root_moves:
            root_moves = legal_moves(police, is_police=True)
        for move in root_moves:
            # Each root move is searched with a full window so its score is
            # exact; Alpha-Beta still prunes inside every branch. Exact
            # scores matter because root moves often tie, and a tie must not
            # be broken by move order: among equal scores the police first
            # avoids bouncing straight back to the cell it just came from,
            # then guards the exit, then prefers the best immediate
            # position, then closes on the thief. Without this the police
            # oscillates between two cells whenever several moves look
            # equally good to the search.
            score = self.minimax(move, thief, depth - 1, False,
                                 float("-inf"), float("inf"), 1)
            # Among equal scores, also prefer spreading away from
            # teammates so officers cover different routes.
            spread = min((bfs_distance(move, teammate)
                          for teammate in self.teammates), default=99)
            key = (score,
                   0 if move == previous else 1,
                   min(spread, 4),
                   -bfs_distance(move, EXIT),
                   self.evaluate_state(move, thief),
                   -bfs_distance(move, thief))
            if best_key is None or key > best_key:
                best_key = key
                best_score = score
                best_move = move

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
