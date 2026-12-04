"""Sequence ID generator, rollover handling, and bounded duplicate detection."""

from collections import deque


class SequenceManager:
    """Manages uint16 sequence IDs (0..65535) and bounded duplicate tracking."""

    def __init__(self, *, window_size: int = 64, initial_seq: int = 0) -> None:
        self._next_seq = initial_seq & 0xFFFF
        self._seen_rx: deque[int] = deque(maxlen=window_size)
        self._seen_set: set[int] = set()

    @property
    def current_seq(self) -> int:
        return self._next_seq

    def next_seq(self) -> int:
        seq = self._next_seq
        self._next_seq = (self._next_seq + 1) & 0xFFFF
        return seq

    def is_duplicate_rx(self, seq_id: int) -> bool:
        return seq_id in self._seen_set

    def record_rx(self, seq_id: int) -> bool:
        """Record an incoming seq_id. Returns True if new, False if duplicate."""
        if seq_id in self._seen_set:
            return False
        if len(self._seen_rx) == self._seen_rx.maxlen:
            evicted = self._seen_rx.popleft()
            self._seen_set.discard(evicted)
        self._seen_rx.append(seq_id)
        self._seen_set.add(seq_id)
        return True

    def reset(self) -> None:
        self._next_seq = 0
        self._seen_rx.clear()
        self._seen_set.clear()
