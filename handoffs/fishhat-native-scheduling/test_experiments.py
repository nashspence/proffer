"""Conservation and adverse-case checks for an inert timing model."""

import itertools
import unittest

from experiments import Fixture, arrivals_model, model_fixtures, retries, schedule


class ScheduleTests(unittest.TestCase):
    def test_known_serial_and_parallel_costs(self):
        baseline, split = model_fixtures(360)
        self.assertEqual(schedule(baseline, 2)["makespan_seconds"], 3960)
        self.assertEqual(schedule(baseline, 2)["work_seconds"], 5520)
        self.assertEqual(schedule(split, 1)["makespan_seconds"], 6240)
        self.assertEqual(schedule(split, 2)["makespan_seconds"], 3720)
        self.assertEqual(schedule(split, 4)["makespan_seconds"], 2160)
        self.assertEqual(schedule(split, 4)["work_seconds"], 6240)

    def test_scope_partition_is_unchanged(self):
        baseline, split = model_fixtures(360)
        def flatten(fixtures):
            return tuple(scope for fixture in fixtures for scope in fixture.scopes)
        self.assertEqual(flatten(baseline), flatten(split))
        self.assertEqual(len(set(flatten(split))), 4)

    def test_exhaustive_small_schedules_conserve_work_and_do_not_overlap_slots(self):
        for durations in itertools.product(range(1, 5), repeat=4):
            fixtures = tuple(Fixture(str(i), (str(i),), (("whole", duration),))
                             for i, duration in enumerate(durations))
            for slots in (1, 2, 4):
                with self.subTest(durations=durations, slots=slots):
                    result = schedule(fixtures, slots)
                    rows = result["dispatches"]
                    self.assertEqual(result["work_seconds"], sum(durations))
                    self.assertEqual({row["fixture"] for row in rows}, {str(i) for i in range(4)})
                    for slot in range(slots):
                        selected = [row for row in rows if row["slot"] == slot]
                        for left, right in zip(selected, selected[1:]):
                            self.assertLessEqual(left["end"], right["start"])
                    self.assertGreaterEqual(result["makespan_seconds"], max(durations))
                    self.assertGreaterEqual(result["makespan_seconds"] * slots, sum(durations))

    def test_continuous_lifetime_has_one_dispatch_with_contiguous_phases(self):
        _, split = model_fixtures(360)
        row = next(row for row in schedule(split, 4)["dispatches"] if row["fixture"] == "lifecycle")
        phases = row["phases"]
        self.assertEqual(phases[0]["start"], row["start"])
        self.assertEqual(phases[-1]["end"], row["end"])
        for left, right in zip(phases, phases[1:]):
            self.assertEqual(left["end"], right["start"])
        self.assertIn("cold-capture-restore-restart", [phase["phase"] for phase in phases])

    def test_whole_fixture_retry_saves_work_but_not_always_time(self):
        _, split = model_fixtures(360)
        smaller = retries(split, ("lifecycle",), 4)
        self.assertEqual(smaller["selective_retry_total_seconds"], 3240)
        self.assertEqual(smaller["full_retry_total_seconds"], 4320)
        self.assertEqual(smaller["selective_retry_work_seconds"], 7320)
        self.assertEqual(smaller["full_retry_work_seconds"], 12480)
        critical = retries(split, ("checkpoint",), 4)
        self.assertEqual(critical["selective_retry_total_seconds"], critical["full_retry_total_seconds"])
        self.assertLess(critical["selective_retry_work_seconds"], critical["full_retry_work_seconds"])

    def test_overhead_can_make_split_slower(self):
        baseline, split = model_fixtures(1800)
        self.assertGreater(schedule(split, 2)["makespan_seconds"], schedule(baseline, 2)["makespan_seconds"])
        self.assertGreater(schedule(split, 2)["work_seconds"], schedule(baseline, 2)["work_seconds"])

    def test_invalid_extent_and_duplicate_dispatch_rejected(self):
        fixture = Fixture("a", ("a",), (("whole", 1),))
        for slots in (0, -1, True, 1.5):
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                schedule((fixture,), slots)
        with self.assertRaises(ValueError):
            schedule((fixture, fixture), 1)
        for seconds in (-1, True, 1.5):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                schedule((Fixture("a", ("a",), (("whole", seconds),)),), 1)
        with self.assertRaises(ValueError):
            retries((fixture,), ("missing",), 1)

    def test_fixed_slots_counts_scale_with_complete_attempt_extent(self):
        for count in (1, 16, 64):
            for attempts in (1, 2, 4):
                requests = tuple(Fixture(f"f{i}a{a}", (str(i),), (("prepare", 1), ("execute", 3), ("cleanup", 1)))
                                 for a in range(attempts) for i in range(count))
                counts = schedule(requests, 4)["counts"]
                self.assertEqual(counts["fixture_dispatches"], count * attempts)
                self.assertEqual(counts["phase_visits"], 3 * count * attempts)
                self.assertEqual(counts["heap_pops"], count * attempts)
                self.assertEqual(counts["heap_pushes"], count * attempts)


class ArrivalTests(unittest.TestCase):
    arrivals = tuple((f"candidate-{i}", i * 600) for i in range(8))

    def test_newer_ref_can_prevent_every_earlier_completion(self):
        result = arrivals_model(self.arrivals, 2700, "cancel-running")
        self.assertEqual([row["candidate"] for row in result["completed"]], ["candidate-7"])
        self.assertEqual(len(result["cancelled"]), 7)
        self.assertEqual(result["modelled_cancelled_work_seconds"], 4200)

    def test_disabling_active_cancellation_does_not_preserve_default_pending(self):
        result = arrivals_model(self.arrivals, 2700, "replace-pending")
        self.assertEqual([row["candidate"] for row in result["completed"]], ["candidate-0", "candidate-4", "candidate-7"])
        self.assertEqual(set(result["replaced_pending"]), {"candidate-1", "candidate-2", "candidate-3", "candidate-5", "candidate-6"})

    def test_finite_fifo_completes_every_admitted_candidate_at_increased_latency(self):
        result = arrivals_model(self.arrivals, 2700, "fifo")
        self.assertEqual([row["candidate"] for row in result["completed"]], [name for name, _ in self.arrivals])
        self.assertEqual(result["makespan_seconds"], 8 * 2700)
        self.assertEqual(result["cancelled"], [])
        self.assertEqual(result["replaced_pending"], [])

    def test_finish_at_arrival_precedes_new_start(self):
        for policy in ("cancel-running", "replace-pending", "fifo"):
            result = arrivals_model((("a", 0), ("b", 10)), 10, policy)
            self.assertEqual(len(result["completed"]), 2)
            self.assertEqual(result["cancelled"], [])

    def test_unordered_duplicate_invalid_arrivals_rejected(self):
        for arrivals in ((("a", 2), ("b", 1)), (("a", 0), ("a", 1)), (("a", True),)):
            with self.subTest(arrivals=arrivals), self.assertRaises(ValueError):
                arrivals_model(arrivals, 10, "fifo")


if __name__ == "__main__":
    unittest.main()
