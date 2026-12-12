"""Game rules: board, legal moves, winner check, and position score."""

from collections import deque
from typing import Iterable, List, Tuple, Union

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

Position = Tuple[int, int]
PolicePositions = Union[Position, List[Position]]


def inside_board(position: Position) -> bool:
    """Return whether a (row, column) position is on the board."""
    row, col = position
    return 0 <= row < ROWS and 0 <= col < COLS


def legal_moves(
    position: Position,
    is_police: bool,
    occupied: Iterable[Position] = (),
) -> List[Position]:
    """Return one-step moves, excluding blocked cells and occupied cells.

    Police also cannot enter the exit. ``occupied`` contains teammate
    positions, preventing officers from moving onto one another.
    """
    moves = []
    for dr, dc in DIRECTIONS:
        cell = (position[0] + dr, position[1] + dc)
        if not inside_board(cell):
            continue
        if cell in OBSTACLES or cell in occupied:
            continue
        if is_police and cell == EXIT:
            continue
        moves.append(cell)
    return moves


def winner(
    police: PolicePositions,
    thief: Position,
    turn: int,
) -> Union[str, None]:
    """Return the winner, or None while the game is still running.

    ``police`` may be one position or a list of officer positions.
    Capture takes priority if the thief and an officer share a cell.
    """
    officers = police if police and isinstance(police[0], (list, tuple)) \
        else [police]
    if thief in [tuple(officer) for officer in officers]:
        return "police"
    if thief == EXIT:
        return "thief"
    if turn > MAX_TURNS:
        return "police"
    return None


def bfs_distance(start: Position, target: Position) -> int:
    """Find shortest path length around obstacles using breadth-first search.

    Police paths cannot pass through the exit cell.
    """
    if start == target:
        return 0
    visited = {start}
    queue = deque([(start, 0)])
    while queue:
        (row, col), distance = queue.popleft()
        for dr, dc in DIRECTIONS:
            cell = (row + dr, col + dc)
            if not inside_board(cell):
                continue
            if cell in OBSTACLES or cell in visited:
                continue
            if cell == EXIT and target != EXIT:
                continue
            if cell == target:
                return distance + 1
            visited.add(cell)
            queue.append((cell, distance + 1))
    return 30  # blocked path: large value


def evaluate(police: Position, thief: Position) -> int:
    """Position score for the police. Higher = better for police:
    thief far from the exit, police close to the thief."""
    if police == thief:
        return 1000
    if thief == EXIT:
        return -1000
    return bfs_distance(thief, EXIT) * 12 - bfs_distance(police, thief) * 10
