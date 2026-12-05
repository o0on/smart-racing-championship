"""
Automated Experiment Suite Runner.
Executes all 5 required experimental studies, exports reproducible CSV results,
and validates theoretical complexity bounds against empirical measurements.
"""

import os
from experiments.exp1_bfs_dfs import run_experiment_1
from experiments.exp2_dijkstra_astar import run_experiment_2
from experiments.exp3_dp_greedy import run_experiment_3
from experiments.exp4_event_heap import run_experiment_4
from experiments.exp5_sorting_topk import run_experiment_5


def _generate_charts(df1, df2, df3, df4, df5) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.style.use("seaborn-v0_8-darkgrid")

    # Chart 1: BFS vs DFS scaling
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    for gtype, marker in [("Sparse", "o"), ("Dense", "s")]:
        sub = df1[df1["Type"] == gtype]
        ax.plot(sub["Vertices"], sub["DFS_Cycle_Mean_Time_ms"], marker=marker, label=f"DFS Cycle ({gtype})")
        ax.plot(sub["Vertices"], sub["BFS_Mean_Time_ms"], marker=marker, linestyle="--", label=f"BFS ({gtype})")
    ax.set_title("Experiment 1: BFS vs DFS Runtime Scaling")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Mean Runtime (ms)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("experiments/results/exp1_bfs_dfs.png")
    plt.close(fig)

    # Chart 2: Dijkstra vs A* across circuits
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    x = range(len(df2))
    w = 0.35
    ax.bar([i - w / 2 for i in x], df2["Dijk_Time_ms"], width=w, label="Dijkstra", color="#3498db")
    ax.bar([i + w / 2 for i in x], df2["AStar_Time_ms"], width=w, label="A* Search", color="#f1c40f")
    ax.set_xticks(list(x))
    ax.set_xticklabels(df2["Circuit"])
    ax.set_title("Experiment 2: Dijkstra vs A* Checkpoint Route Runtime")
    ax.set_ylabel("Runtime (ms)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("experiments/results/exp2_dijkstra_astar.png")
    plt.close(fig)

    # Chart 3: 0/1 Knapsack DP vs Greedy value
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    x = range(len(df3))
    w = 0.35
    ax.bar([i - w / 2 for i in x], df3["DP_Value"], width=w, label="0/1 Knapsack DP (Optimal)", color="#2ecc71")
    ax.bar([i + w / 2 for i in x], df3["Greedy_Value"], width=w, label="Greedy Ratio Heuristic", color="#e74c3c")
    ax.set_xticks(list(x))
    ax.set_xticklabels(df3["Test_Case"], rotation=10)
    ax.set_title("Experiment 3: Knapsack DP vs Greedy Achieved Benefit")
    ax.set_ylabel("Total Benefit Value")
    ax.legend()
    fig.tight_layout()
    fig.savefig("experiments/results/exp3_dp_greedy.png")
    plt.close(fig)

    # Chart 4: Event Priority Queue scaling
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    ax.plot(df4["Scheduled_Events"], df4["Insert_Total_ms"], marker="o", label="Insert Total (ms)")
    ax.plot(df4["Scheduled_Events"], df4["Extract_Total_ms"], marker="s", label="Pop Due w/ Lazy Cancel (ms)")
    ax.set_title("Experiment 4: Binary Min-Heap Event Queue Scaling")
    ax.set_xlabel("Scheduled Events (n)")
    ax.set_ylabel("Total Time (ms)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("experiments/results/exp4_event_heap.png")
    plt.close(fig)

    # Chart 5: Merge vs Quick vs Heap vs Top-k (random distribution)
    sub5 = df5[df5["Distribution"] == "random"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    ax.plot(sub5["N"], sub5["Merge_Time_ms"], marker="o", label="Merge Sort")
    ax.plot(sub5["N"], sub5["Quick_Time_ms"], marker="s", label="Quick Sort (3-way)")
    ax.plot(sub5["N"], sub5["Heap_Time_ms"], marker="^", label="Heap Sort")
    ax.plot(sub5["N"], sub5["TopK_Time_ms"], marker="D", linestyle="--", label="Top-k Heap (k=3)")
    ax.set_title("Experiment 5: Sorting Algorithms vs Top-k Retrieval (Random Input)")
    ax.set_xlabel("Dataset Size (n)")
    ax.set_ylabel("Runtime (ms)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("experiments/results/exp5_sorting_topk.png")
    plt.close(fig)


def run_all():
    os.makedirs("experiments/results", exist_ok=True)

    print("\n=======================================================")
    print("STARTING EXPERIMENT 1: BFS vs DFS")
    print("=======================================================")
    df1 = run_experiment_1()
    df1.to_csv("experiments/results/exp1_bfs_dfs.csv", index=False)

    print("\n=======================================================")
    print("STARTING EXPERIMENT 2: DIJKSTRA vs A*")
    print("=======================================================")
    df2 = run_experiment_2()
    df2.to_csv("experiments/results/exp2_dijkstra_astar.csv", index=False)

    print("\n=======================================================")
    print("STARTING EXPERIMENT 3: 0/1 KNAPSACK DP vs GREEDY")
    print("=======================================================")
    df3 = run_experiment_3()
    df3.to_csv("experiments/results/exp3_dp_greedy.csv", index=False)

    print("\n=======================================================")
    print("STARTING EXPERIMENT 4: EVENT PRIORITY QUEUE")
    print("=======================================================")
    df4 = run_experiment_4()
    df4.to_csv("experiments/results/exp4_event_heap.csv", index=False)

    print("\n=======================================================")
    print("STARTING EXPERIMENT 5: CHAMPIONSHIP SORTING & TOP-K")
    print("=======================================================")
    df5 = run_experiment_5()
    df5.to_csv("experiments/results/exp5_sorting_topk.csv", index=False)

    _generate_charts(df1, df2, df3, df4, df5)

    print("\n[SUCCESS] All 5 experimental studies and charts completed!")
    print("Raw CSV & PNG chart data saved in: experiments/results/")


if __name__ == "__main__":
    run_all()
