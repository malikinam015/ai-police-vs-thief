"""Flask API: bridge between the web UI and the Python AI.

UI sends the thief move; this file checks the rules, gets each
officer's Minimax move, and sends the new state back.
Run: python app.py, then open http://127.0.0.1:5000
"""

from flask import Flask, jsonify, render_template, request

from ai_agent import PoliceAI
from game_logic import (
    COLS,
    DIFFICULTIES,
    EXIT,
    MAX_TURNS,
    OBSTACLES,
    ROWS,
    THIEF_START,
    bfs_distance,
    inside_board,
    legal_moves,
    winner,
)

app = Flask(__name__)
DIRECTION_DELTAS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}


def bad_request(message):
    return jsonify({"error": message}), 400


def game_state(police_positions, thief, turn, previous_positions=None, depth=4):
    """Game state as JSON for the UI."""
    return {
        "rows": ROWS,
        "cols": COLS,
        "polices": [list(position) for position in police_positions],
        "police_count": len(police_positions),
        "thief": list(thief),
        "exit": list(EXIT),
        "obstacles": [list(p) for p in sorted(OBSTACLES)],
        "turn": turn,
        "max_turns": MAX_TURNS,
        "depth": depth,
        "winner": winner(police_positions, thief, turn),
        "previous_polices": (
            [list(position) if position is not None else None
             for position in previous_positions]
            if previous_positions is not None
            else None
        ),
    }


def parse_position(value):
    """Valid (row, col) tuple, or None for invalid input."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    row, col = value
    if type(row) is not int or type(col) is not int:
        return None
    position = (row, col)
    if not inside_board(position) or position in OBSTACLES:
        return None
    return position


def parse_police_positions(value, allow_none=False):
    """Parse officer positions, preserving None values when requested.

    Officers may share a cell, so overlapping positions remain valid.
    """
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


def move_officers(police_positions, thief, depth, previous_positions,
                  use_pruning):
    """Move every officer once and return moves, nodes, time, and score."""
    police_positions = list(police_positions)
    total_nodes = total_time = 0
    score = None
    agent = PoliceAI(use_pruning=use_pruning)
    for index in range(len(police_positions)):
        teammates = [
            position
            for other, position in enumerate(police_positions)
            if other != index
        ]
        move, nodes, time_ms, score = agent.choose_move(
            police_positions[index],
            thief,
            depth,
            previous=previous_positions[index],
            teammates=teammates,
        )
        total_nodes, total_time = total_nodes + nodes, total_time + time_ms
        if move is not None:
            police_positions[index] = move
        if police_positions[index] == thief:
            break
    return police_positions, total_nodes, total_time, score


def explain_move(police_positions, thief, score, depth):
    """One-line reason for the police move, for the UI and viva."""
    if thief in police_positions:
        return ("Police captured the thief: this move reached the "
                "thief's cell, the highest possible Minimax score.")
    nearest = min(
        bfs_distance(police, thief) for police in police_positions
    )
    exit_distance = bfs_distance(thief, EXIT)
    return (f"Police chose the highest Minimax score ({score}) at "
            f"depth {depth}: nearest officer is {nearest} steps from "
            f"the thief, and the thief is {exit_distance} steps "
            f"from the exit.")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/state")
def state():
    """Starting state for the requested difficulty depth."""
    depth = request.args.get("depth", default=4, type=int)
    if depth not in DIFFICULTIES:
        return bad_request("Depth must be 2, 4, or 5.")
    police_positions = DIFFICULTIES[depth]["polices"]
    previous_positions = [None] * len(police_positions)
    return jsonify(game_state(
        police_positions, THIEF_START, 1, previous_positions, depth
    ))


@app.route("/api/move", methods=["POST"])
def move():
    """One thief move in, every officer's AI move back."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request("Request body must be a JSON object.")

    police_positions = parse_police_positions(data.get("polices"))
    thief = parse_position(data.get("thief"))
    previous_positions = data.get("previous_polices")
    if previous_positions is not None:
        previous_positions = parse_police_positions(
            previous_positions, allow_none=True
        )
        if previous_positions is None:
            return bad_request("Invalid previous police positions.")
    direction = data.get("direction")
    depth = data.get("depth", 4)
    turn = data.get("turn", 1)

    if police_positions is None or thief is None:
        return bad_request("Invalid police or thief position.")
    if direction not in DIRECTION_DELTAS:
        return bad_request("Invalid direction.")
    if type(depth) is not int or depth not in DIFFICULTIES:
        return bad_request("Depth must be 2, 4, or 5.")
    if len(police_positions) != len(DIFFICULTIES[depth]["polices"]):
        return bad_request("Police count does not match the difficulty.")
    if (previous_positions is not None
            and len(previous_positions) != len(police_positions)):
        return bad_request("Invalid previous police positions.")
    if type(turn) is not int or turn < 1:
        return bad_request("Turn must be a positive whole number.")
    if winner(police_positions, thief, turn) is not None:
        return bad_request("The game is already over.")

    # 1. Thief move
    dr, dc = DIRECTION_DELTAS[direction]
    new_thief = (thief[0] + dr, thief[1] + dc)
    if new_thief not in legal_moves(thief, is_police=False):
        return bad_request(
            "You cannot move there, a wall or obstacle is in the way."
        )
    thief = new_thief
    if previous_positions is None:
        previous_positions = [None] * len(police_positions)

    result = game_state(
        police_positions, thief, turn, previous_positions, depth
    )
    if result["winner"] is not None:
        if thief in police_positions:
            explanation = ("The thief moved onto a police officer's "
                           "cell, so the police captured the thief "
                           "without needing another move.")
        elif thief == EXIT:
            explanation = "The thief reached the exit and escaped."
        else:
            explanation = "Time up: the thief could not escape in 40 turns."
        result.update({"nodes": 0, "ai_time_ms": 0, "score": None,
                       "comparison": None, "explanation": explanation})
        return jsonify(result)

    # 2. Officers move with Alpha-Beta. Plain Minimax is also run from
    # the same position only to compare nodes: pruning must check
    # fewer nodes and still choose the same moves.
    new_previous = list(police_positions)
    police_positions, total_nodes, total_time, score = move_officers(
        police_positions, thief, depth, previous_positions, use_pruning=True
    )
    plain_police_positions, plain_nodes, _, _ = move_officers(
        new_previous, thief, depth, previous_positions, use_pruning=False
    )
    saved = round(100 * (plain_nodes - total_nodes) / plain_nodes) \
        if plain_nodes else 0
    comparison = {"minimax_nodes": plain_nodes,
                  "alpha_beta_nodes": total_nodes,
                  "nodes_saved_percent": saved,
                  "same_move": plain_police_positions == police_positions}

    # 3. Next turn
    result = game_state(
        police_positions, thief, turn + 1, new_previous, depth
    )
    result.update({"nodes": total_nodes,
                   "ai_time_ms": round(total_time, 2), "score": score,
                   "comparison": comparison,
                   "explanation": explain_move(
                       police_positions, thief, score, depth
                   )})
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
