"""Flask API: bridge between the web UI and the Python AI.

UI sends the thief move; this file checks the rules, gets each
officer's Minimax move, and sends the new state back.
Run: python app.py, then open http://127.0.0.1:5000
"""

from flask import Flask, jsonify, render_template, request

from ai_agent import PoliceAI
from game_logic import (COLS, DIFFICULTIES, EXIT, MAX_TURNS, OBSTACLES,
                        ROWS, THIEF_START, inside_board, legal_moves, winner)

app = Flask(__name__)
ai = PoliceAI(use_pruning=True)
DIRECTIONS = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}


def error(message):
    return jsonify({"error": message}), 400


def game_state(polices, thief, turn, previous_polices=None, depth=4):
    """Game state as JSON for the UI."""
    return {
        "rows": ROWS, "cols": COLS,
        "polices": [list(p) for p in polices], "police_count": len(polices),
        "thief": list(thief), "exit": list(EXIT),
        "obstacles": [list(p) for p in sorted(OBSTACLES)],
        "turn": turn, "max_turns": MAX_TURNS, "depth": depth,
        "winner": winner(polices, thief, turn),
        "previous_polices": (
            [list(p) if p is not None else None for p in previous_polices]
            if previous_polices is not None else None),
    }


def parse_position(value):
    """Valid (row, col) tuple, or None for invalid input."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    row, col = value
    if type(row) is not int or type(col) is not int:
        return None
    position = (row, col)
    return position if inside_board(position) \
        and position not in OBSTACLES else None


def parse_positions(value, allow_none=False):
    """List of officer positions, or None for invalid input.
    Officers may share a cell; the game must keep running then."""
    if not isinstance(value, list) or not value:
        return None
    positions = []
    for item in value:
        if item is None and allow_none:
            positions.append(None)
            continue
        position = parse_position(item)
        if position is None or position == EXIT:
            return None
        positions.append(position)
    return positions


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/state")
def state():
    """Starting state for the requested difficulty depth."""
    depth = request.args.get("depth", default=4, type=int)
    if depth not in DIFFICULTIES:
        return error("Depth must be 2, 4, or 5.")
    polices = DIFFICULTIES[depth]["polices"]
    return jsonify(game_state(polices, THIEF_START, 1,
                              [None] * len(polices), depth))


@app.route("/api/move", methods=["POST"])
def move():
    """One thief move in, every officer's AI move back."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Request body must be a JSON object.")

    polices = parse_positions(data.get("polices"))
    thief = parse_position(data.get("thief"))
    previous = data.get("previous_polices")
    if previous is not None:
        previous = parse_positions(previous, allow_none=True)
        if previous is None:
            return error("Invalid previous police positions.")
    direction, depth, turn = data.get("direction"), data.get("depth", 4), \
        data.get("turn", 1)

    if polices is None or thief is None:
        return error("Invalid police or thief position.")
    if direction not in DIRECTIONS:
        return error("Invalid direction.")
    if type(depth) is not int or depth not in DIFFICULTIES:
        return error("Depth must be 2, 4, or 5.")
    if len(polices) != len(DIFFICULTIES[depth]["polices"]):
        return error("Police count does not match the difficulty.")
    if previous is not None and len(previous) != len(polices):
        return error("Invalid previous police positions.")
    if type(turn) is not int or turn < 1:
        return error("Turn must be a positive whole number.")
    if winner(polices, thief, turn) is not None:
        return error("The game is already over.")

    # 1. Thief move
    dr, dc = DIRECTIONS[direction]
    new_thief = (thief[0] + dr, thief[1] + dc)
    if new_thief not in legal_moves(thief, is_police=False):
        return error("You cannot move there, a wall or obstacle is in the way.")
    thief = new_thief
    previous = previous or [None] * len(polices)

    result = game_state(polices, thief, turn, previous, depth)
    if result["winner"] is not None:
        result.update({"nodes": 0, "ai_time_ms": 0, "score": None})
        return jsonify(result)

    # 2. Each officer moves once, in order
    total_nodes = total_time = 0
    score, new_previous = None, list(polices)
    for index in range(len(polices)):
        teammates = [p for other, p in enumerate(polices) if other != index]
        police_move, nodes, time_ms, score = ai.choose_move(
            polices[index], thief, depth,
            previous=previous[index], teammates=teammates)
        total_nodes, total_time = total_nodes + nodes, total_time + time_ms
        if police_move is not None:
            polices[index] = police_move
        if polices[index] == thief:
            break  # caught

    # 3. Next turn
    result = game_state(polices, thief, turn + 1, new_previous, depth)
    result.update({"nodes": total_nodes,
                   "ai_time_ms": round(total_time, 2), "score": score})
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
