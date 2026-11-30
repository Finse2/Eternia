"""v1.0 Stage 2: checkpoints and played sessions from v1.0 Stage 1 are brought forward, not refused.

The fixtures are real Stage 1 checkpoints, written by commit e071edc: seed 42's
three towns at year 8, and seed 5's four founded settlements at year 9, after two
of its named people had died. With them is the outcome each reached three years
later under Stage 1, and a session played in the founded world with the outcome
its inputs gave. Stage 2 stores long histories differently (the knowledge of the
dead in an archive, compact snapshots) and adds settlement evolution, which a
Stage 1 world never had; a migrated world must go on exactly as Stage 1 would have.
"""
import gzip
import json
import platform
import unittest
from hashlib import sha256
from pathlib import Path

from eternia.benchmark import outcome_digest
from eternia.persistence import MIGRATIONS, _stable_bytes, checkpoint, restore_checkpoint
from eternia.playable_session import PlayableSession
from eternia.world_config import WorldConfig

FIXTURES = Path(__file__).parent / 'fixtures' / 'v1_0_stage_1'
EXPECTED = json.loads((FIXTURES / 'expected.json').read_text(encoding='utf-8'))
STAGE_1 = 'e071edc2e3cec3fdeae9811d3c7e9cb0a5ef11a0'


def stage_1_checkpoint(name):
    with gzip.open(FIXTURES / f'{name}.checkpoint.json.gz', 'rb') as stream:
        return json.loads(stream.read().decode('utf-8'))


def resealed(data, **manifest):
    """The same checkpoint with its manifest changed and its checksum made to match again."""
    payload = json.loads(json.dumps(data['payload']))
    payload['manifest'].update(manifest)
    return dict(format=data['format'], sha256=sha256(_stable_bytes(payload)).hexdigest(), payload=payload)


WRITTEN_BY = stage_1_checkpoint('society-42-year-8')['payload']['manifest']['python']
SAME_PYTHON = WRITTEN_BY.split('.')[:2] == platform.python_version().split('.')[:2]


@unittest.skipUnless(SAME_PYTHON, f'the Stage 1 checkpoints were written by Python {WRITTEN_BY}')
class StageOneCheckpointTests(unittest.TestCase):
    def test_a_stage_1_checkpoint_goes_on_exactly_as_stage_1_did(self):
        self.assertEqual(EXPECTED['source_revision'], STAGE_1)
        for name, expected in sorted(EXPECTED['checkpoints'].items()):
            with self.subTest(name):
                world = restore_checkpoint(stage_1_checkpoint(name))
                self.assertEqual(world.tick, expected['tick'])
                world.run(expected['continue_years'])
                self.assertEqual(outcome_digest(world), expected['digest'])

    def test_a_migrated_world_is_stored_as_stage_2_stores_it(self):
        world = restore_checkpoint(stage_1_checkpoint('founded-5-4x20-year-9'))
        living = {a.id for a in world.agents}
        self.assertEqual(len(world.knowledge_archive), 2)  # the two who had died
        self.assertTrue(set(world.knowledge) <= living)
        self.assertTrue(all(e['claims'] for e in world.knowledge_archive))
        self.assertTrue(all('work_order_count' in snap for snap in world.snapshots))
        self.assertEqual(world.world_config, dict(settlements=4, people=20, evolution=False))
        self.assertFalse(world.evolution)  # a Stage 1 world never evolved, and does not start now
        self.assertEqual((world.frontier, world.settlement_history), ([], []))
        world.run(1)
        self.assertNotIn('settlement_history', world.export())
        again = restore_checkpoint(json.loads(json.dumps(checkpoint(world))))  # saved now as Stage 2
        for other in (world, again):
            other.run(1)
        self.assertEqual(outcome_digest(again), outcome_digest(world))
        standard = restore_checkpoint(stage_1_checkpoint('society-42-year-8'))
        self.assertIsNone(getattr(standard, 'world_config', None))
        self.assertEqual(standard.knowledge_archive, [])

    def test_only_a_known_release_written_from_clean_source_is_migrated(self):
        self.assertIn(STAGE_1, MIGRATIONS)
        data = stage_1_checkpoint('society-42-year-8')
        for change in (dict(source_revision='0' * 40), dict(source_worktree_dirty=True),
                       dict(source_revision=None)):
            with self.subTest(change), self.assertRaisesRegex(ValueError, 'exact simulation source version'):
                restore_checkpoint(resealed(data, **change))
        tampered = json.loads(json.dumps(data))
        tampered['payload']['manifest']['seed'] = 7
        with self.assertRaisesRegex(ValueError, 'checksum'):
            restore_checkpoint(tampered)


class StageOneReplayTests(unittest.TestCase):
    def test_a_session_played_in_stage_1_replays_to_the_same_history(self):
        played = EXPECTED['played']
        self.assertEqual(played['inputs']['settings']['config'], dict(settlements=4, people=20))
        session = PlayableSession.replay(json.loads(json.dumps(played['inputs'])))
        self.assertFalse(session.world.evolution)
        self.assertEqual(outcome_digest(session.world), played['digest'])

    def test_a_configuration_recorded_before_evolution_means_none(self):
        self.assertFalse(WorldConfig.from_dict(dict(settlements=4, people=20)).evolution)
        self.assertTrue(WorldConfig(4, 20).evolution)  # a new world evolves
        self.assertTrue(WorldConfig.from_dict(WorldConfig(4, 20).to_dict()).evolution)
        with self.assertRaises(ValueError):
            WorldConfig.from_dict(dict(settlements=4, people=20, evolution='yes'))


if __name__ == '__main__':
    unittest.main()
