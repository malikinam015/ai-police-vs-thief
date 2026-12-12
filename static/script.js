// AI Police vs. Thief - web UI
// Thief ki move Python Flask API ko bheji jati hai.
// Python rules check kar ke police AI ki move wapis bhejta hai.

const board = document.getElementById("board");
const policePiece = document.getElementById("police");
const thiefPiece = document.getElementById("thief");
const statusText = document.getElementById("status");
const turnText = document.getElementById("turn");
const depthText = document.getElementById("depth");
const nodesText = document.getElementById("nodes");
const aiTimeText = document.getElementById("ai-time");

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

  // Pieces cells ke upar rehne chahiyein.
  board.appendChild(policePiece);
  board.appendChild(thiefPiece);
  placePiece(policePiece, state.police);
  placePiece(thiefPiece, state.thief);
}

function updatePanel(nodes = 0, aiTime = 0) {
  turnText.textContent = `${Math.min(state.turn, state.max_turns)} / ${state.max_turns}`;
  depthText.textContent = depth;
  nodesText.textContent = nodes;
  aiTimeText.textContent = `${aiTime} ms`;
}

function winnerMessage() {
  if (state.winner === "thief") return "🎉 The thief reached the exit. You win!";
  if (state.winner === "police") return "👮 The police caught the thief. Game over!";
  return "Guide the thief to the exit. Use the arrow keys or buttons.";
}

async function loadGame() {
  busy = true;
  statusText.textContent = "Loading game...";
  const response = await fetch("/api/state");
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
        police: state.police,
        thief: state.thief,
        direction,
        depth,
        turn: state.turn,
      }),
    });
    const result = await response.json();

    if (!response.ok) {
      statusText.textContent = result.error || "Ye move nahi ho sakti.";
      board.classList.remove("shake");
      void board.offsetWidth;
      board.classList.add("shake");
      return;
    }

    // Pehle thief ko animate karo, phir police ko.
    const [dr, dc] = DIRECTION_DELTAS[direction];
    const thiefAfterMove = [state.thief[0] + dr, state.thief[1] + dc];
    placePiece(thiefPiece, thiefAfterMove);
    await wait(290);

    state = result;
    placePiece(policePiece, state.police);
    placePiece(thiefPiece, state.thief);
    updatePanel(state.nodes, state.ai_time_ms);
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
    if (state) updatePanel(Number(nodesText.textContent), parseFloat(aiTimeText.textContent));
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
    
// Dark / Light mode toggle. Pasand browser mein save ho jati hai.
const themeToggle = document.getElementById("theme-toggle");

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeToggle.textContent = theme === "dark" ? "☀️ Light" : "🌙 Dark";
  themeToggle.setAttribute(
    "aria-label",
    theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
  );
  try {
    localStorage.setItem("police-thief-theme", theme);
  } catch (error) {
    // Agar browser save na karne de to bhi theme chalti rahegi.
  }
}

let savedTheme = "dark";
try {
  savedTheme = localStorage.getItem("police-thief-theme") || "dark";
} catch (error) {
  savedTheme = "dark";
}
applyTheme(savedTheme === "light" ? "light" : "dark");

themeToggle.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  applyTheme(next);
});

loadGame();
  } else if (["1", "2", "3"].includes(event.key)) {
    const depths = [2, 4, 6];
    document.querySelector(`[data-depth="${depths[Number(event.key) - 1]}"]`).click();
  }
});

loadGame();
