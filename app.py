"""
AI Police vs. Thief - Flask API (the bridge between Python and the web UI).

The web UI (HTML/CSS/JavaScript) sends the thief move here.
This file checks the game rules, then gets the police move from the Minimax AI
and sends it back.

To run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000 in the browser.
"""

from flask import Flask, jsonify, render_template, request

from ai_agent import PoliceAI
from game_logic import (
    COLS,
    inside_board,
    EXIT,
    MAX_TURNS,
    OBSTACLES,
    POLICE_START,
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
ALLOWED_DEPTHS = {2, 4, 6}


def game_state(police, thief, turn, previous_police=None):
    """Convert the game state to JSON for the UI."""
    return {
        "rows": ROWS,
        "cols": COLS,
        "police": list(police),
        "thief": list(thief),
        "exit": list(EXIT),
        "obstacles": [list(position) for position in sorted(OBSTACLES)],
        "turn": turn,
        "max_turns": MAX_TURNS,
        "winner": winner(police, thief, turn),
        "previous_police": (list(previous_police)
                            if previous_police is not None else None),
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/state")
def state():
    """Starting state of a new game."""
    return jsonify(game_state(POLICE_START, THIEF_START, 1))


@app.route("/api/move", methods=["POST"])
def move():
    """
    Take one thief move, then send back the police AI move.

    The UI sends:
        {"police": [row, col], "thief": [row, col],
         "direction": "up/down/left/right", "depth": 2/4/6, "turn": 1}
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

    police = parse_position(data.get("police"))
    thief = parse_position(data.get("thief"))
    previous_police = data.get("previous_police")
    if previous_police is not None:
        previous_police = parse_position(previous_police)
        if previous_police is None or previous_police == EXIT:
            return jsonify({"error": "Invalid previous police position."}), 400
    direction = data.get("direction")
    depth = data.get("depth", 4)
    turn = data.get("turn", 1)

    if police is None or thief is None:
        return jsonify({"error": "Invalid police or thief position."}), 400
    if police == EXIT:
        return jsonify({"error": "The police cannot be on the exit cell."}), 400
    if direction not in DIRECTIONS:
        return jsonify({"error": "Invalid direction."}), 400
    if isinstance(depth, bool) or not isinstance(depth, int) \
            or depth not in ALLOWED_DEPTHS:
        return jsonify({"error": "Depth must be 2, 4, or 6."}), 400
    if isinstance(turn, bool) or not isinstance(turn, int) or turn < 1:
        return jsonify({"error": "Turn must be a positive whole number."}), 400
    if winner(police, thief, turn) is not None:
        return jsonify({"error": "The game is already over."}), 400

    # 1. Validate the thief move
    dr, dc = DIRECTIONS[direction]
    new_thief = (thief[0] + dr, thief[1] + dc)
    if new_thief not in legal_moves(thief, is_police=False):
        return jsonify({"error": "You cannot move there, a wall or obstacle is in the way."}), 400
    thief = new_thief

    result = game_state(police, thief, turn, previous_police)
    if result["winner"] is not None:
        result.update({"nodes": 0, "ai_time_ms": 0, "score": None})
        return jsonify(result)

    # 2. Compute the police AI move
    police_move, nodes, ai_time_ms, score = ai.choose_move(
        police, thief, depth, previous=previous_police)
    previous_police = police
    if police_move is not None:
        police = police_move

    # 3. Advance the turn and send back the new state
    turn += 1
    result = game_state(police, thief, turn, previous_police)
    result.update({"nodes": nodes, "ai_time_ms": ai_time_ms, "score": score})
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
