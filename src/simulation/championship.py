"""
Multi-race Championship Tournament Manager.
Tracks cumulative standings across circuits and runs Act 5 sorting algorithms
to calculate official championship leaderboards.
"""

from typing import List, Dict, Tuple
from src.core.models import Racer, RaceResult, ChampionshipEntry
from src.algorithms.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, SortStats


class ChampionshipManager:
    def __init__(self, racers: List[Racer]):
        self.racers = racers
        self.entries: Dict[int, ChampionshipEntry] = {
            r.id: ChampionshipEntry(racerId=r.id, racerName=r.name) for r in racers
        }
        self.race_history: List[List[RaceResult]] = []

    def record_race_results(self, results: List[RaceResult]) -> None:
        """Updates championship standings with results from a completed race."""
        self.race_history.append(results)
        for res in results:
            entry = self.entries[res.racerId]
            entry.totalPoints += res.pointsAwarded
            if res.finishPosition == 1 and not res.isDNF:
                entry.wins += 1
            entry.sumOfFinishPositions += res.finishPosition
            if res.fastestLap < entry.bestFastestLap:
                entry.bestFastestLap = res.fastestLap

    def get_standings(self, method: str = "merge") -> Tuple[List[ChampionshipEntry], SortStats]:
        """
        Calculates sorted standings using one of the three required sorting algorithms.
        """
        items = list(self.entries.values())
        if method == "quick":
            return quick_sort(items)
        elif method == "heap":
            return heap_sort(items)
        else:
            return merge_sort(items)

    def get_top_k(self, k: int) -> Tuple[List[ChampionshipEntry], SortStats]:
        """Retrieves top-k racers using the bounded heap method."""
        items = list(self.entries.values())
        return top_k_heap(items, k)
