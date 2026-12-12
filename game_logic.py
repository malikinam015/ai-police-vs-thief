"""Game rules: board, legal moves, winner check, and position score."""

from collections import deque

ROWS = COLS = 10
MAX_TURNS = 40
POLICE_START = (1, 1)
THIEF_START = (8, 1)
EXIT = (1, 8)

# Difficulty = search depth -> officer starting positions.
# Easy: 1 officer, Medium: 2, Hard: 3 (diagonal guard).
DIFFICULTIES = {
    2: {"name": "Easy", "polices": [(1, 1)]},
    4: {"name": "Medium", "polices": [(1, 5), (8, 8)]},
    5: {"name": "Hard", "polices": [(1, 5), (5, 5), (8, 8)]},
}

OBSTACLES = {(2, 3), (3, 3), (4, 3), (5, 6), (6, 6), (7, 6), (4, 7),
             (4, 8), (7, 2), (7, 3), (2, 6), (8, 5), (5, 1), (5, 2)}
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # up, down, left, right


def inside_board(position):
    row, col = position
    return 0 <= row < ROWS and 0 <= col < COLS


def legal_moves(position, is_police, occupied=()):
    """All moves from a cell. Police cannot enter the exit or a
    teammate's cell (``occupied``), so officers never stack."""
    moves = []
    for dr, dc in DIRECTIONS:
        cell = (position[0] + dr, position[1] + dc)
        if inside_board(cell) and cell not in OBSTACLES \
                and cell not in occupied \
                and not (is_police and cell == EXIT):
            moves.append(cell)
    return moves


def winner(police, thief, turn):
    """Return "police", "thief", or None if the game is still running.
    ``police`` may be one position or a list of officer positions."""
    officers = police if police and isinstance(police[0], (list, tuple)) \
        else [police]
    if thief in [tuple(officer) for officer in officers]:
        return "police"   # caught
    if thief == EXIT:
        return "thief"    # escaped
    if turn > MAX_TURNS:
        return "police"   # time up
    return None


def bfs_distance(start, target):
    """Shortest path around obstacles (BFS). Police paths do not
    pass through the exit cell."""
    if start == target:
        return 0
    visited, queue = {start}, deque([(start, 0)])
    while queue:
        (row, col), distance = queue.popleft()
        for dr, dc in DIRECTIONS:
            cell = (row + dr, col + dc)
            if not inside_board(cell) or cell in OBSTACLES \
                    or cell in visited:
                continue
            if cell == EXIT and target != EXIT:
                continue
            if cell == target:
                return distance + 1
            visited.add(cell)
            queue.append((cell, distance + 1))
    return 30  # blocked path: large value


def evaluate(police, thief):
    """Position score for the police. Higher = better for police:
    thief far from the exit, police close to the thief."""
    if police == thief:
        return 1000
    if thief == EXIT:
        return -1000
    return bfs_distance(thief, EXIT) * 12 - bfs_distance(police, thief) * 10
