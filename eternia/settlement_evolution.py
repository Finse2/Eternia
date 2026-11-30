"""v1.0 Stage 2: settlements that grow, decline, specialize, found others and are abandoned.

Once a year, after the harvest, eating and the year's births and deaths, each
settlement of an evolving world (``WorldConfig(evolution=True)``) is reviewed from
what actually happened to it:

- **Distress.** A year in which its food ran out (what is left in store would
  not feed a tenth of its people) is a year of distress. In such a year some of them leave for a settlement
  the road reaches that has room and food to spare (``EMIGRATION``); if none has,
  they stay and suffer.
- **Abandonment.** A small settlement (``ABANDON_AT`` people or fewer) in distress
  for ``DISTRESS_YEARS`` years running is given up: its people, stores, coins and
  named residents go to the neighbor best able to take them, and it is closed to
  trade and settlement. It stays on the map and in the history, empty.
- **Founding.** A settlement that has filled the land it farms, and has food,
  materials and coins to spare, founds another when one of its named people is
  willing to lead (openness ``LEADER_OPENNESS``): settlers, provisions, wood,
  iron and coins go to an unsettled site within reach (the world's frontier),
  and a road is built to it, which consumes its materials.
- **Character.** What the settlement produced last year for each of its people,
  against the region, makes it a mining or timber settlement (half as much
  again as the region, until it falls below 1.3 times), a farming one (food 15%
  above, until below 5%), or mixed; a change that lasts two years is recorded.
- **Growth and decline.** A rise or fall of a quarter since the last recorded
  change is recorded, with what lay behind it.

Every transition goes into ``world.settlement_history`` with its causes and its
consequences, and into the events. Nothing here creates goods, coins or people:
everyone and everything moved comes from somewhere and is accounted for, land
on the frontier is counted in the world's totals from the start, and road
materials are recorded as consumed. Nothing is scripted or random: the same
world evolves the same way, and nothing guarantees a settlement succeeds.
"""
from copy import deepcopy
import math

from .market import coverage, next_price, target_price
from .model import Settlement
from .world_genesis import APART, TERRAIN

GOODS = ('food', 'wood', 'iron')
EMIGRATION = .08         # share of people who leave in a year of distress, if anywhere can take them
ABANDON_AT = 20          # people a settlement in lasting distress is given up at or below
DISTRESS_YEARS = 3       # years of distress running before a small settlement is given up
FOUNDING_REACH = 34.     # how far a founding party will go
FOUNDING_GAP = 12        # years between foundings from the same settlement
FOUNDING_AGE = 20        # years a founded settlement stands before it founds another
FOUNDING_MINIMUM = 60    # people a settlement needs before it can spare settlers
CROWDED = .1             # room left on the land (as a share of what it can feed) below which it is crowded
LEADER_OPENNESS = .55    # how open to new things a named person must be to lead settlers
MAX_SETTLEMENTS = 10     # settlements a world can hold, abandoned ones included
SETTLERS = (.15, 15, 40)  # share of the people who go, and the fewest and most
PROVISIONS = 1.          # food each settler takes, a year's eating
SUPPLIES = dict(wood=30., iron=3., coins=40.)  # what the settlement gives them besides
ROAD = dict(wood=10., iron=2.)  # what the road to the new settlement consumes
MILESTONE = .25          # change in people since the last recorded one that is recorded again
CHARACTERS = dict(iron='mining', wood='timber', food='farming')


def is_open(world, town_id):
    return world.settlement_records.get(town_id, {}).get('status', 'active') != 'abandoned'


def capacity(world, town):
    """The people the settlement's land can feed, as the yearly demography reckons it."""
    labor = world.settlement_policies()[town.id]['communal_labor']
    return town.farmland * town.fertility * (1 + .16 * town.farming_level) * (1 + .5 * labor)


def _record(world, town, kind, summary, causes, consequences):
    entry = dict(tick=world.tick, year=world.year, settlement=town.id, name=town.name, kind=kind,
                 summary=summary, causes=causes, consequences=consequences)
    world.settlement_history.append(entry)
    world._event('settlement', summary, town.name, settlement_change=kind, settlement_id=town.id)
    return entry


def _roads(world, town_id):
    """Settlements one road away, open and passable."""
    out = []
    for link in world.links:
        if town_id in (link['a'], link['b']) and world._accessible(link):
            other = link['b'] if link['a'] == town_id else link['a']
            if is_open(world, other):
                out.append(other)
    return sorted(set(out))


def _character(world, town, current=None):
    """Farming, timber, mining or mixed: what the settlement produced last year for each of its people,
    against the region as a whole. Everyone eats, so it is what a place makes more of than others that marks it."""
    production = world.market_production or {}
    towns = [s for s in world.settlements if is_open(world, s.id) and production.get(s.id)]
    people = sum(max(1, s.population) for s in towns)
    if not production.get(town.id) or not people:
        return 'idle', {good: 0. for good in GOODS}
    ratios = {}
    for good in GOODS:
        regional = sum(max(0., production[s.id].get(good, 0.)) for s in towns) / people
        here = max(0., production[town.id].get(good, 0.)) / max(1, town.population)
        ratios[good] = round(here / regional, 3) if regional > 0 else 0.
    # A settlement takes a character at a clear margin and keeps it until it falls well below,
    # so a good or bad harvest does not change what kind of place it is.
    keep = lambda kind, enter, leave: ratios[kind] >= (leave if current == CHARACTERS[kind] else enter)
    if keep('iron', 1.5, 1.3):
        return 'mining', ratios
    if keep('wood', 1.5, 1.3):
        return 'timber', ratios
    if keep('food', 1.15, 1.05):
        return 'farming', ratios
    return 'mixed', ratios


def _move_people(world, people, destination):
    """Named people go to live in another settlement, leaving their local organizations and offers."""
    for person in people:
        for institution in world.institutions:
            institution.members.discard(person.id)
        world.offers[:] = [o for o in world.offers if o['actor'] != person.id]
        person.home = destination.id


def evolve(world):
    """The year's review of every settlement; see the module's description."""
    records = world.settlement_records
    for town in sorted(world.settlements, key=lambda s: s.id):
        if not is_open(world, town.id):
            continue
        record = records.setdefault(town.id, dict(status='active', founded=None, parent=None, population=town.population,
                                                  milestone=town.population, distress=0, character=None,
                                                  pending=None, last_founding=None))
        # A year of distress: the year's food ran out (the stores hold less than a tenth of the people's needs).
        distressed = town.food < .1 * town.population
        record['distress'] = record['distress'] + 1 if distressed else 0
        if distressed:
            _emigrate(world, town)
        _note_character(world, town, record)
        _note_change(world, town, record)
    for town in sorted(world.settlements, key=lambda s: s.id):
        record = records.get(town.id)
        if record and is_open(world, town.id) and record['distress'] >= DISTRESS_YEARS and town.population <= ABANDON_AT:
            _abandon(world, town, record)
    _resettle_stragglers(world)
    founder = next((plan for plan in (_founding_plan(world, town) for town in
                                      sorted(world.settlements, key=lambda s: (-s.population, s.id))) if plan), None)
    if founder:
        _found(world, *founder)
    for town in world.settlements:
        if is_open(world, town.id):
            records[town.id]['population'] = town.population


def _emigrate(world, town):
    leaving = max(1, round(town.population * EMIGRATION))
    if town.population - leaving < 1:
        return
    best = None
    for other_id in _roads(world, town.id):
        other = world.settlements[other_id]
        room = capacity(world, other) * .93 - other.population
        if room >= leaving and other.food >= (other.population + leaving):
            key = (other.food / max(1, other.population), -other.id)
            if best is None or key > best[0]:
                best = (key, other)
    if best is None:
        return
    destination = best[1]
    town.population -= leaving
    destination.population += leaving
    world.settlement_history.append(dict(
        tick=world.tick, year=world.year, settlement=town.id, name=town.name, kind='emigration',
        summary=f'{leaving} people left {town.name} for {destination.name} in a year of hunger.',
        causes=dict(food_left=round(town.food, 2), population=town.population + leaving),
        consequences=dict(people=leaving, destination=destination.id, destination_name=destination.name)))


def _note_character(world, town, record):
    character, shares = _character(world, town, record['character'])
    if character == record['character']:
        record['pending'] = None
        return
    if record['character'] is None:
        record['character'] = character  # the first year sets it without a change to tell of
        return
    if record['pending'] != character:
        record['pending'] = character  # a change must last two years
        return
    previous, record['character'], record['pending'] = record['character'], character, None
    policy = world.settlement_policies()[town.id].get('specialization')
    _record(world, town, 'specialized', f'{town.name} became a {character} settlement (it had been {previous}).',
            causes=dict(output_against_the_region=shares, council_specialization=policy,
                        posted_prices=dict(world.market_prices.get(town.id, {}))),
            consequences=dict(character=character, previous=previous))


def _note_change(world, town, record):
    milestone = record['milestone']
    if town.population >= milestone * (1 + MILESTONE):
        room = round(max(0., capacity(world, town) * .93 - town.population), 1)
        _record(world, town, 'grew', f'{town.name} grew to {town.population} people, from {milestone}.',
                causes=dict(food_in_store=round(town.food, 1), room_on_the_land=room,
                            farming_level=town.farming_level),
                consequences=dict(population=town.population, previous=milestone))
        record['milestone'] = town.population
    elif town.population <= milestone * (1 - MILESTONE):
        _record(world, town, 'declined', f'{town.name} fell to {town.population} people, from {milestone}.',
                causes=dict(years_of_hunger=record['distress'], food_in_store=round(town.food, 1),
                            mineral_seam_left=round(world.mineral_reserves.get(town.id, 0.), 1),
                            accessible=dict(town.deposits)),
                consequences=dict(population=town.population, previous=milestone))
        record['milestone'] = town.population


def _abandon(world, town, record):
    """Everyone and everything goes to the neighbor best able to take them; the settlement stays, empty."""
    candidates = _roads(world, town.id) or sorted(
        (s.id for s in world.settlements if s.id != town.id and is_open(world, s.id)),
        key=lambda i: math.hypot(world.settlements[i].x - town.x, world.settlements[i].y - town.y))[:1]
    if not candidates:
        return  # the last settlement standing is never given up
    destination = max((world.settlements[i] for i in candidates),
                      key=lambda s: (s.food / max(1, s.population), -s.id))
    for order in world.work_orders:  # its open jobs close first, and their wages go back to whoever paid them
        if order['status'] == 'open' and order['settlement'] == town.id:
            world.refund_order(order, 'expired')
    people = [a for a in world.agents if a.home == town.id and not world.is_traveling(a.id)]
    goods = {r: getattr(town, r) for r in GOODS}
    moved = dict(people=town.population, named=[a.name for a in people], coins=round(town.treasury, 2),
                 **{r: round(v, 2) for r, v in goods.items()})
    destination.population += town.population
    town.population = 0
    for resource, amount in goods.items():
        setattr(destination, resource, getattr(destination, resource) + amount)
        setattr(town, resource, 0.)
    destination.treasury += town.treasury
    town.treasury = 0.
    _move_people(world, people, destination)
    for action in town.permissions:
        town.permissions[action] = False
    for other in world.settlements:
        other.relations.pop(town.id, None)
    town.relations.clear()
    for route in world.routes:
        if town.id in (route.get('exporter'), route.get('importer')) and route.get('status') in ('active', 'suspended'):
            route.update(active=False, status='cancelled')
    record.update(status='abandoned', abandoned=world.tick)
    _record(world, town, 'abandoned',
            f'{town.name} was abandoned after {record["distress"]} years of hunger; its last {moved["people"]} people '
            f'went to {destination.name}.',
            causes=dict(years_of_hunger=record['distress'], population=moved['people'],
                        mineral_seam_left=round(world.mineral_reserves.get(town.id, 0.), 1),
                        accessible=dict(town.deposits), farmland=town.farmland, fertility=town.fertility),
            consequences=dict(destination=destination.id, destination_name=destination.name, **moved))


def _resettle_stragglers(world):
    """Anyone who comes home to an abandoned settlement (a traveler turned back) moves on to an open one."""
    for person in sorted(world.agents, key=lambda a: a.id):
        if is_open(world, person.home) or world.is_traveling(person.id):
            continue
        town = world.settlements[person.home]
        open_towns = [s for s in world.settlements if is_open(world, s.id)]
        destination = min(open_towns, key=lambda s: (math.hypot(s.x - town.x, s.y - town.y), s.id))
        _move_people(world, [person], destination)
        if town.population >= 1:  # counted there on arriving
            town.population -= 1
        destination.population += 1
        world._event('settlement', f'{person.name} found {town.name} empty and moved on to {destination.name}.',
                     destination.name, person.name, settlement_change='resettled', settlement_id=destination.id)


def _founding_plan(world, town):
    """Whether the settlement can found another this year: who would lead, where, with what."""
    record = world.settlement_records.get(town.id, {})
    if len(world.settlements) >= MAX_SETTLEMENTS or not is_open(world, town.id) or town.population < FOUNDING_MINIMUM:
        return None
    if record.get('founded') is not None and world.year - record['founded'] < FOUNDING_AGE:
        return None
    if record.get('last_founding') is not None and world.year - record['last_founding'] < FOUNDING_GAP:
        return None
    land = capacity(world, town)
    room = (land * .93 - town.population) / max(1., land)
    if room > CROWDED:
        return None  # there is still land to grow on at home
    settlers = max(SETTLERS[1], min(SETTLERS[2], round(town.population * SETTLERS[0])))
    if (town.population - settlers < FOUNDING_MINIMUM // 2 or town.food < town.population * 1.2 + settlers * PROVISIONS
            or town.wood < SUPPLIES['wood'] or town.iron < SUPPLIES['iron'] or town.treasury < SUPPLIES['coins'] * 2):
        return None
    players = getattr(world, 'players', set())
    leaders = [a for a in world.agents if a.home == town.id and a.id not in players and not world.is_traveling(a.id)
               and getattr(a, 'openness', 0.) >= LEADER_OPENNESS and a.age <= 50]
    if not leaders:
        return None
    leader = max(leaders, key=lambda a: (a.openness, -a.id))
    sites = []
    for index, site in enumerate(world.frontier):
        distance = math.hypot(site['x'] - town.x, site['y'] - town.y)
        if distance > FOUNDING_REACH or any(math.hypot(site['x'] - s.x, site['y'] - s.y) < APART for s in world.settlements):
            continue
        quality = site['farmland'] * site['fertility'] / 100 + site['forest'] + site['ore'] - distance / 30
        sites.append((quality, -index, index))
    if not sites:
        return None
    _, _, index = max(sites)
    return town, index, leader, settlers, room


def _found(world, town, index, leader, settlers, room):
    site = world.frontier.pop(index)
    new_id = len(world.settlements)
    food = settlers * PROVISIONS
    colony = Settlement(new_id, site['name'], site['x'], site['y'], settlers, site['farmland'], site['fertility'],
                        site['forest'], site['ore'], site['aether'], food=food,
                        wood=SUPPLIES['wood'] - ROAD['wood'], iron=SUPPLIES['iron'] - ROAD['iron'],
                        treasury=SUPPLIES['coins'], founded=world.year)
    colony.deposits = dict(site['deposits'])
    town.population -= settlers
    town.food -= food
    town.wood -= SUPPLIES['wood']
    town.iron -= SUPPLIES['iron']
    town.treasury -= SUPPLIES['coins']
    for resource, amount in ROAD.items():  # the road's materials are used up building it
        world.ledger['consumed'][resource] += amount
    world.settlements.append(colony)
    world.mineral_reserves[new_id] = site['seam']
    if hasattr(world, 'initial_mineral_reserves'):
        world.initial_mineral_reserves[new_id] = site['seam']
    for other in world.settlements[:-1]:
        world.diplomacy[f'{other.id}:{new_id}'] = 0.
        world.diplomacy[f'{new_id}:{other.id}'] = 0.
    world._flows[new_id] = {kind: dict.fromkeys(GOODS, 0.) for kind in ('production', 'imports', 'exports')}
    world._migration[new_id] = {'in': 0, 'out': 0}
    kinds = {site['landscape'], world.founding_landscapes.get(town.id, 'mixed')}
    terrain = ('mountain' if 'mining' in kinds else
               'river' if site['fertility'] >= 1. and town.fertility >= 1. else 'upland')
    condition, capacity_, speed, risk = TERRAIN[terrain]
    road = dict(id=len(world.links), a=town.id, b=new_id, terrain=terrain,
                distance=math.hypot(town.x - colony.x, town.y - colony.y), condition=condition,
                capacity=capacity_, speed=speed, risk=risk, owner=None, closed=False)
    world.links.append(road)
    world.founding_landscapes[new_id] = site['landscape']
    posted, basis = {}, {}
    for resource in GOODS:  # the new market posts its first prices from what it holds
        cover = coverage(resource, **world.market_basis(new_id, resource))
        posted[resource] = next_price(resource, None, target_price(resource, cover))
        basis[resource] = round(cover, 4)
    world.market_prices[new_id], world.market_coverage[new_id] = posted, basis
    world.market_production[new_id] = None
    _move_people(world, [leader], colony)
    town.population -= 1  # the leader is one of the town's people too
    colony.population += 1
    parent = world.settlement_records[town.id]
    parent['last_founding'] = world.year
    world.settlement_records[new_id] = dict(status='active', founded=world.year, parent=town.id,
                                            population=colony.population, milestone=colony.population, distress=0,
                                            character=None, pending=None, last_founding=None)
    _record(world, colony, 'founded',
            f'{leader.name} led {settlers} people from {town.name} to found {colony.name} ({site["landscape"]} land); '
            f'{"an" if terrain[0] in "aeiou" else "a"} {terrain} road now joins them.',
            causes=dict(parent=town.id, parent_name=town.name, room_left_at_home=round(room, 3),
                        parent_population=town.population + settlers + 1, parent_food=round(town.food + food, 1),
                        parent_coins=round(town.treasury + SUPPLIES['coins'], 1), leader=leader.name,
                        leader_openness=round(leader.openness, 3)),
            consequences=dict(settlers=settlers, leader=leader.name, provisions=food, landscape=site['landscape'],
                              given=dict(SUPPLIES), road=dict(terrain=terrain, consumed=dict(ROAD),
                                                             distance=round(road['distance'], 1))))
