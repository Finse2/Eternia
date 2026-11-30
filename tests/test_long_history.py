"""v1.0: long histories cost less, and nothing that happens in them changes.

Records that can no longer change are shared with the copy kept for rolling a
failed cycle back, instead of copied every cycle; yearly snapshots keep what is
active and a recent window instead of all history again; and the knowledge of
people who died moves to an archive. Each is checked to change nothing: the same
worlds with and without them have identical outcomes, rollback still restores
everything, and saving still resumes exactly.
"""
import json
import unittest
from unittest import mock

from eternia.benchmark import outcome_digest
from eternia.evaluation import consequence_record
from eternia.persistence import checkpoint, restore_checkpoint
from eternia.society import SocietyWorld
from eternia.world_config import WorldConfig

TERMINAL = dict(decision=('enacted', 'rejected', 'expired'), order=('completed', 'expired'),
                journey=('delivered', 'failed', 'returned'))


def settled(world):
    out = {}
    for institution in world.institutions:
        for decision in institution.decisions:
            if decision['status'] in TERMINAL['decision']:
                out[('decision', institution.id, decision['id'])] = decision
    for order in world.work_orders:
        if order['status'] in TERMINAL['order']:
            out[('order', order['id'])] = order
    for journey in world.journeys:
        if journey['status'] in TERMINAL['journey']:
            out[('journey', journey['id'])] = journey
    for person in world.agents:
        for memory in person.memory:
            out[('memory', id(memory))] = memory
    return out


class SharedRecordTests(unittest.TestCase):
    def test_settled_records_never_change_once_settled(self):
        for world, years in ((SocietyWorld(seed=42), 20), (SocietyWorld(seed=7, config=WorldConfig(5, 30)), 8)):
            seen, checked = {}, 0
            for _ in range(years * world.ticks_per_year):
                world.step()
                now = settled(world)
                for key, record in now.items():
                    if key in seen and seen[key][0] is record:
                        checked += 1
                        self.assertEqual(json.dumps(record, sort_keys=True, default=str), seen[key][1], key)
                seen = {k: (r, json.dumps(r, sort_keys=True, default=str)) for k, r in now.items()}
            self.assertGreater(checked, 1000)

    def test_sharing_them_with_the_rollback_copy_changes_nothing(self):
        shared = SocietyWorld(seed=18).run(12)
        with mock.patch.object(SocietyWorld, '_settled_records', lambda self: iter(())):
            copied = SocietyWorld(seed=18).run(12)  # everything copied every cycle, as before
        self.assertEqual(outcome_digest(shared), outcome_digest(copied))

    def test_a_failed_cycle_late_in_a_history_still_rolls_everything_back(self):
        world = SocietyWorld(seed=42).run(20)
        self.assertTrue(world.knowledge_archive)
        before, rng = outcome_digest(world), world.rng.getstate()
        exported = json.dumps(world.export(), sort_keys=True)
        advance = SocietyWorld.advance_time

        def fail(instance):
            advance(instance)
            raise RuntimeError('injected at the end of a cycle')
        with mock.patch.object(SocietyWorld, 'advance_time', fail):
            with self.assertRaises(RuntimeError):
                world.step()
        self.assertEqual(outcome_digest(world), before)
        self.assertEqual(json.dumps(world.export(), sort_keys=True), exported)
        self.assertEqual(world.rng.getstate(), rng)


class CompactSnapshotTests(unittest.TestCase):
    def test_a_snapshot_keeps_what_is_active_and_a_recent_window_with_the_full_counts(self):
        world = SocietyWorld(seed=42).run(30)
        recent = SocietyWorld.SNAPSHOT_RECENT
        for snap in world.snapshots:
            for institution in snap['institutions']:
                closed = [d for d in institution['decisions'] if d['status'] != 'open']
                self.assertLessEqual(len(closed), recent['decisions'])
                self.assertGreaterEqual(institution['decision_count'], len(institution['decisions']))
            self.assertLessEqual(sum(j['status'] != 'in_transit' for j in snap['journeys']), recent['journeys'])
            self.assertLessEqual(sum(o['status'] != 'open' for o in snap['work_orders']), recent['work_orders'])
        last = world.snapshots[-1]
        self.assertEqual((last['journey_count'], last['work_order_count'], last['route_count']),
                         (len(world.journeys), len(world.work_orders), len(world.routes)))
        self.assertEqual([i['decision_count'] for i in last['institutions']],
                         [len(i.decisions) for i in world.institutions])
        self.assertTrue(any(i['decision_count'] > len(i['decisions']) for i in last['institutions']))

    def test_compact_snapshots_change_nothing_that_happens(self):
        compact = SocietyWorld(seed=73).run(25)
        with mock.patch.object(SocietyWorld, '_compact_snapshot', lambda self, snap: None):
            full = SocietyWorld(seed=73).run(25)
        self.assertEqual(outcome_digest(compact), outcome_digest(full))
        size = lambda w: len(json.dumps(w.snapshots, default=str))
        self.assertLess(size(compact), size(full))


class ArchiveTests(unittest.TestCase):
    def test_what_the_dead_knew_is_archived_and_still_counted(self):
        world = SocietyWorld(seed=42).run(25)
        living = {a.id for a in world.agents}
        self.assertTrue(world.knowledge_archive)
        self.assertTrue(set(world.knowledge) <= living | world.players)
        entry = world.knowledge_archive[0]
        self.assertNotIn(entry['holder'], living)
        self.assertEqual(world.claims_of(entry['holder']), entry['claims'])
        self.assertTrue(entry['name'])
        with mock.patch.object(SocietyWorld, '_archive_the_dead', lambda self: None):
            kept = SocietyWorld(seed=42).run(25)  # the dead keep what they knew, as before
        self.assertEqual(outcome_digest(world), outcome_digest(kept))
        self.assertEqual(consequence_record(world)['summary'], consequence_record(kept)['summary'])
        self.assertIn('knowledge_archive', world.export())

    def test_a_long_history_saves_and_resumes_exactly(self):
        world = SocietyWorld(seed=18).run(15)
        restored = restore_checkpoint(json.loads(json.dumps(checkpoint(world))))
        self.assertEqual(outcome_digest(restored), outcome_digest(world))
        for other in (world, restored):
            other.run(3)
        self.assertEqual(outcome_digest(restored), outcome_digest(world))


if __name__ == '__main__':
    unittest.main()
