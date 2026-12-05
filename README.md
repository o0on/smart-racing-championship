# Smart Racing Championship: The Algorithmic Racing Challenge

> **Course:** Design and Analysis of Algorithms (DAA)  
> **Repository:** [https://github.com/o0on/smart-racing-championship](https://github.com/o0on/smart-racing-championship)  
> **Language:** Python 3.12+ (Pygame, NumPy, Pandas, Matplotlib)

---

## 🏎️ Executive Summary

**Smart Racing Championship** is a 2D top-down algorithmic racing application designed to model, implement, visualize, and benchmark classical computer science algorithms within a dynamic road network. Assessment emphasizes theoretical problem modeling, algorithmic correctness, game loop integration, empirical complexity validation, and reproducible experimentation.

In accordance with the core design principle:
> *Every mandatory algorithm has a functional role in gameplay, and the Algorithm Lab calls the exact same algorithm code as the race engine.*

---

## 🎯 Mandatory Algorithm Implementations (12 Techniques across 5 Acts)

| Act | Algorithm / Technique | In-Game Functional Role | Theoretical Complexity |
|---|---|---|---|
| **Act 1** | **Breadth-First Search (BFS)** | Minimum-edge-count unweighted reachability & checkpoint inspection | $O(V + E)$ time, $O(V)$ space |
| **Act 1** | **Depth-First Search (DFS)** | Cycle detection, dead-end discovery, and bounded alternative path enumeration | $O(V + E)$ time, $O(V)$ space |
| **Act 2** | **Dijkstra's Algorithm** | Shortest path minimization under normalized scalar edge costs | $O((V + E) \log V)$ |
| **Act 2** | **A\* Search** | Admissible Euclidean lower-bound heuristic search for checkpoint-aware routing | $O((V + E) \log V)$ |
| **Act 3** | **0/1 Knapsack DP** | Detour vs. pickup value optimization with table reconstruction | $O(m \cdot B)$ pseudo-polynomial |
| **Act 3** | **Greedy Ratio Heuristic** | Fast $v_i / c_i$ pickup selection compared against optimal DP | $O(m \log m)$ |
| **Act 3** | **Refueling DP** | Multi-stage fuel stop schedule optimization | $O(m \cdot C^2)$ |
| **Act 4** | **Min-Heap Priority Queue** | Deterministic race event scheduling `(triggerTime, priority, seq)` with lazy deletion | $O(\log n)$ insert/extract |
| **Act 4** | **Kruskal's Algorithm (MST)** | Spanning tree backbone generation with Disjoint Set Union (DSU) | $O(E \log E)$ |
| **Act 4** | **Backtracking Search** | Constraint-based track layout and service placement with pruning rules | Pruned exponential |
| **Act 5** | **Merge Sort** | Stable championship leaderboard ranking | $O(n \log n)$ guaranteed |
| **Act 5** | **Quick Sort** | 3-way Dutch National Flag partitioning sorting | $O(n \log n)$ avg, $O(n^2)$ worst |
| **Act 5** | **Heap Sort** | In-place leaderboard ranking method | $O(n \log n)$ |
| **Act 5** | **Top-$k$ Heap Retrieval** | Size-$k$ priority queue for real-time tournament standings | $O(n \log k)$ |

---

## 🖥️ The 5 Required GUI Screens

1. **Main Menu:** Championship mode, Quick Race, Track Explorer, Algorithm Lab, and Dashboard navigation.
2. **Track Explorer & Route Planner:** Interactive vertex selector (Start/Goal), comparison of BFS, DFS, Dijkstra, and A*, cost normalization presets (**Balanced**, **Speed**, **Economy**, **Safety**), reachable checkpoints, and cycle/dead-end detection.
3. **Racing Screen:** Live 2D top-down visual simulation of 1 Human racer + 3 deterministic AI opponents, real-time edge traversal, fuel/nitro dynamics, HUD telemetry, and dynamic race events.
4. **Algorithm Lab & Visualizer:** Step-through inspection ([N] Next, [P] Previous, [Space] Auto-Play) displaying real-time counters (expanded vertices, relaxed edges, heap operations).
5. **Championship Dashboard:** Cumulative tournament standings table, algorithm switcher (Merge vs. Quick vs. Heap Sort), and Top-$k$ heap retrieval view.

---

## 🎨 Visuals & Sprites (`Mini Pixel Pack 2`)

- **Car Sprites:** 8-directional top-down pixel-art car sprites from `Mini Pixel Pack 2/Cars/` (`Player_red`, `Player_blue`, `Player_green`, `Player_yellow`, `Police`) with procedural fallback.
- **Level & Track Assets:** Themed terrain tiles, textured dual-lane roads (`Summer_road`, `Winter_road`, `Highway_road`, `Desert_road`), gas station canopies/pumps, checkered finish lines, nitro boost chevrons, oil spills, and road barriers from `Mini Pixel Pack 2/Levels/` and `Props/`.
- **Asset Attribution:** Pixel-art sprites by **GrafxKid** (`Mini Pixel Pack 2`, CC0 1.0 Public Domain License) and highway/desert graphics by **Devurandom**.

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.10+ (tested on Python 3.12)
- Git

### Installation
```bash
git clone https://github.com/o0on/smart-racing-championship.git
cd smart-racing-championship

# Install dependencies
pip install -r requirements.txt
```

---

## 🚀 How to Run

### 1. Launch the Game
```bash
python3 main.py
```

### Controls in Racing Screen:
- **`SPACE`**: Activate Nitro Boost ($1.5\times$ speed for 4s, $2\times$ fuel consumption).
- **`C`**: Switch Camera Perspective (Whole Map overview $\leftrightarrow$ Smooth Player Follow).
- **`P`**: Cycle Route Strategy Preset (`Balanced` $\to$ `Speed` $\to$ `Economy` $\to$ `Safety`).
- **`F`**: Request Pit Stop detour to nearest active Fuel Station.
- **`F11`**: Toggle Fullscreen / Windowed mode (launches in Fullscreen by default).
- **`ESC`**: Return to Main Menu.

### Controls in Track Explorer:
- **`1`–`4`**: Switch Algorithm (`BFS`, `DFS`, `Dijkstra`, `A*`).
- **`M`**: Toggle Mode (`Circuit` full checkpoint loop vs. `Point-to-Point`).
- **`P`**: Cycle Cost Preset (`Balanced`, `Speed`, `Economy`, `Safety`).
- **`C`**: Cycle Circuit (`Monza Grand Prix`, `Alpine Valley`, `Cyber City Grid`).
- **`A`**: Cycle alternative simple paths (in `DFS` Point-to-Point mode).
- **Right-Click / Left-Click Vertex**: Select custom Start / Goal vertices.

### Controls in Algorithm Lab:
- **`TAB`**: Switch Algorithm (Dijkstra $\to$ A\* $\to$ BFS $\to$ DFS $\to$ Knapsack DP $\to$ Sorting).
- **`N` / Right Arrow**: Next Step.
- **`P` / Left Arrow**: Previous Step.
- **`SPACE`**: Toggle Auto-Play.
- **`R`**: Reset step sequence.

---

## 🧪 Testing & Empirical Studies

### Run All Unit Tests (Section 9.1 Test Coverage):
```bash
pytest tests/
```

### Run All 5 Benchmark Experiments (Section 7):
```bash
python3 -m experiments.run_all
```
Raw CSV benchmark tables and Matplotlib PNG charts will be exported automatically to `experiments/results/`.
