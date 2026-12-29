"""Keeps samples on a fixed schedule. The caller supplies the clock."""


class SampleTimer:
    def __init__(self, interval_s, now):
        self.interval_s = interval_s
        self.next_due = now

    def wait(self, now):
        """Seconds until the next sample is due."""
        return max(0, self.next_due - now)

    def sampled(self, now):
        """Move to the next slot, skipping any already missed."""
        self.next_due += self.interval_s
        while self.next_due <= now:
            self.next_due += self.interval_s
