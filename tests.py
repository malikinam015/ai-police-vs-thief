"""
Automated tests for AI Police vs. Thief.

Run with:
    python -m unittest tests -v
"""

import random
import unittest
from pathlib import Path

from ai_agent import PoliceAI
from game_logic import (
    COLS,
    DIFFICULTIES,
    EXIT,
    MAX_TURNS,
    OBSTACLES,
    POLICE_START,
    ROWS,
    THIEF_START,
    bfs_distance,
    evaluate,
    inside_board,
    legal_moves,
    winner,
)

ROOT = Path(__file__).parent


class GameLogicTests(unittest.TestCase):
    def test_board_constants_are_valid(self):
        self.assertEqual((ROWS, COLS, MAX_TURNS), (10, 10, 40))
        for position in [POLICE_START, THIEF_START, EXIT, *OBSTACLES]:
            self.assertTrue(inside_board(position), position)
        self.assertNotIn(POLICE_START, OBSTACLES)
        self.assertNotIn(THIEF_START, OBSTACLES)
        self.assertNotIn(EXIT, OBSTACLES)
        self.assertNotEqual(POLICE_START, THIEF_START)

    def test_inside_board_edges(self):
        for position in [(0, 0), (0, 9), (9, 0), (9, 9), (5, 5)]:
            self.assertTrue(inside_board(position), position)
        for position in [(-1, 0), (0, -1), (10, 0), (0, 10), (10, 10)]:
            self.assertFalse(inside_board(position), position)

    def test_legal_moves_never_leave_board_or_enter_obstacles(self):
        for row in range(ROWS):
            for col in range(COLS):
                if (row, col) in OBSTACLES:
                    continue
                for is_police in (True, False):
                    for move in legal_moves((row, col), is_police):
                        self.assertTrue(inside_board(move), move)
                        self.assertNotIn(move, OBSTACLES)
                        # Movement is one step in one direction only.
                        self.assertEqual(
                            abs(move[0] - row) + abs(move[1] - col), 1)

    def test_corners_have_two_moves(self):
        self.assertEqual(set(legal_moves((0, 0), True)), {(1, 0), (0, 1)})
        self.assertEqual(set(legal_moves((9, 9), False)), {(8, 9), (9, 8)})

    def test_police_cannot_enter_exit_but_thief_can(self):
        self.assertNotIn(EXIT, legal_moves((1, 7), is_police=True))
        self.assertIn(EXIT, legal_moves((1, 7), is_police=False))
        self.assertNotIn(EXIT, legal_moves((0, 8), is_police=True))
        self.assertIn(EXIT, legal_moves((2, 8), is_police=False))

    def test_winner_all_cases(self):
        self.assertEqual(winner((5, 5), (5, 5), 1), "police")       # capture
        self.assertEqual(winner((1, 1), EXIT, 1), "thief")          # escape
        self.assertIsNone(winner(POLICE_START, THIEF_START, 1))      # running
        self.assertIsNone(winner(POLICE_START, THIEF_START, MAX_TURNS))
        self.assertEqual(
            winner(POLICE_START, THIEF_START, MAX_TURNS + 1), "police")
        # Capture on the exit cell still counts as a police win.
        self.assertEqual(winner(EXIT, EXIT, 1), "police")

    def test_bfs_distance(self):
        self.assertEqual(bfs_distance((3, 3), (3, 3)), 0)
        self.assertEqual(bfs_distance(THIEF_START, EXIT), 14)
        self.assertEqual(bfs_distance(POLICE_START, THIEF_START), 9)
        # BFS must route around obstacles, so it is never below Manhattan.
        for start in [(0, 0), (9, 9), (5, 5), THIEF_START]:
            for target in [(0, 9), (9, 0), EXIT]:
                manhattan = abs(start[0] - target[0]) + abs(start[1] - target[1])
                self.assertGreaterEqual(bfs_distance(start, target), manhattan)

    def test_evaluate_terminal_and_direction(self):
        self.assertEqual(evaluate((5, 5), (5, 5)), 1000)
        self.assertEqual(evaluate((1, 1), EXIT), -1000)
        # Police closer to the thief must score higher.
        self.assertGreater(evaluate((8, 2), THIEF_START),
                           evaluate(POLICE_START, THIEF_START))
        # Thief closer to the exit must score lower.
        self.assertLess(evaluate(POLICE_START, (1, 7)),
                        evaluate(POLICE_START, THIEF_START))


class PoliceAITests(unittest.TestCase):
    def test_alpha_beta_matches_minimax_with_fewer_nodes(self):
        for depth in (2, 4, 6):
            plain = PoliceAI(use_pruning=False).choose_move(
                POLICE_START, THIEF_START, depth)
            pruned = PoliceAI(use_pruning=True).choose_move(
                POLICE_START, THIEF_START, depth)
            self.assertEqual(plain[0], pruned[0], f"depth {depth} move")
            self.assertEqual(plain[3], pruned[3], f"depth {depth} score")
            self.assertLessEqual(pruned[1], plain[1], f"depth {depth} nodes")
            self.assertGreater(pruned[1], 0)
            self.assertGreaterEqual(pruned[2], 0)

    def test_ai_move_is_always_legal(self):
        positions = [(0, 0), (0, 9), (9, 0), (9, 9), (1, 7), (5, 5), POLICE_START]
        for police in positions:
            for depth in (2, 4, 6):
                move, nodes, time_ms, score = PoliceAI().choose_move(
                    police, THIEF_START, depth)
                self.assertIn(move, legal_moves(police, is_police=True))
                self.assertNotEqual(move, EXIT)

    def test_ai_captures_when_adjacent(self):
        for depth in (2, 4, 6):
            move, *_ = PoliceAI().choose_move((5, 5), (5, 4), depth)
            self.assertEqual(move, (5, 4))

    def test_deeper_search_evaluates_more_nodes(self):
        nodes = [PoliceAI().choose_move(POLICE_START, THIEF_START, depth)[1]
                 for depth in (2, 4, 6)]
        self.assertLess(nodes[0], nodes[1])
        self.assertLess(nodes[1], nodes[2])

    def test_full_random_games_always_terminate_legally(self):
        for depth in (2, 4, 6):
            for seed in range(5):
                rng = random.Random(seed)
                police, thief, turn = POLICE_START, THIEF_START, 1
                while winner(police, thief, turn) is None:
                    thief = rng.choice(legal_moves(thief, is_police=False))
                    self.assertTrue(inside_board(thief))
                    self.assertNotIn(thief, OBSTACLES)
                    if winner(police, thief, turn) is not None:
                        break
                    police, *_ = PoliceAI().choose_move(police, thief, depth)
                    self.assertTrue(inside_board(police))
                    self.assertNotIn(police, OBSTACLES)
                    self.assertNotEqual(police, EXIT)
                    turn += 1
                    self.assertLessEqual(turn, MAX_TURNS + 1)
                self.assertIn(winner(police, thief, turn), ("police", "thief"))


    def test_difficulty_balance_against_shortest_path_thief(self):
        # Difficulty = officer count + depth. A shortest-path (greedy)
        # thief escapes on Easy (1 officer) but is caught on Medium
        # (2 officers) and Hard (3 officers).
        def play(depth):
            polices = list(DIFFICULTIES[depth]["polices"])
            previous = [None] * len(polices)
            thief, turn = THIEF_START, 1
            while winner(polices, thief, turn) is None:
                thief = min(legal_moves(thief, is_police=False),
                            key=lambda move: bfs_distance(move, EXIT))
                if winner(polices, thief, turn) is not None:
                    break
                for index in range(len(polices)):
                    teammates = [position for other, position
                                 in enumerate(polices) if other != index]
                    move, *_ = PoliceAI().choose_move(
                        polices[index], thief, depth,
                        previous=previous[index], teammates=teammates)
                    previous[index], polices[index] = polices[index], move
                    if polices[index] == thief:
                        break
                turn += 1
            return winner(polices, thief, turn)

        self.assertEqual(play(2), "thief")
        self.assertEqual(play(4), "police")
        self.assertEqual(play(5), "police")

    def test_escape_route_exists_on_medium_and_hard(self):
        # Solver-verified careful routes: Medium escapes through the
        # centre in 14 turns; Hard only along the left-edge bait route
        # in 20 turns. Replaying them must still escape.
        routes = {
            4: [(7, 1), (6, 1), (6, 2), (6, 3), (5, 3), (5, 4), (5, 5),
                (4, 5), (3, 5), (2, 5), (1, 5), (1, 6), (1, 7), (1, 8)],
            5: [(7, 1), (6, 1), (7, 1), (8, 1), (8, 0), (7, 0), (6, 0),
                (5, 0), (4, 0), (3, 0), (2, 0), (1, 0), (1, 1), (1, 2),
                (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8)],
        }
        for depth, route in routes.items():
            polices = list(DIFFICULTIES[depth]["polices"])
            previous = [None] * len(polices)
            result = None
            for turn, thief in enumerate(route, 1):
                result = winner(polices, thief, turn)
                if result is not None:
                    break
                for index in range(len(polices)):
                    teammates = [position for other, position
                                 in enumerate(polices) if other != index]
                    move, *_ = PoliceAI().choose_move(
                        polices[index], thief, depth,
                        previous=previous[index], teammates=teammates)
                    previous[index], polices[index] = polices[index], move
                    if polices[index] == thief:
                        break
                result = winner(polices, thief, turn)
                if result is not None:
                    break
            self.assertEqual(result, "thief", f"depth {depth} route")

    def test_police_keeps_chasing_when_escape_looks_unavoidable(self):
        # Regression test from a recorded game: with the thief beside the
        # exit, the police used to oscillate between (6, 7) and (5, 7)
        # because every move looked equally losing. It must keep moving
        # toward the thief instead of bouncing back to its previous cell.
        police = (6, 7)
        visited = [police]
        for thief in [(4, 9), (3, 9), (2, 9), (1, 9)]:
            police, *_ = PoliceAI().choose_move(police, thief, 6)
            visited.append(police)
        self.assertEqual(len(set(visited)), len(visited), visited)
        self.assertLess(bfs_distance(visited[-1], (1, 9)),
                        bfs_distance(visited[0], (1, 9)))


    def test_police_chases_instead_of_oscillating_near_exit(self):
        # Regression test from a second recorded game: guarding the exit
        # from (1, 7) while the thief moved between (1, 5) and (2, 5), all
        # root moves tied in the search and move order made the police
        # bounce between (1, 7) and (0, 7). It must chase left instead.
        move, *_ = PoliceAI().choose_move((1, 7), (2, 5), 6,
                                          previous=(0, 7))
        self.assertEqual(move, (1, 6))
        # And from there, a thief stepping up is captured on the next move.
        move, *_ = PoliceAI().choose_move((1, 6), (1, 5), 6)
        self.assertEqual(move, (1, 5))


    def test_officer_never_moves_onto_a_teammate(self):
        # Regression test from a recorded Hard game: all three officers
        # stacked into one blob and chased together. An officer's real
        # move must never land on a teammate's cell when another legal
        # move exists.
        for police, teammates, thief in [
                ((0, 4), [(0, 5), (1, 5)], (0, 2)),
                ((5, 5), [(5, 4), (4, 5)], (8, 1)),
                ((1, 5), [(1, 6), (2, 5)], (1, 2))]:
            move, *_ = PoliceAI().choose_move(
                police, thief, 5, teammates=teammates)
            self.assertNotIn(move, teammates)


class FlaskAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app import app
        cls.client = app.test_client()

    def move(self, **overrides):
        payload = {
            "polices": [list(position)
                        for position in DIFFICULTIES[4]["polices"]],
            "thief": list(THIEF_START),
            "direction": "right",
            "depth": 4,
            "turn": 1,
        }
        payload.update(overrides)
        return self.client.post("/api/move", json=payload)

    def test_home_page_and_static_files(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"AI Police vs. Thief", home.data)
        for url in ("/static/style.css", "/static/script.js"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            response.close()

    def test_initial_state(self):
        state = self.client.get("/api/state").get_json()
        self.assertEqual(state["polices"],
                         [list(position)
                          for position in DIFFICULTIES[4]["polices"]])
        self.assertEqual(state["police_count"], 2)
        # Each difficulty starts with its own officer count and positions.
        for depth, count in ((2, 1), (4, 2), (5, 3)):
            state = self.client.get(
                f"/api/state?depth={depth}").get_json()
            self.assertEqual(state["police_count"], count)
            self.assertEqual(
                state["polices"],
                [list(position)
                 for position in DIFFICULTIES[depth]["polices"]])
        self.assertEqual(state["thief"], list(THIEF_START))
        self.assertEqual(state["exit"], list(EXIT))
        self.assertEqual(state["turn"], 1)
        self.assertEqual(state["max_turns"], MAX_TURNS)
        self.assertIsNone(state["winner"])
        self.assertEqual(len(state["obstacles"]), len(OBSTACLES))

    def test_valid_move_advances_turn_and_reports_ai_stats(self):
        for depth in (2, 4, 5):
            response = self.move(
                depth=depth,
                polices=[list(position)
                         for position in DIFFICULTIES[depth]["polices"]])
            self.assertEqual(response.status_code, 200)
            data = response.get_json()
            self.assertEqual(data["thief"], [8, 2])
            self.assertEqual(data["turn"], 2)
            self.assertGreater(data["nodes"], 0)
            self.assertGreaterEqual(data["ai_time_ms"], 0)
            self.assertEqual(len(data["polices"]),
                             len(DIFFICULTIES[depth]["polices"]))
            for position in data["polices"]:
                self.assertTrue(inside_board(tuple(position)))
                self.assertNotIn(tuple(position), OBSTACLES)
                self.assertNotEqual(tuple(position), EXIT)

    def test_illegal_thief_moves_are_rejected(self):
        # Into an obstacle.
        self.assertEqual(self.move(thief=[2, 2]).status_code, 400)
        # Off the board in every direction.
        self.assertEqual(self.move(thief=[0, 5], direction="up").status_code, 400)
        self.assertEqual(self.move(thief=[9, 5], direction="down").status_code, 400)
        self.assertEqual(self.move(thief=[5, 0], direction="left").status_code, 400)
        self.assertEqual(self.move(thief=[5, 9], direction="right").status_code, 400)

    def test_invalid_requests_are_rejected_with_400_not_500(self):
        bad_payloads = [
            {},                                            # everything missing
            {"polices": [[1, 1]]},                            # fields missing
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1]},           # direction missing
            {"polices": "x", "thief": [8, 1], "direction": "up"},
            {"polices": [[1]], "thief": [8, 1], "direction": "up"},
            {"polices": [[1, 1, 1]], "thief": [8, 1], "direction": "up"},
            {"polices": [[99, 1]], "thief": [8, 1], "direction": "up"},
            {"polices": [[1, 5], [8, 8]], "thief": [-1, 1], "direction": "up"},
            {"polices": [[2, 3], [8, 8]], "thief": [8, 1], "direction": "up"},   # obstacle
            {"polices": [[1, 5], [8, 8]], "thief": [2, 3], "direction": "up"},   # obstacle
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "jump"},
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "up", "depth": 3},
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "up", "depth": "x"},
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "up", "turn": 0},
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "up", "turn": -5},
            {"polices": [[1, 5], [8, 8]], "thief": [8, 1], "direction": "up", "turn": "x"},
        ]
        for payload in bad_payloads:
            response = self.client.post("/api/move", json=payload)
            self.assertEqual(response.status_code, 400, payload)
            self.assertIn("error", response.get_json())

    def test_malformed_json_is_rejected(self):
        response = self.client.post(
            "/api/move", data="not json", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_escape_capture_and_turn_limit_endings(self):
        # Thief steps onto the exit and wins immediately.
        data = self.move(thief=[1, 7], direction="right").get_json()
        self.assertEqual(data["winner"], "thief")
        # Thief steps onto the police and loses immediately.
        data = self.move(polices=[[8, 2], [8, 8]], direction="right").get_json()
        self.assertEqual(data["winner"], "police")
        # Police captures on its move.
        data = self.move(polices=[[8, 3], [8, 8]], direction="right").get_json()
        self.assertIn(data["thief"], data["polices"])
        self.assertEqual(data["winner"], "police")
        # Turn limit: after turn 40 the police wins.
        data = self.move(turn=MAX_TURNS).get_json()
        self.assertEqual(data["winner"], "police")

    def test_no_moves_after_game_over(self):
        self.assertEqual(self.move(turn=MAX_TURNS + 1).status_code, 400)
        self.assertEqual(
            self.move(polices=[[5, 5], [8, 8]], thief=[5, 5]).status_code, 400)
        self.assertEqual(self.move(thief=list(EXIT)).status_code, 400)


    def test_stacked_officers_do_not_freeze_the_game(self):
        # Regression test from a recorded game: two officers ended up on
        # the same cell and every later move was rejected, so the thief
        # could not move and the board only shook.
        response = self.move(
            polices=[[0, 5], [0, 5], [0, 5]], thief=[0, 4],
            direction="left", depth=5, turn=10,
            previous_polices=[[1, 5], [0, 6], [1, 5]])
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["thief"], [0, 3])
        self.assertEqual(data["turn"], 11)



    def test_move_reports_alpha_beta_comparison(self):
        # Live comparison for the viva: plain Minimax and Alpha-Beta run
        # from the same position; pruning checks no more nodes and
        # still chooses the same officer moves.
        for depth, polices in [(2, [[1, 1]]), (4, [[1, 5], [8, 8]]),
                               (5, [[1, 5], [5, 5], [8, 8]])]:
            data = self.client.post("/api/move", json={
                "polices": polices, "thief": [8, 1], "direction": "up",
                "depth": depth, "turn": 1}).get_json()
            comparison = data["comparison"]
            self.assertEqual(comparison["alpha_beta_nodes"], data["nodes"])
            self.assertLessEqual(comparison["alpha_beta_nodes"],
                                 comparison["minimax_nodes"])
            self.assertTrue(comparison["same_move"])
            self.assertGreaterEqual(comparison["nodes_saved_percent"], 0)


    def test_move_reports_ai_decision_explanation(self):
        data = self.client.post("/api/move", json={
            "polices": [[1, 5], [8, 8]], "thief": [8, 1],
            "direction": "up", "depth": 4, "turn": 1}).get_json()
        self.assertIn("highest Minimax score", data["explanation"])
        self.assertIn(str(data["score"]), data["explanation"])
        self.assertIn("steps from the thief", data["explanation"])
        self.assertIn("steps from the exit", data["explanation"])



class FrontendFileTests(unittest.TestCase):
    def test_every_id_used_by_script_exists_in_html(self):
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script.js").read_text(encoding="utf-8")
        for element_id in ["board", "police-1", "police-2", "police-3",
                           "thief", "status", "turn",
                           "depth", "nodes", "ai-time", "restart", "theme-toggle"]:
            self.assertIn(f'id="{element_id}"', html)
            self.assertIn(element_id, script + html)

    def test_difficulty_depths_and_controls_exist(self):
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        for depth in ("2", "4", "5"):
            self.assertIn(f'data-depth="{depth}"', html)
        for label in ("1 Police", "2 Police", "3 Police"):
            self.assertIn(label, html)
        self.assertIn('id="restart"', html)
        self.assertIn("Keyboard: Arrow keys or WASD", html)

    def test_theme_and_responsive_rules_exist(self):
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
        self.assertIn('data-theme="dark"', html)
        self.assertIn('html[data-theme="light"]', css)
        self.assertIn("100dvh", css)          # equal-height, no-scroll layout
        self.assertIn("cqw", css)             # entities scale inside squares
        self.assertIn("justify-content: space-between", css)
        self.assertIn("flex-wrap: nowrap", css)  # legend stays on one line
        # Officers must sit in the centre of their squares: no permanent
        # margin offset on the second/third officer pieces.
        self.assertNotIn("#police-2 { margin", css)
        self.assertNotIn("#police-3 { margin", css)
        script = (ROOT / "static" / "script.js").read_text(encoding="utf-8")
        self.assertIn("Time up!", script)  # turn-limit message, not "caught"
        self.assertIn("@media (max-width: 880px)", css)

    def test_no_roman_urdu_in_code_or_interface(self):
        roman_words = ["ke liye", "nahi", "karo", "chahiye", "wapis",
                       "ghalat", "taake", "is liye", "dono sections"]
        for path in [ROOT / "game_logic.py", ROOT / "ai_agent.py", ROOT / "app.py",
                     ROOT / "templates" / "index.html",
                     ROOT / "static" / "style.css", ROOT / "static" / "script.js"]:
            text = path.read_text(encoding="utf-8").lower()
            for word in roman_words:
                self.assertNotIn(word, text, f"{word} found in {path.name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
