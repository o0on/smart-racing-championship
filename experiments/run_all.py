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

    print("\n[SUCCESS] All 5 experimental studies completed successfully!")
    print("Raw CSV benchmark data saved in: experiments/results/")


if __name__ == "__main__":
    run_all()
