"""
AI Police vs. Thief - game rules (game logic).

This file contains only the game rules:
- board size, obstacles, and the starting positions of police, thief, and exit
- legal moves (where each player can and cannot move)
- win / loss check
- evaluation function (position score for the AI)

There is no UI in this file. The UI is built on the web with HTML/CSS/JavaScript,
and this Python code connects to it through Flask.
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
    """Return the list of all legal moves from a position."""
    moves = []
    for dr, dc in DIRECTIONS:
        new_position = (position[0] + dr, position[1] + dc)
        if not inside_board(new_position):
            continue
        if new_position in OBSTACLES:
            continue
        # The police cannot enter the exit cell, otherwise it would block the exit.
        if is_police and new_position == EXIT:
            continue
        moves.append(new_position)
    return moves


def winner(police, thief, turn):
    """
    Check whether the game has ended.
    Return: "police", "thief", or None (the game is still running).
    """
    if police == thief:
        return "police"          # the police caught the thief
    if thief == EXIT:
        return "thief"           # the thief reached the exit
    if turn > MAX_TURNS:
        return "police"          # turns are over, the thief could not escape
    return None


def bfs_distance(start, target):
    """
    Shortest path around the obstacles (using BFS).
    Plain Manhattan distance ignores walls,
    so BFS gives a more accurate score.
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
            # The police cannot pass through the exit cell.
            if new_position == EXIT and target != EXIT:
                continue
            if new_position == target:
                return distance + 1
            visited.add(new_position)
            queue.append((new_position, distance + 1))
    return 30  # path is blocked, return a large value


def evaluate(police, thief):
    """
    Score of a position from the police point of view.
    Higher score = good for the police, lower score = good for the thief.

    The police wants to stay close to the thief,
    and keep the thief away from the exit.
    """
    if police == thief:
        return 1000
    if thief == EXIT:
        return -1000
    distance_police_thief = bfs_distance(police, thief)
    distance_thief_exit = bfs_distance(thief, EXIT)
    # The exit distance is weighted higher so the police learns to
    # intercept the thief's route instead of only chasing from behind.
    # Testing showed this makes Hard (depth 6) stop a shortest-path
    # thief, while Easy and Medium still let that thief escape.
    return distance_thief_exit * 12 - distance_police_thief * 10
