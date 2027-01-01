import json
from bisect import bisect_right
from pathlib import Path

import numpy as np

UPPER_GROUP = {"upper_receiver", "handguard", "barrel", "jam_nut", "flash_hider", "dust_cover", "charging_handle",
               "clamp_screw_front", "clamp_screw_rear"}
BUILD_ORDER = ("upper_receiver", "handguard", "barrel", "jam_nut", "flash_hider", "dust_cover", "charging_handle", "clamp_screw_front",
               "clamp_screw_rear", "lower_receiver", "pistol_grip", "trigger", "pivot_pin", "takedown_pin", "selector_axle", "selector_left",
               "selector_right", "bolt_catch", "bolt_release_right", "magazine_release_button", "magazine_release_lever", "magazine",
               "magazine_floorplate", "stock_hinge", "stock_strut", "stock_body", "stock_latch", "buttpad")
EARLY_MORPHS = [f"{n:02d}" for n in range(2, 29)]
LATE_MORPHS = ("30", "31", "32", "33")
OVERLAP = 2.4


def ease(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Schedule:
    def __init__(self, folder):
        self.events = json.loads((Path(folder) / "events.json").read_text())
        self.clips = {name: [] for name in self.events}
        for events in self.events.values():
            for index, event in enumerate(events):
                event["index"] = index
        self.marks = {}
        clock = 0.3
        clock = self.line_by_line("01", clock, 13.0, BUILD_ORDER) + 0.4
        self.marks["morphs"] = clock
        clock = self.morphs(EARLY_MORPHS, clock, 0.45, 0.4) + 0.3
        self.marks["rebuild"] = clock
        clock = self.line_by_line("29", clock, 12.0, BUILD_ORDER) + 0.3
        self.marks["refine"] = clock
        clock = self.morphs(LATE_MORPHS, clock, 0.9, 0.75) + 0.2
        self.marks["detail"] = clock
        clock = self.line_by_line("34", clock, 8.5, BUILD_ORDER) + 0.2
        clock = self.morphs(("35",), clock, 0.9, 0.75) + 0.3
        self.marks["open"] = clock
        clock = self.line_by_line("internals", clock + 1.3, 7.0, [n for n in self.events if n not in BUILD_ORDER]) + 0.7
        self.marks["close"] = clock
        self.marks["mesh"] = clock + 1.6
        self.marks["end"] = self.marks["mesh"] + 14.5
        for clips in self.clips.values():
            self.finish(clips)
        self.captions = sorted((c["start"], c["code"], c["revision"], name) for name, clips in self.clips.items() for c in clips)
        self.caption_times = [c[0] for c in self.captions]

    def line_by_line(self, revision, start, length, order):
        rows = [(name, [e for e in self.events[name] if e["revision"] == revision]) for name in order]
        rows = [(name, events) for name, events in rows if events]
        weight = np.array([max(sum(not e.get("joins_previous") for e in events), 2) ** 0.62 for _, events in rows])
        begins = np.concatenate([[0], np.cumsum(weight)[:-1]])
        ends = begins + weight * OVERLAP
        scale = length / ends.max()
        for (name, events), begin, end in zip(rows, begins, ends):
            steps = np.cumsum([not event.get("joins_previous") for event in events]) - 1
            spacing = (end - begin) * scale / (steps[-1] + 1)
            for event, step in zip(events, steps):
                self.clips[name].append({**event, "start": start + begin * scale + step * spacing})
        return start + length

    def morphs(self, revisions, start, spacing, length):
        for revision in revisions:
            rows = [(name, e) for name, events in self.events.items() for e in events if e["revision"] == revision]
            for name, event in rows:
                self.clips[name].append({**event, "start": start, "length": length})
            start += spacing if rows else 0.0
        return start

    def finish(self, clips):
        clips.sort(key=lambda c: c["start"])
        bodies = [c["start"] for c in clips if c["kind"] == "body"]
        by_index = {c["index"]: c["start"] for c in clips}
        for clip in clips:
            position = bisect_right(bodies, clip["start"] + 1e-6)
            clip["end"] = min(bodies[position] if position < len(bodies) else 1e9, by_index.get(clip.get("dropped_by"), 1e9))
            clip["length"] = min(clip.get("length", 0.32), max(clip["end"] - clip["start"], 1e-3))

    def visible(self, name, time):
        return [(c, float(ease((time - c["start"]) / c["length"]))) for c in self.clips[name] if c["start"] <= time < c["end"]]

    def caption(self, time):
        position = bisect_right(self.caption_times, time) - 1
        return self.captions[position] if position >= 0 else None

    def opening(self, time):
        return float(ease((time - self.marks["open"]) / 1.3) - ease((time - self.marks["close"]) / 1.3))

    def shift(self, name, time):
        if name in UPPER_GROUP:
            return 62.0 * self.opening(time)
        return -62.0 * self.opening(time) if name in BUILD_ORDER else 0.0

    def camera(self, time):
        m = self.marks
        keys = [
            (0.0, 34, 14, 800, 90, -40), (m["morphs"], -14, 9, 860, 78, -52), (m["rebuild"], 26, 12, 800, 78, -52),
            (m["rebuild"] + 4.0, 92, 30, 860, 70, -50), (m["rebuild"] + 7.5, 158, 12, 820, 78, -52), (m["refine"], 196, 9, 800, 78, -52),
            (m["detail"], 212, 14, 740, 60, -55), (m["detail"] + 4.0, 268, 30, 860, 78, -50), (m["detail"] + 7.0, 326, 12, 780, 70, -55),
            (m["open"], 344, 9, 830, 78, -52), (m["open"] + 4.5, 356, 7, 960, 70, -95), (m["close"], 374, 8, 960, 70, -95),
            (m["mesh"], 380, 10, 860, 78, -52), (m["mesh"] + 2.6, 392, 12, 800, 78, -52), (m["mesh"] + 5.0, 402, 14, 250, 275, -5),
            (m["mesh"] + 7.4, 384, 8, 230, 70, -45), (m["mesh"] + 9.8, 338, 12, 260, -185, -25), (m["mesh"] + 12.4, 386, 13, 850, 78, -52),
            (m["end"], 394, 12, 800, 78, -52),
        ]
        table = np.array(keys, float)
        times, values = table[:, 0], table[:, 1:].copy()
        values[:, 2] = np.log(values[:, 2])
        slopes = np.gradient(values, times, axis=0)
        i = int(np.clip(np.searchsorted(times, time) - 1, 0, len(times) - 2))
        span = times[i + 1] - times[i]
        s = np.clip((time - times[i]) / span, 0, 1)
        secant = (values[i + 1] - values[i]) / span
        first, second = self.limited(slopes[i], secant), self.limited(slopes[i + 1], secant)
        result = ((2 * s**3 - 3 * s**2 + 1) * values[i] + (s**3 - 2 * s**2 + s) * span * first
                  + (-2 * s**3 + 3 * s**2) * values[i + 1] + (s**3 - s**2) * span * second)
        result[2] = np.exp(result[2])
        return result

    @staticmethod
    def limited(slope, secant):
        return np.where(slope * secant <= 0, 0.0, np.sign(secant) * np.minimum(np.abs(slope), 3 * np.abs(secant)))
