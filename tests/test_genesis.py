"""v1.0 Stage 1: World Genesis.

A world configuration says how many settlements and named people a society
starts with, and the seed decides the rest: where the settlements lie, their
land, stocks and roads, and who lives there doing what. The same seed and
configuration found the same world and the same history; different seeds found
different worlds; every founded world keeps the world's invariants; and a
player can join one, save it, load it and replay it. Without a configuration a
society is the three-town world it always was.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eternia import interface
from eternia.benchmark import history_digest, run_benchmark
from eternia.persistence import checkpoint, restore_checkpoint
from eternia.playable_session import PlayableSession
from eternia.society import SocietyWorld
from eternia.web import Game
from eternia.world_config import WorldConfig
from eternia.world_genesis import found

ROOT = Path(__file__).resolve().parent.parent


def founding(world):
    """Everything a world starts with that genesis decides."""
    return json.dumps(dict(
        settlements=[s.public_state() | {'aether': s.aether} for s in world.settlements],
        people=[dict(name=a.name, home=a.home, role=a.role, goal=a.goal, inventory=a.inventory, skills=a.skills,
                     age=a.age, curiosity=a.curiosity, ambition=a.ambition, openness=a.openness) for a in world.agents],
        links=world.links, seams=world.mineral_reserves), sort_keys=True)


def connected(world):
    reached, frontier = {0}, [0]
    while frontier:
        town = frontier.pop()
        for link in world.links:
            if town in (link['a'], link['b']):
                other = link['b'] if town == link['a'] else link['a']
                if other not in reached:
                    reached.add(other)
                    frontier.append(other)
    return reached == {s.id for s in world.settlements}


class ConfigurationTests(unittest.TestCase):
    def test_a_configuration_is_checked_and_travels_as_plain_data(self):
        config = WorldConfig(settlements=5, people=30)
        self.assertEqual(WorldConfig.from_dict(config.to_dict()), config)
        for wrong in (dict(settlements=2, people=18), dict(settlements=8, people=50), dict(settlements=3, people=17),
                      dict(settlements=3, people=51), dict(settlements=7, people=20), dict(settlements=4.0, people=20)):
            with self.assertRaises(ValueError):
                WorldConfig(**wrong)
        with self.assertRaises(ValueError):
            WorldConfig.from_dict(dict(settlements=3, people=18, towns=3))
        with self.assertRaises(ValueError):
            SocietyWorld(seed=1, config='five towns')

    def test_without_a_configuration_the_world_is_the_three_towns_it_always_was(self):
        world = SocietyWorld(seed=42)
        self.assertEqual([s.name for s in world.settlements], ['Rivermark', 'Highfen', 'Deepwood'])
        self.assertEqual(len(world.agents), 18)
        self.assertFalse(hasattr(world, 'world_config'))
        self.assertNotIn('world_config', world.provenance)
        self.assertEqual(world.mineral_reserves, {0: 40., 1: 350., 2: 65.})


class GenesisTests(unittest.TestCase):
    def test_the_same_seed_and_configuration_found_the_same_world_and_history(self):
        config = WorldConfig(settlements=5, people=30)
        first, second = SocietyWorld(seed=11, config=config), SocietyWorld(seed=11, config=config.to_dict())
        self.assertEqual(founding(first), founding(second))
        first.run(3)
        second.run(3)
        self.assertEqual(history_digest(first), history_digest(second))

    def test_different_seeds_found_meaningfully_different_worlds(self):
        config = WorldConfig(settlements=5, people=30)
        worlds = [SocietyWorld(seed=seed, config=config) for seed in (1, 2, 3)]
        names = [tuple(s.name for s in w.settlements) for w in worlds]
        places = [tuple((s.x, s.y) for s in w.settlements) for w in worlds]
        landscapes = [tuple(w.founding.values()) for w in worlds]
        trades = [tuple(sorted(Counter(a.role for a in w.agents).items())) for w in worlds]
        for values in (names, places, trades):
            self.assertEqual(len(set(values)), 3)
        self.assertGreater(len(set(landscapes)), 1)
        self.assertNotEqual(founding(worlds[0]), founding(SocietyWorld(seed=1, config=WorldConfig(5, 31))))

    def test_every_founded_world_is_whole_and_keeps_the_invariants(self):
        for settlements, people in ((3, 18), (4, 24), (5, 30), (6, 40), (7, 50), (7, 21)):
            for seed in (3, 42, 99):
                config = WorldConfig(settlements=settlements, people=people)
                world = SocietyWorld(seed=seed, config=config)
                self.assertEqual((len(world.settlements), len(world.agents)), (settlements, people))
                self.assertEqual(len({s.name for s in world.settlements}), settlements)
                self.assertEqual(len({a.name for a in world.agents}), people)
                homes = Counter(a.home for a in world.agents)
                self.assertTrue(all(homes[s.id] >= 3 for s in world.settlements))
                self.assertTrue(connected(world))  # every settlement reaches every other by road
                for town in world.settlements:  # each lies within a merchant's reach of another
                    self.assertTrue(any(other.id != town.id and ((town.x - other.x) ** 2 + (town.y - other.y) ** 2) ** .5
                                        <= 38 for other in world.settlements))
                self.assertTrue({'fertile', 'mining', 'forest'} <= set(world.founding.values()))
                self.assertEqual(world.institutions, [])  # no predetermined organizations or agreements
                self.assertEqual(world.routes, [])
                world._assert_invariants()
                world.run(1)  # a year of history, every cycle checking the invariants
                world._assert_invariants()

    def test_founding_is_drawn_apart_from_the_simulation_and_is_plain_data(self):
        config = WorldConfig(settlements=4, people=24)
        plan = found(config, 5)
        self.assertEqual(found(config, 5), plan)
        json.dumps(plan)  # nothing but plain data
        world = SocietyWorld(seed=5, config=config)
        self.assertEqual(world.world_config, config.to_dict())
        self.assertEqual(world.provenance['world_config'], config.to_dict())
        self.assertEqual(restore_checkpoint(json.loads(json.dumps(checkpoint(world)))).world_config, config.to_dict())


class PlayerEntryTests(unittest.TestCase):
    def test_a_player_joins_a_founded_world_and_it_saves_loads_and_replays(self):
        config = WorldConfig(settlements=4, people=24)
        session = PlayableSession.start('Ilsa', seed=8, config=config, years=1)
        world = session.world
        self.assertEqual(session.person.home, world.settlements[0].id)  # the first settlement by default
        self.assertTrue(session.options())
        for _ in range(3):
            session.act()
        state = interface.state(session)
        self.assertEqual(state['character']['town'], world.settlements[0].name)
        history = json.loads(json.dumps(session.input_history()))
        self.assertEqual(history['settings']['config'], config.to_dict())
        replayed = PlayableSession.replay(history)
        self.assertEqual(history_digest(replayed.world), history_digest(world))
        with tempfile.TemporaryDirectory() as folder:
            loaded = PlayableSession.load(session.save(Path(folder) / 'w.json'))
        for other in (loaded, session):
            other.act()
        self.assertEqual(history_digest(loaded.world), history_digest(session.world))
        named = PlayableSession.start('Ilsa', world.settlements[2].name, seed=8, config=config)
        self.assertEqual(named.person.home, 2)

    def test_the_browser_founds_a_world_from_the_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Game(PlayableSession.start('Ilsa'), folder)
            version = game.view()['version']
            started = game.new(version, 'Ilsa', '', 21, 'balanced', 0, 6, 0)
            world = game.session.world
            self.assertTrue(started['started'])
            self.assertEqual((len(world.settlements), len(world.agents) - 1), (6, 36))  # six each, and the player
            self.assertEqual(started['state']['character']['town'], world.settlements[0].name)
            with self.assertRaises(ValueError):
                game.new(game.view()['version'], 'Ilsa', '', 21, 'balanced', 0, 9, 0)

    def test_the_terminal_founds_a_world_from_the_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([sys.executable, 'main.py', '--society', '--settlements', '4', '--people', '20',
                                     '--seed', '3', '--years', '1', '--output', folder], cwd=ROOT,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads((Path(folder) / 'history.json').read_text(encoding='utf-8'))
            self.assertEqual(len(data['snapshots'][-1]['settlements']), 4)
            refused = subprocess.run([sys.executable, 'main.py', '--labor-experiment', '--settlements', '4'],
                                     cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(refused.returncode, 0)


class BenchmarkTests(unittest.TestCase):
    def test_a_benchmark_measures_cost_and_checks_consistency(self):
        data = run_benchmark(seed=4, config=WorldConfig(settlements=3, people=18), milestones=(1, 2))
        self.assertEqual([row['years'] for row in data['milestones']], [1, 2])
        for row in data['milestones']:
            self.assertGreater(row['checkpoint_bytes'], 0)
            self.assertTrue(row['checkpoint_restores_identically'])
        self.assertEqual(data['consistency'], {'same_seed_same_history': True, 'resumed_matches_uninterrupted': True})
        with self.assertRaises(ValueError):
            run_benchmark(milestones=(0,))


if __name__ == '__main__':
    unittest.main()
