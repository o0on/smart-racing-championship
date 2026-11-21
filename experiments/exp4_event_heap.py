"""
Experiment 4: Empirical Study of Event Priority Queue (Min-Heap)
Benchmarks insertion and extraction times, heap operation counts,
and verifies strict total ordering (triggerTime, priority, insertionSequence) with lazy deletion.
"""

import time
import random
import pandas as pd
from src.core.event_queue import EventQueue
from src.core.models import EventType


def run_experiment_4() -> pd.DataFrame:
    print("Running Experiment 4: Event Priority Queue...")
    counts = [100, 500, 1000, 5000, 10000]
    records = []

    for n in counts:
        eq = EventQueue()
        
        # 1. Insertion timing
        t0 = time.perf_counter()
        for i in range(n):
            # Mix random timestamps with intentional timestamp ties
            t_time = float(random.randint(1, n // 10))
            priority = random.randint(1, 6)
            eq.schedule(f"ev_{i}", EventType.OIL_SPILL, trigger_time=t_time, priority=priority, target=1)
        insert_time = (time.perf_counter() - t0) * 1000.0

        # Randomly cancel 20% of events (lazy deletion test)
        for i in range(0, n, 5):
            eq.cancel(f"ev_{i}")

        # 2. Extraction timing & Order Verification
        t0 = time.perf_counter()
        extracted = []
        is_order_strictly_valid = True
        last_key = (-1.0, -1, -1)

        while not eq._heap.is_empty():
            ev = eq._heap.extract_min()
            if ev.cancelled:
                continue
            curr_key = (ev.triggerTime, ev.priority, ev.insertionSequence)
            if curr_key < last_key:
                is_order_strictly_valid = False
            last_key = curr_key
            extracted.append(ev)

        extract_time = (time.perf_counter() - t0) * 1000.0

        records.append({
            "Scheduled_Events": n,
            "Valid_Extracted": len(extracted),
            "Cancelled_Events": n - len(extracted),
            "Insert_Total_ms": insert_time,
            "Insert_Per_Op_us": (insert_time / n) * 1000.0,
            "Extract_Total_ms": extract_time,
            "Extract_Per_Op_us": (extract_time / max(1, len(extracted))) * 1000.0,
            "Strict_Order_Verified": is_order_strictly_valid
        })

    df = pd.DataFrame(records)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_experiment_4()
