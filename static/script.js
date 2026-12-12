// AI Police vs. Thief - web UI
// The thief move is sent to the Python Flask API.
// Python checks the rules and sends back the police AI move.

const board = document.getElementById("board");
const policePieces = [
  document.getElementById("police-1"),
  document.getElementById("police-2"),
  document.getElementById("police-3"),
];
const thiefPiece = document.getElementById("thief");
const statusText = document.getElementById("status");
const turnText = document.getElementById("turn");
const depthText = document.getElementById("depth");
const nodesText = document.getElementById("nodes");
const aiTimeText = document.getElementById("ai-time");
const comparisonText = document.getElementById("comparison");
const explanationText = document.getElementById("explanation");

let state = null;
let depth = 4;
let busy = false;

const DIRECTION_DELTAS = {
  up: [-1, 0],
  down: [1, 0],
  left: [0, -1],
  right: [0, 1],
};

function wait(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

function placePiece(piece, position) {
  const [row, col] = position;
  piece.style.transform = `translate(${col * 100}%, ${row * 100}%)`;
}

function placePolices() {
  // Every officer sits exactly in the centre of its square. Only when
  // two officers rarely share one cell are they offset slightly, so
  // both stay visible instead of hiding behind each other.
  const seen = {};
  policePieces.forEach((piece, index) => {
    if (index >= state.polices.length) return;
    const key = state.polices[index].join(",");
    const stackIndex = seen[key] || 0;
    seen[key] = stackIndex + 1;
    piece.style.marginLeft = stackIndex === 1 ? "7px" : stackIndex === 2 ? "-7px" : "";
    piece.style.marginTop = stackIndex > 0 ? "5px" : "";
    placePiece(piece, state.polices[index]);
  });
}

function drawBoard() {
  board.querySelectorAll(".cell").forEach((cell) => cell.remove());
  const obstacleSet = new Set(state.obstacles.map(([row, col]) => `${row},${col}`));

  for (let row = 0; row < state.rows; row += 1) {
    for (let col = 0; col < state.cols; col += 1) {
      const cell = document.createElement("div");
      cell.className = "cell";
      if ((row + col) % 2 === 1) cell.classList.add("dark");
      if (obstacleSet.has(`${row},${col}`)) cell.classList.add("obstacle");
      if (row === state.exit[0] && col === state.exit[1]) {
        cell.classList.add("exit");
        cell.textContent = "🚪";
      }
      board.appendChild(cell);
    }
  }

  // Pieces must stay above the cells. Only as many officers are shown
  // as the difficulty uses: Easy 1, Medium 2, Hard 3.
  policePieces.forEach((piece, index) => {
    board.appendChild(piece);
    piece.style.display = index < state.polices.length ? "" : "none";
  });
  placePolices();
  board.appendChild(thiefPiece);
  placePiece(thiefPiece, state.thief);
  document.getElementById("legend-police").textContent =
    `👮 Police AI x${state.polices.length}`;
}

function updatePanel(nodes = 0, aiTime = 0, comparison = null, explanation = null) {
  turnText.textContent = `${Math.min(state.turn, state.max_turns)} / ${state.max_turns}`;
  depthText.textContent = depth;
  nodesText.textContent = nodes;
  aiTimeText.textContent = `${aiTime} ms`;
  comparisonText.textContent = comparison
    ? `Minimax: ${comparison.minimax_nodes} nodes · Alpha-Beta: ` +
      `${comparison.alpha_beta_nodes} nodes · Saved: ` +
      `${comparison.nodes_saved_percent}% · Same move: ` +
      `${comparison.same_move ? "Yes" : "No"}`
    : explanation
      ? "No police move was needed on the final turn."
      : "Alpha-Beta comparison will appear after your first move.";
  explanationText.textContent = explanation ||
    "AI decision explanation will appear after your first move.";
}

function winnerMessage() {
  if (state.winner === "thief") return "🎉 The thief reached the exit. You win!";
  if (state.winner === "police") {
    const caught = state.polices.some(
      ([row, col]) => row === state.thief[0] && col === state.thief[1]);
    return caught
      ? "👮 The police caught the thief. Game over!"
      : "⏰ Time up! The thief could not escape in 40 turns.";
  }
  return "Guide the thief to the exit. Use the arrow keys or buttons.";
}

async function loadGame() {
  busy = true;
  statusText.textContent = "Loading game...";
  const response = await fetch(`/api/state?depth=${depth}`);
  state = await response.json();
  drawBoard();
  updatePanel();
  statusText.textContent = winnerMessage();
  busy = false;
}

async function moveThief(direction) {
  if (!state || busy || state.winner) return;
  busy = true;
  statusText.textContent = "Police AI is thinking...";

  try {
    const response = await fetch("/api/move", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        polices: state.polices,
        previous_polices: state.previous_polices ?? null,
        thief: state.thief,
        direction,
        depth,
        turn: state.turn,
      }),
    });
    const result = await response.json();

    if (!response.ok) {
      statusText.textContent = result.error || "That move is not allowed.";
      board.classList.remove("shake");
      void board.offsetWidth;
      board.classList.add("shake");
      return;
    }

    // Animate the thief first, then the police.
    const [dr, dc] = DIRECTION_DELTAS[direction];
    const thiefAfterMove = [state.thief[0] + dr, state.thief[1] + dc];
    placePiece(thiefPiece, thiefAfterMove);
    await wait(290);

    state = result;
    placePolices();
    placePiece(thiefPiece, state.thief);
    updatePanel(state.nodes, state.ai_time_ms, state.comparison, state.explanation);
    statusText.textContent = winnerMessage();
  } catch (error) {
    statusText.textContent = "Cannot reach the server. Is app.py running?";
  } finally {
    busy = false;
  }
}

document.querySelectorAll("[data-direction]").forEach((button) => {
  button.addEventListener("click", () => moveThief(button.dataset.direction));
});

document.querySelectorAll(".difficulty").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".difficulty").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    depth = Number(button.dataset.depth);
    // Difficulty also changes the number of officers and their starting
    // positions, so a new game starts at the new difficulty.
    loadGame();
  });
});

document.getElementById("restart").addEventListener("click", loadGame);

document.addEventListener("keydown", (event) => {
  const keyMap = {
    ArrowUp: "up",
    ArrowDown: "down",
    ArrowLeft: "left",
    ArrowRight: "right",
    w: "up",
    s: "down",
    a: "left",
    d: "right",
    W: "up",
    S: "down",
    A: "left",
    D: "right",
  };

  if (keyMap[event.key]) {
    event.preventDefault();
    moveThief(keyMap[event.key]);
  } else if (event.key === "r" || event.key === "R") {
    
loadGame();
  } else if (["1", "2", "3"].includes(event.key)) {
    const depths = [2, 4, 5];
    document.querySelector(`[data-depth="${depths[Number(event.key) - 1]}"]`).click();
  }
});

loadGame();
