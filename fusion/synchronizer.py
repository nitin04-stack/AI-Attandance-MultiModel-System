import math
import time

from collections import defaultdict
from config import SYNC_WINDOW_SECONDS


class MultimodalSynchronizer:

    def __init__(self, session_start=None):

        self.session_start = (
            time.monotonic()
            if session_start is None
            else float(session_start)
        )

        self.window_size = float(
            SYNC_WINDOW_SECONDS
        )

        if (
            not math.isfinite(self.window_size)
            or self.window_size <= 0
        ):
            raise ValueError("Invalid window size")

        self.windows = defaultdict(
            lambda: {
                "visual": [],
                "audio": []
            }
        )

        self.closed_until = 0
        self.finished = False

    def get_session_time(self):

        return time.monotonic() - self.session_start

    def valid_time(self, value):

        try:
            value = float(value)
            return math.isfinite(value)

        except (TypeError, ValueError, OverflowError):
            return False

    # ======================================
    # VISUAL OBSERVATIONS
    # ======================================

    def add_visual(self, features, timestamp=None):

        if timestamp is None:
            timestamp = self.get_session_time()

        return self.add_observation(
            "visual",
            features,
            timestamp
        )

    def add_observation(
        self,
        modality,
        features,
        timestamp
    ):

        if self.finished:
            return False

        if modality not in ("visual", "audio"):
            return False

        if not isinstance(features, dict):
            return False

        if not features:
            return False

        if not self.valid_time(timestamp):
            return False

        timestamp = float(timestamp)

        if timestamp < 0:
            return False

        window_id = int(
            timestamp // self.window_size
        )

        if window_id < self.closed_until:
            return False

        self.windows[window_id][modality].append({

            "timestamp": timestamp,

            "weight": 1.0,

            "features": dict(features)
        })

        return True

    # ======================================
    # REMOVE OVERLAPPING AUDIO INTERVALS
    # ======================================

    def uncovered_intervals(
        self,
        records,
        start,
        end
    ):

        intervals = [(start, end)]

        for record in records:

            existing_start = record["timestamp"]

            existing_end = (
                existing_start + record["weight"]
            )

            remaining = []

            for left, right in intervals:

                if (
                    existing_end <= left
                    or existing_start >= right
                ):

                    remaining.append((left, right))
                    continue

                if left < existing_start:

                    remaining.append(
                        (left, existing_start)
                    )

                if existing_end < right:

                    remaining.append(
                        (existing_end, right)
                    )

            intervals = remaining

            if not intervals:
                break

        return intervals

    # ======================================
    # AUDIO OBSERVATIONS
    # ======================================

    def add_audio(
        self,
        features,
        start_time,
        end_time
    ):

        if self.finished:
            return False

        if not isinstance(features, dict):
            return False

        if not features:
            return False

        if not (
            self.valid_time(start_time)
            and self.valid_time(end_time)
        ):
            return False

        start_time = float(start_time)
        end_time = float(end_time)

        start = max(
            0.0,
            start_time,
            self.closed_until * self.window_size
        )

        if end_time <= start:
            return False

        added = False

        while start < end_time:

            window_id = int(
                start // self.window_size
            )

            window_end = (
                (window_id + 1) * self.window_size
            )

            segment_end = min(
                end_time,
                window_end
            )

            if segment_end <= start:
                break

            records = self.windows[window_id]["audio"]

            intervals = self.uncovered_intervals(
                records,
                start,
                segment_end
            )

            for left, right in intervals:

                duration = right - left

                if duration <= 0:
                    continue

                records.append({

                    "timestamp": left,

                    "weight": duration,

                    "features": dict(features)
                })

                added = True

            start = segment_end

        return added

    # ======================================
    # CREATE COMPLETED WINDOW
    # ======================================

    def create_window(
        self,
        window_id,
        session_end=None
    ):

        data = self.windows.pop(window_id)

        start = window_id * self.window_size

        end = (
            (window_id + 1) * self.window_size
        )

        if session_end is not None:
            end = min(end, session_end)

        visual = [

            record

            for record in data["visual"]

            if start <= record["timestamp"] < end
        ]

        audio = []

        for record in data["audio"]:

            left = max(
                start,
                record["timestamp"]
            )

            right = min(
                end,
                record["timestamp"]
                + record["weight"]
            )

            if right > left:

                audio.append({

                    **record,

                    "timestamp": left,

                    "weight": right - left
                })

        return {

            "window_id": window_id,

            "start_time": start,

            "end_time": end,

            "visual": visual,

            "audio": audio
        }

    # ======================================
    # GET READY WINDOWS
    # ======================================

    def get_ready_windows(self, watermark=None):

        if self.finished:
            return []

        if watermark is None:
            watermark = self.get_session_time()

        if not self.valid_time(watermark):
            return []

        complete_count = int(
            max(0, float(watermark))
            // self.window_size
        )

        results = []

        for window_id in sorted(self.windows):

            if window_id < self.closed_until:

                self.windows.pop(window_id, None)
                continue

            if window_id >= complete_count:
                continue

            results.append(
                self.create_window(window_id)
            )

        self.closed_until = max(
            self.closed_until,
            complete_count
        )

        return results

    # ======================================
    # FINAL SESSION WINDOWS
    # ======================================

    def flush(self, session_end=None):

        if self.finished:
            return []

        if session_end is None:
            session_end = self.get_session_time()

        if not self.valid_time(session_end):
            raise ValueError("Invalid session end")

        session_end = float(session_end)

        if session_end < 0:
            raise ValueError("Invalid session end")

        results = []

        for window_id in sorted(self.windows):

            if window_id < self.closed_until:

                self.windows.pop(window_id, None)
                continue

            window = self.create_window(
                window_id,
                session_end=session_end
            )

            if (
                window["end_time"]
                > window["start_time"]
            ):

                results.append(window)

        self.finished = True

        return results