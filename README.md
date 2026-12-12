# AI Police vs. Thief Game

A turn-based grid game built for the AI Lab project. The player controls the
thief and must reach the exit, while the police is controlled by a
**Minimax algorithm with Alpha-Beta Pruning** written in Python. The user
interface is an animated, responsive web page built with HTML, CSS, and
JavaScript, connected to the Python algorithm through a Flask API.

## How to Play

- Move the thief with the arrow keys, WASD, or the on-screen buttons.
- Reach the exit (🚪) before the police catches you.
- You have 40 turns. If the turns run out, the police wins.
- Press **R** or the Restart button to start a new game.
- Difficulty changes the number of police officers, their starting
  positions, and the AI search depth: Easy = 1 officer at depth 2,
  Medium = 2 officers at depth 4, Hard = 3 officers at depth 5.
  Clicking a difficulty starts a new game at that level. Simulation
  verified the balance: a shortest-path thief escapes on Easy but is
  caught on Medium and Hard, while a careful escape route still exists
  on every level (on Hard it is the narrow bait route along the left
  edge, so one wrong move gets the thief caught).
- The side panel shows the turn, search depth, nodes evaluated, and the
  time the AI took to decide its move.
- Dark and light mode can be switched from the side panel.

## How to Run

Install the only dependency:

```
pip install -r requirements.txt
```

Start the server:

```
python app.py
```

Then open the game in the browser:

```
http://127.0.0.1:5000
```

## Project Structure

| File | Purpose |
| --- | --- |
| `game_logic.py` | Board, obstacles, legal moves, win checks, BFS distance, evaluation function |
| `ai_agent.py` | Police AI: Minimax with Alpha-Beta Pruning |
| `app.py` | Flask API connecting the web UI to the Python algorithm |
| `templates/index.html` | Game page structure |
| `static/style.css` | Responsive design, animation, dark/light themes |
| `static/script.js` | Board rendering, controls, API calls, piece animation |
| `tests.py` | Automated tests for the logic, AI, API, and frontend files |

## Algorithm

The police is the **maximizer** and the thief is the **minimizer** in a
Minimax search tree. Each node is a possible future board position. The
evaluation function scores a position using BFS distances around the
obstacles:

```
score = (thief-to-exit distance x 12) - (police-to-thief distance x 10)
```

Capture scores +1000 and escape scores -1000. Alpha-Beta Pruning cuts off
branches that cannot change the decision, so the AI evaluates far fewer
nodes and decides faster while still choosing the same best move.

Example from the starting position:

| Depth | Algorithm | Nodes Evaluated |
| --- | --- | --- |
| 2 | Minimax | 20 |
| 2 | Alpha-Beta | 20 |
| 4 | Minimax | 244 |
| 4 | Alpha-Beta | 182 |
| 6 | Minimax | 2494 |
| 6 | Alpha-Beta | 1196 |

Run `python ai_agent.py` to reproduce this comparison. The game UI also
shows a live comparison after every move: plain Minimax nodes, Alpha-Beta
nodes, the percentage of nodes saved by pruning, and whether both chose
the same move. A one-line AI decision explanation also appears after
every move, stating the chosen Minimax score, the nearest officer's
distance to the thief, and the thief's distance to the exit.

## Tests

```
python -m unittest tests -v
```

The test suite covers board edges, obstacles, exit rules, win/loss cases,
BFS distances, Minimax versus Alpha-Beta equivalence, AI legality from
every free cell, full simulated games, difficulty balance, Flask API
validation and error handling, and frontend file consistency.

## Authors

- Inam Ullah Khan (FA25-BAI-027)
- Jibbran Khan (FA25-BAI-051)

Submitted to Sir Salah ud Din, COMSATS University Islamabad.
