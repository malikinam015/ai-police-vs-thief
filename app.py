"""
AI Police vs. Thief - Flask API (Python aur web UI ke darmiyan pul).

Web UI (HTML/CSS/JavaScript) thief ki move yahan bhejti hai.
Ye file game ke rules check karti hai, phir Minimax AI se police ki
move nikaal kar wapis bhej deti hai.

Chalane ke liye:
    pip install flask
    python app.py
Phir browser mein http://127.0.0.1:5000 kholo.
"""

from flask import Flask, jsonify, request

from ai_agent import PoliceAI
from game_logic import (
    COLS,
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


def game_state(police, thief, turn):
    """Game ki halat JSON mein badal kar UI ko bhejne ke liye."""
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
    }


@app.route("/")
def home():
    # Web UI Step 3 mein yahan aayegi, abhi sirf API tayyar hai.
    return "AI Police vs. Thief API chal rahi hai. UI Step 3 mein aayegi."


@app.route("/api/state")
def state():
    """Nayi game ki starting halat."""
    return jsonify(game_state(POLICE_START, THIEF_START, 1))


@app.route("/api/move", methods=["POST"])
def move():
    """
    Thief ki ek move lo, phir police ki AI move wapis bhejo.

    UI ye bhejti hai:
        {"police": [row, col], "thief": [row, col],
         "direction": "up/down/left/right", "depth": 2/4/6, "turn": 1}
    """
    data = request.get_json(force=True)
    police = tuple(data["police"])
    thief = tuple(data["thief"])
    direction = data["direction"]
    depth = int(data.get("depth", 4))
    turn = int(data.get("turn", 1))

    if direction not in DIRECTIONS:
        return jsonify({"error": "Ghalat direction hai."}), 400
    if depth not in ALLOWED_DEPTHS:
        return jsonify({"error": "Depth sirf 2, 4 ya 6 ho sakti hai."}), 400
    if winner(police, thief, turn) is not None:
        return jsonify({"error": "Game pehle hi khatam ho chuka hai."}), 400

    # 1. Thief ki move check karo
    dr, dc = DIRECTIONS[direction]
    new_thief = (thief[0] + dr, thief[1] + dc)
    if new_thief not in legal_moves(thief, is_police=False):
        return jsonify({"error": "Wahan nahi ja sakte, deewar ya obstacle hai."}), 400
    thief = new_thief

    result = game_state(police, thief, turn)
    if result["winner"] is not None:
        result.update({"nodes": 0, "ai_time_ms": 0, "score": None})
        return jsonify(result)

    # 2. Police ki AI move nikaalo
    police_move, nodes, ai_time_ms, score = ai.choose_move(police, thief, depth)
    if police_move is not None:
        police = police_move

    # 3. Turn aagay barhao aur nayi halat wapis bhejo
    turn += 1
    result = game_state(police, thief, turn)
    result.update({"nodes": nodes, "ai_time_ms": ai_time_ms, "score": score})
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
