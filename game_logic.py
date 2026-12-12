"""
AI Police vs. Thief - game ke rules (game logic).

Ye file sirf game ke rules rakhti hai:
- board ka size, obstacles, police / thief / exit ki starting positions
- legal moves (kahan ja sakte hain, kahan nahi)
- win / loss check
- evaluation function (AI ke liye position ka score)

UI is mein nahi hai. UI web par HTML/CSS/JavaScript mein banegi,
aur ye Python code Flask ke through us se connect hoga.
"""

from collections import deque

ROWS = 10
COLS = 10
MAX_TURNS = 40

POLICE_START = (1, 1)
THIEF_START = (8, 1)
EXIT = (1, 8)

OBSTACLES = {
    (2, 3), (3, 3), (4, 3),
    (5, 6), (6, 6), (7, 6),
    (4, 7), (4, 8),
    (7, 2), (7, 3),
    (2, 6), (8, 5),
    (5, 1), (5, 2),
}

DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # up, down, left, right


def inside_board(position):
    row, col = position
    return 0 <= row < ROWS and 0 <= col < COLS


def legal_moves(position, is_police):
    """Ek position se saari jaiz moves ki list deta hai."""
    moves = []
    for dr, dc in DIRECTIONS:
        new_position = (position[0] + dr, position[1] + dc)
        if not inside_board(new_position):
            continue
        if new_position in OBSTACLES:
            continue
        # Police exit par nahi ja sakti, warna wo exit block kar degi.
        if is_police and new_position == EXIT:
            continue
        moves.append(new_position)
    return moves


def winner(police, thief, turn):
    """
    Game khatam hua hai ya nahi, ye batata hai.
    Return: "police", "thief" ya None (game abhi chal raha hai).
    """
    if police == thief:
        return "police"          # police ne thief ko pakar liya
    if thief == EXIT:
        return "thief"           # thief exit tak pohanch gaya
    if turn > MAX_TURNS:
        return "police"          # turns khatam, thief bhaag nahi saka
    return None


def bfs_distance(start, target):
    """
    Obstacles ko dekh kar sab se chota rasta (BFS se).
    Sirf Manhattan distance deewaron ko ignore kar deta hai,
    is liye BFS zyada sahi score deta hai.
    """
    if start == target:
        return 0
    visited = {start}
    queue = deque([(start, 0)])
    while queue:
        position, distance = queue.popleft()
        for dr, dc in DIRECTIONS:
            new_position = (position[0] + dr, position[1] + dc)
            if not inside_board(new_position):
                continue
            if new_position in OBSTACLES or new_position in visited:
                continue
            # Police exit wale khane se guzar nahi sakti.
            if new_position == EXIT and target != EXIT:
                continue
            if new_position == target:
                return distance + 1
            visited.add(new_position)
            queue.append((new_position, distance + 1))
    return 30  # rasta band hai, bari value do


def evaluate(police, thief):
    """
    Position ka score police ke nazariye se.
    Zyada score = police ke liye acha, kam score = thief ke liye acha.

    Police thief ke qareeb hona chahti hai,
    aur thief ko exit se door rakhna chahti hai.
    """
    if police == thief:
        return 1000
    if thief == EXIT:
        return -1000
    distance_police_thief = bfs_distance(police, thief)
    distance_thief_exit = bfs_distance(thief, EXIT)
    return distance_thief_exit * 6 - distance_police_thief * 10
