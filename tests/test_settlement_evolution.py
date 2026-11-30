"""v1.0 Stage 2: settlements that grow, decline, specialize, found others and are abandoned.

An evolving world reviews each settlement once a year from what happened to it.
Scenarios are set up by moving people and goods between settlements or by
changing the land, never by adding anything, and then the world runs on its own.
Every transition is recorded with its causes and consequences; founding moves
people, goods and coins rather than making them; an abandoned settlement stays
in the history; and saving, restoring and replaying give the same history.
"""
import json
import unittest

from eternia.benchmark import outcome_digest
from eternia.persistence import checkpoint, restore_checkpoint
from eternia.playable_session import PlayableSession
from eternia.settlement_evolution import ROAD, evolve, is_open
from eternia.society import SocietyWorld
from eternia.world_config import WorldConfig

CONFIG = WorldConfig(settlements=5, people=30)
WOLFFORD, FERNGATE, MARSHSTEAD, SALTMERE, REDBY = range(5)  # seed 42: fertile, mining, forest, forest, mixed


def world(seed=42, config=CONFIG):
    return SocietyWorld(seed=seed, config=config)


def move(world, resource, amount, source, destination):
    """Goods or people carried from one settlement to another for a scenario: nothing is created."""
    source, destination = world.settlements[source], world.settlements[destination]
    setattr(source, resource, getattr(source, resource) - amount)
    setattr(destination, resource, getattr(destination, resource) + amount)


def history(world, kind=None, town=None):
    return [e for e in world.settlement_history if (kind is None or e['kind'] == kind)
            and (town is None or e['settlement'] == town)]


class GrowthAndDeclineTests(unittest.TestCase):
    def test_a_fertile_settlement_with_land_to_spare_keeps_growing(self):
        w = world()
        move(w, 'population', 70, WOLFFORD, MARSHSTEAD)  # people who settled elsewhere: room to grow at home
        start, path = w.settlements[WOLFFORD].population, []
        for _ in range(15):
            w.run(1)
            path.append(w.settlements[WOLFFORD].population)
        self.assertEqual(path, sorted(path))  # it never fell back
        self.assertGreaterEqual(path[-1], start * 1.08)
        self.assertEqual(w.settlement_records[WOLFFORD]['distress'], 0)
        self.assertEqual(history(w, 'abandoned'), [])

    def test_a_settlement_with_too_little_land_declines(self):
        w = world()
        start = w.settlements[FERNGATE].population  # 142 people on mining land that feeds about 99
        w.run(6)
        self.assertLess(w.settlements[FERNGATE].population, start)
        (decline,) = history(w, 'declined', FERNGATE)[:1]
        self.assertGreaterEqual(decline['causes']['years_of_hunger'], 1)
        self.assertLess(decline['consequences']['population'], decline['consequences']['previous'])


class FoundingTests(unittest.TestCase):
    def prosperous(self):
        """Wolfford has filled its land; food and wood from its neighbors make it rich enough to found another."""
        w = world()
        move(w, 'food', 100., MARSHSTEAD, WOLFFORD)
        move(w, 'food', 40., FERNGATE, WOLFFORD)
        move(w, 'wood', 10., MARSHSTEAD, WOLFFORD)
        return w

    def test_a_prosperous_crowded_settlement_founds_another_and_nothing_is_created(self):
        w = self.prosperous()
        totals, people = w.resource_totals(), sum(s.population for s in w.settlements)
        named, consumed = len(w.agents), dict(w.ledger['consumed'])
        frontier = len(w.frontier)
        evolve(w)  # the year's review
        (founded,) = history(w, 'founded')
        colony = w.settlements[-1]
        self.assertEqual((colony.id, founded['settlement']), (5, 5))
        self.assertEqual(founded['causes']['parent_name'], 'Wolfford')
        self.assertEqual(founded['causes']['leader'], 'Aldric of Wolfford')  # the most willing to go
        leader = next(a for a in w.agents if a.name == 'Aldric of Wolfford')
        self.assertEqual(leader.home, colony.id)
        self.assertEqual(colony.population, founded['consequences']['settlers'] + 1)
        self.assertEqual(sum(s.population for s in w.settlements), people)  # people moved, none appeared
        self.assertEqual(len(w.agents), named)
        self.assertEqual(len(w.frontier), frontier - 1)
        road = w.links[-1]
        self.assertEqual({road['a'], road['b']}, {WOLFFORD, colony.id})
        after = w.resource_totals()
        for resource in ('food', 'coins'):
            self.assertAlmostEqual(after[resource], totals[resource])
        for resource, used in ROAD.items():  # the road's materials, and nothing else, are used up
            self.assertAlmostEqual(after[resource], totals[resource] - used)
            self.assertAlmostEqual(w.ledger['consumed'][resource], consumed[resource] + used)
        w._assert_invariants()
        self.assertIn(colony.id, w.market_prices)
        observation = w.observe(leader.id)
        self.assertEqual(observation['settlement']['name'], colony.name)
        self.assertIn(WOLFFORD, [n['id'] for n in observation['neighbors']])
        w.run(2)  # and the new settlement lives on under the ordinary rules
        self.assertTrue(is_open(w, colony.id))

    def test_without_a_willing_leader_or_spare_wealth_nobody_goes(self):
        w = self.prosperous()
        for person in w.agents:
            person.openness = min(person.openness, .5)
        evolve(w)
        self.assertEqual(history(w, 'founded'), [])
        w = world()  # crowded, but not rich enough
        evolve(w)
        self.assertEqual(history(w, 'founded'), [])


class AbandonmentTests(unittest.TestCase):
    def doomed(self):
        """Saltmere's people have mostly left for Ferngate and its fields have failed: what is left cannot feed it."""
        w = world()
        saltmere = w.settlements[SALTMERE]
        move(w, 'population', saltmere.population - 18, SALTMERE, FERNGATE)
        move(w, 'food', saltmere.food, SALTMERE, FERNGATE)
        saltmere.farmland = 4.
        return w

    def test_an_unsustainable_settlement_is_abandoned_and_stays_in_history(self):
        w = self.doomed()
        named = [a.id for a in w.agents if a.home == SALTMERE]
        w.run(5)
        saltmere = w.settlements[SALTMERE]
        (abandoned,) = history(w, 'abandoned', SALTMERE)
        self.assertGreaterEqual(abandoned['causes']['years_of_hunger'], 3)
        self.assertEqual(abandoned['consequences']['destination_name'], 'Ferngate')
        self.assertFalse(is_open(w, SALTMERE))
        self.assertEqual((saltmere.population, saltmere.food, saltmere.treasury), (0, 0., 0.))
        self.assertIn(saltmere, w.settlements)  # still on the map
        self.assertEqual(w.snapshots[-1]['settlements'][SALTMERE]['population'], 0)
        self.assertTrue(any(e['kind'] == 'abandoned' for e in w.export()['settlement_history']))
        self.assertTrue(all(a.home != SALTMERE for a in w.agents if a.id in named))
        self.assertFalse(any(p for p in saltmere.permissions.values()))
        for person in w.agents:  # nobody sees it as a place to trade with or move to
            self.assertNotIn(SALTMERE, [n['id'] for n in w.observe(person.id)['neighbors']])
        self.assertFalse(w.regional_migration_open(SALTMERE))
        before = saltmere.population
        w.run(2)
        self.assertEqual(w.settlements[SALTMERE].population, before)  # nobody is born in an empty place
        w._assert_invariants()


class RecordTests(unittest.TestCase):
    def test_every_transition_names_its_causes_and_consequences(self):
        w = world()
        w.run(12)
        self.assertTrue(w.settlement_history)
        for entry in w.settlement_history:
            self.assertEqual(set(entry), {'tick', 'year', 'settlement', 'name', 'kind', 'summary', 'causes',
                                          'consequences'})
            self.assertTrue(entry['causes'] and entry['consequences'] and entry['summary'])
        kinds = {e['kind'] for e in w.settlement_history}
        self.assertTrue({'specialized', 'declined'} <= kinds)
        told = [e for e in w.events if e['kind'] == 'settlement']
        self.assertEqual(len(told), sum(e['kind'] != 'emigration' for e in w.settlement_history))

    def test_evolution_can_be_switched_off_and_the_three_towns_never_evolve(self):
        still = world(config=WorldConfig(settlements=5, people=30, evolution=False)).run(6)
        self.assertFalse(hasattr(still, 'settlement_history') and still.settlement_history)
        self.assertEqual(still.frontier, [])
        standard = SocietyWorld(seed=42).run(3)
        self.assertFalse(getattr(standard, 'evolution', False))
        self.assertNotIn('settlement_history', standard.export())


class HistoryTests(unittest.TestCase):
    NATURAL = None

    @classmethod
    def natural(cls):
        if cls.NATURAL is None:
            cls.NATURAL = world().run(FOUNDING_YEAR + 1)
        return cls.NATURAL

    def test_a_settlement_founds_another_on_its_own(self):
        w = self.natural()
        (founded,) = history(w, 'founded')[:1]
        self.assertEqual((founded['year'], founded['causes']['parent_name'], founded['name']), NATURAL_FOUNDING)

    def test_saving_restoring_and_replaying_give_the_same_history(self):
        w = world().run(FOUNDING_YEAR - 2)
        restored = restore_checkpoint(json.loads(json.dumps(checkpoint(w))))
        for other in (w, restored):
            other.run(3)  # through the founding
        self.assertEqual(outcome_digest(restored), outcome_digest(w))
        self.assertTrue(history(w, 'founded'))
        session = PlayableSession.start('Ilsa', seed=42, config=CONFIG, years=FOUNDING_YEAR - 1)
        for _ in range(8):
            session.act()
        self.assertTrue(history(session.world, 'founded'))
        replayed = PlayableSession.replay(json.loads(json.dumps(session.input_history())))
        self.assertEqual(outcome_digest(replayed.world), outcome_digest(session.world))

    def test_different_seeds_write_different_histories(self):
        stories = {}
        for seed in (3, 42, 99):
            w = world(seed=seed).run(30)
            stories[seed] = tuple((e['year'], e['kind'], e['name']) for e in w.settlement_history
                                  if e['kind'] != 'emigration')
            self.assertTrue(stories[seed])
        self.assertEqual(len(set(stories.values())), 3)  # each seed's settlements had a story of their own


FOUNDING_YEAR = 24
NATURAL_FOUNDING = (24, 'Redby', 'Thornby')

if __name__ == '__main__':
    unittest.main()
