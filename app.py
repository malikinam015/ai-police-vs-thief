"""
AI Police vs. Thief - Flask API (the bridge between Python and the web UI).

The web UI (HTML/CSS/JavaScript) sends the thief move here.
This file checks the game rules, then gets the police moves from the
Minimax AI and sends them back.

Difficulty sets both the search depth and the number of police officers:
Easy = 1 officer at depth 2, Medium = 2 officers at depth 4,
Hard = 3 officers at depth 5. Each officer moves once per turn, in order,
and knows where its teammates are.

To run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000 in the browser.
"""

from flask import Flask, jsonify, render_template, request

from ai_agent import PoliceAI
from game_logic import (
    COLS,
    DIFFICULTIES,
    inside_board,
    EXIT,
    MAX_TURNS,
    OBSTACLES,
    ROWS,
    THIEF_START,
    legal_moves,
    winner,
)

app = Flask(__name__)
ai = PoliceAI(use_pruning=True)

DIRECTIONS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}
ALLOWED_DEPTHS = set(DIFFICULTIES)


def game_state(polices, thief, turn, previous_polices=None, depth=4):
    """Convert the game state to JSON for the UI."""
    return {
        "rows": ROWS,
        "cols": COLS,
        "polices": [list(position) for position in polices],
        "police_count": len(polices),
        "thief": list(thief),
        "exit": list(EXIT),
        "obstacles": [list(position) for position in sorted(OBSTACLES)],
        "turn": turn,
        "max_turns": MAX_TURNS,
        "depth": depth,
        "winner": winner(polices, thief, turn),
        "previous_polices": (
            [list(position) if position is not None else None
             for position in previous_polices]
            if previous_polices is not None else None),
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/state")
def state():
    """Starting state of a new game at the requested difficulty depth."""
    depth = request.args.get("depth", default=4, type=int)
    if depth not in ALLOWED_DEPTHS:
        return jsonify({"error": "Depth must be 2, 4, or 5."}), 400
    polices = DIFFICULTIES[depth]["polices"]
    return jsonify(game_state(polices, THIEF_START, 1,
                              previous_polices=[None] * len(polices),
                              depth=depth))


@app.route("/api/move", methods=["POST"])
def move():
    """
    Take one thief move, then send back every police officer's AI move.

    The UI sends:
        {"polices": [[row, col], ...], "thief": [row, col],
         "direction": "up/down/left/right", "depth": 2/4/5, "turn": 1,
         "previous_polices": [[row, col], ...]}
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    def parse_position(value):
        """Return a valid (row, col) tuple, or None for invalid input."""
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            return None
        row, col = value
        if isinstance(row, bool) or isinstance(col, bool):
            return None
        if not isinstance(row, int) or not isinstance(col, int):
            return None
        position = (row, col)
        if not inside_board(position) or position in OBSTACLES:
            return None
        return position

    def parse_positions(value, allow_none=False):
        """Return a list of positions, or None for invalid input."""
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

    polices = parse_positions(data.get("polices"))
    thief = parse_position(data.get("thief"))
    previous_polices = data.get("previous_polices")
    if previous_polices is not None:
        previous_polices = parse_positions(previous_polices, allow_none=True)
        if previous_polices is None:
            return jsonify({"error": "Invalid previous police positions."}), 400
    direction = data.get("direction")
    depth = data.get("depth", 4)
    turn = data.get("turn", 1)

    if polices is None or thief is None:
        return jsonify({"error": "Invalid police or thief position."}), 400
    # Officers may share a cell: the AI itself can move two officers onto
    # the same square, and the game must keep running from that state.
    # (Rejecting it here once froze the game with a shake on every move.)
    if direction not in DIRECTIONS:
        return jsonify({"error": "Invalid direction."}), 400
    if isinstance(depth, bool) or not isinstance(depth, int) \
            or depth not in ALLOWED_DEPTHS:
        return jsonify({"error": "Depth must be 2, 4, or 5."}), 400
    if len(polices) != len(DIFFICULTIES[depth]["polices"]):
        return jsonify({"error": "Police count does not match the difficulty."}), 400
    if previous_polices is not None and len(previous_polices) != len(polices):
        return jsonify({"error": "Invalid previous police positions."}), 400
    if isinstance(turn, bool) or not isinstance(turn, int) or turn < 1:
        return jsonify({"error": "Turn must be a positive whole number."}), 400
    if winner(polices, thief, turn) is not None:
        return jsonify({"error": "The game is already over."}), 400

    # 1. Validate the thief move
    dr, dc = DIRECTIONS[direction]
    new_thief = (thief[0] + dr, thief[1] + dc)
    if new_thief not in legal_moves(thief, is_police=False):
        return jsonify({"error": "You cannot move there, a wall or obstacle is in the way."}), 400
    thief = new_thief

    if previous_polices is None:
        previous_polices = [None] * len(polices)

    result = game_state(polices, thief, turn, previous_polices, depth)
    if result["winner"] is not None:
        result.update({"nodes": 0, "ai_time_ms": 0, "score": None})
        return jsonify(result)

    # 2. Move every police officer once, in order. Any officer landing
    # on the thief captures him.
    total_nodes = 0
    total_time_ms = 0
    score = None
    new_previous = list(polices)
    for index in range(len(polices)):
        teammates = [position for other, position in enumerate(polices)
                     if other != index]
        police_move, nodes, ai_time_ms, score = ai.choose_move(
            polices[index], thief, depth,
            previous=previous_polices[index], teammates=teammates)
        total_nodes += nodes
        total_time_ms += ai_time_ms
        if police_move is not None:
            polices[index] = police_move
        if polices[index] == thief:
            break  # caught; later officers do not need to move

    # 3. Advance the turn and send back the new state
    turn += 1
    result = game_state(polices, thief, turn, new_previous, depth)
    result.update({"nodes": total_nodes,
                   "ai_time_ms": round(total_time_ms, 2),
                   "score": score})
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
