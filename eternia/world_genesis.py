"""v1.0 Stage 1: a founding world generated from a seed and a ``WorldConfig``.

Settlements are placed on the map one by one, each within a day's reach of one
already placed, and joined by roads along the way, so every settlement can
reach every other. Each takes a landscape: fertile lowland, a mining upland,
forest, or mixed country. The first three always take the first three, so every
region can feed itself, cut wood and mine iron somewhere, but in different
places, amounts and distances. The landscape sets the settlement's farmland,
fertility, forest, ore, the hidden Aether, its population, its stocks and the
material its people can gather, and the size of its mineral seam. Roads take
their terrain from the country they cross.

Named people are shared among the settlements by population, at least three
each. Every settlement's first six take the six occupations in a seeded order;
anyone beyond that follows the land (more farmers on fertile land, more miners
in the hills). Each person's goal, belongings and skills come from their
occupation, varied a little, and their traits and age are drawn at random.
Nobody starts in an organization, and no settlement starts with an agreement.

Everything here is drawn from its own random stream, seeded by the world seed
and the configuration, so founding a world does not move the simulation's own
random sequence, and the same seed and configuration found the same world.

Since v1.0 Stage 2 the map also has a frontier: unsettled sites within reach of
the settlements, each with its own land, forage and mineral seam, where a later
settlement may be founded. They are drawn from a stream of their own, so the
founding settlements and people are the same as before.
"""
import math
import random

from .world_config import PER_SETTLEMENT

LANDSCAPES = {
    # population, farmland, fertility, forest, ore, aether; accessible food, wood, iron; mineral seam
    'fertile': dict(population=(160, 220), farmland=(180., 240.), fertility=(1.1, 1.3), forest=(.15, .45),
                    ore=(.05, .2), aether=(.1, .3), deposits=((26., 36.), (6., 12.), (2., 6.)), seam=(30., 60.)),
    'mining': dict(population=(120, 170), farmland=(100., 140.), fertility=(.75, .9), forest=(.15, .35),
                   ore=(1.1, 1.5), aether=(.6, .9), deposits=((8., 14.), (6., 12.), (14., 22.)), seam=(250., 400.)),
    'forest': dict(population=(130, 170), farmland=(130., 170.), fertility=(.95, 1.1), forest=(.9, 1.2),
                   ore=(.08, .2), aether=(.35, .6), deposits=((16., 24.), (32., 46.), (2., 5.)), seam=(40., 80.)),
    'mixed': dict(population=(110, 160), farmland=(130., 180.), fertility=(.95, 1.15), forest=(.45, .8),
                  ore=(.35, .7), aether=(.2, .5), deposits=((18., 26.), (18., 28.), (6., 10.)), seam=(80., 180.)),
}
# The v0.6.1 road types: condition, capacity, speed and risk.
TERRAIN = {'river': (.80, 28., 18., .012), 'upland': (.65, 18., 12., .025), 'mountain': (.55, 12., 9., .045)}
# The v0.5 occupations: goal kind and the targets it may take, belongings (food, wood, iron, coins),
# skills besides foraging and trading, and the kind of organization they would rather join.
OCCUPATIONS = {
    'farmer': ('food', (10, 12, 14), (10, 2, 0, 20), ['woodcutting'], 'cooperative'),
    'miner': ('wealth', (50, 60, 70), (3, 0, 6, 12), ['mining'], 'guild'),
    'merchant': ('profit', (100, 120, 140), (6, 4, 2, 50), [], 'guild'),
    'builder': ('houses', (2, 3), (3, 8, 0, 28), ['carpentry', 'woodcutting'], 'cooperative'),
    'researcher': ('knowledge', (2,), (3, 2, 0, 25), ['woodcutting'], 'cooperative'),
    'councillor': ('influence', (10, 12, 14), (4, 2, 1, 35), ['woodcutting'], 'council'),
}
# How the land draws people beyond a settlement's first six.
CALLINGS = {
    'fertile': dict(farmer=3., builder=1., merchant=1., councillor=1., researcher=1., miner=.5),
    'mining': dict(miner=3., merchant=1.5, researcher=1., builder=1., councillor=1., farmer=.5),
    'forest': dict(builder=2.5, researcher=1.5, farmer=1., merchant=1., councillor=1., miner=.5),
    'mixed': dict(farmer=1., miner=1., merchant=1., builder=1., researcher=1., councillor=1.),
}
FIRST_PARTS = ('Ash', 'Bright', 'Cold', 'Elder', 'Fair', 'Fern', 'Gold', 'Grey', 'Hollow', 'Iron', 'Kings',
               'Long', 'Marsh', 'Mill', 'Oak', 'Red', 'Salt', 'Stone', 'Thorn', 'Wild', 'Willow', 'Wolf')
LAST_PARTS = ('bridge', 'by', 'dale', 'field', 'ford', 'gate', 'haven', 'holm', 'mere', 'moor', 'stead',
              'ton', 'well', 'wick', 'wood')
GIVEN_NAMES = ('Aldric', 'Edrin', 'Mara', 'Toren', 'Lyra', 'Aldren', 'Bryn', 'Cael', 'Dara', 'Eamon', 'Fenna',
               'Garet', 'Hesta', 'Idris', 'Jory', 'Kesta', 'Linnet', 'Maddox', 'Nerys', 'Osric', 'Perrin',
               'Quill', 'Rowan', 'Sabine', 'Tamsin', 'Ulric', 'Vesna', 'Wren', 'Yara', 'Zeb', 'Anwen', 'Bram',
               'Corin', 'Delia', 'Ewan', 'Fiora', 'Gideon', 'Hale', 'Isolde', 'Jarek')
REACH = (20., 32.)   # how far a new settlement lies from the one it grew near
APART = 16.          # no two settlements closer than this
MAP = (6., 94.)      # the region's bounds


def _between(rng, bounds, whole=False):
    low, high = bounds
    return rng.randint(low, high) if whole else round(rng.uniform(low, high), 2)


def _place(rng, count):
    """Settlement sites, each grown near an earlier one, and the roads that joined them."""
    while True:
        sites = [(round(rng.uniform(35., 65.), 1), round(rng.uniform(35., 65.), 1))]
        roads = []
        for index in range(1, count):
            for _ in range(200):
                anchor = rng.randrange(len(sites))
                angle, reach = rng.uniform(0, 2 * math.pi), rng.uniform(*REACH)
                x = round(sites[anchor][0] + reach * math.cos(angle), 1)
                y = round(sites[anchor][1] + reach * math.sin(angle), 1)
                if (MAP[0] <= x <= MAP[1] and MAP[0] <= y <= MAP[1]
                        and all(math.hypot(x - a, y - b) >= APART for a, b in sites)):
                    sites.append((x, y))
                    roads.append((anchor, index))
                    break
            else:
                break  # crowded out; start the map again
        if len(sites) == count:
            return sites, roads


def _name(rng, taken):
    while True:
        name = rng.choice(FIRST_PARTS) + rng.choice(LAST_PARTS)
        if name not in taken:
            taken.add(name)
            return name


def found(config, seed):
    """The founding settlements, roads, mineral seams and named people, as plain data."""
    rng = random.Random(f'eternia-genesis:{seed}:{config.settlements}:{config.people}')
    sites, roads = _place(rng, config.settlements)
    kinds = ['fertile', 'mining', 'forest']
    rng.shuffle(kinds)  # which site is which
    kinds += [rng.choice(('fertile', 'mining', 'forest', 'mixed')) for _ in range(config.settlements - 3)]
    taken, settlements, seams = set(), [], {}
    for identity, ((x, y), kind) in enumerate(zip(sites, kinds)):
        land = LANDSCAPES[kind]
        population = _between(rng, land['population'], whole=True)
        settlements.append(dict(
            id=identity, name=_name(rng, taken), landscape=kind, x=x, y=y, population=population,
            farmland=_between(rng, land['farmland']), fertility=_between(rng, land['fertility']),
            forest=_between(rng, land['forest']), ore=_between(rng, land['ore']), aether=_between(rng, land['aether']),
            food=round(population * .75, 2), wood=round(40. * rng.uniform(.7, 1.3), 1),
            iron=round(12. * rng.uniform(.6, 1.4), 1), treasury=round(120. * rng.uniform(.75, 1.25), 1),
            deposits=dict(zip(('food', 'wood', 'iron'), (_between(rng, d) for d in land['deposits'])))))
        seams[identity] = round(rng.uniform(*land['seam']), 1)
    # A few more roads between settlements already close, beyond those they were founded along.
    joined = {tuple(sorted(r)) for r in roads}
    for a in range(len(sites)):
        for b in range(a + 1, len(sites)):
            if (a, b) not in joined and math.dist(sites[a], sites[b]) <= REACH[1] and rng.random() < .4:
                roads.append((a, b))
                joined.add((a, b))
    links = []
    for a, b in sorted(tuple(sorted(r)) for r in roads):
        kinds_here = {settlements[a]['landscape'], settlements[b]['landscape']}
        lowland = all(settlements[t]['fertility'] >= 1. for t in (a, b))
        terrain = 'mountain' if 'mining' in kinds_here else 'river' if lowland and rng.random() < .6 else 'upland'
        condition, capacity, speed, risk = TERRAIN[terrain]
        links.append(dict(a=a, b=b, terrain=terrain, condition=round(condition + rng.uniform(-.05, .05), 3),
                          capacity=capacity, speed=speed, risk=risk))
    # Named people, shared by population with at least three each.
    total = sum(s['population'] for s in settlements)
    share = [PER_SETTLEMENT] * len(settlements)
    for _ in range(config.people - sum(share)):
        wanted = [s['population'] / total * config.people - n for s, n in zip(settlements, share)]
        share[max(range(len(share)), key=lambda i: (wanted[i], -i))] += 1
    people = []
    for town, count in zip(settlements, share):
        roles = rng.sample(list(OCCUPATIONS), len(OCCUPATIONS))[:count]
        callings = CALLINGS[town['landscape']]
        while len(roles) < count:
            roles.append(rng.choices(list(callings), weights=list(callings.values()))[0])
        names = rng.sample(GIVEN_NAMES, count)
        for given, role in zip(names, roles):
            kind, targets, belongings, skills, purpose = OCCUPATIONS[role]
            target = rng.choice(targets)
            if role == 'researcher' and rng.random() < .5:
                purpose = 'council'
            people.append(dict(
                name=f'{given} of {town["name"]}', home=town['id'], role=role, goal={'kind': kind, 'target': target},
                inventory=dict(zip(('food', 'wood', 'iron', 'coins'),
                                   (float(round(amount * rng.uniform(.7, 1.3))) for amount in belongings))),
                skills=['foraging', 'trading', *skills], curiosity=rng.random(), ambition=rng.random(),
                age=rng.randint(20, 44), openness=rng.random(), purpose=purpose,
                wealth_goal=target if role in ('merchant', 'miner') else 60))
    terrains = sorted({l['terrain'] for l in links})
    description = (f'{len(settlements)} settlements begin with {len(people)} independent people and no political '
                   f'or commercial agreements: ' + ', '.join(f'{s["name"]} ({s["landscape"]})' for s in settlements)
                   + '.')
    roads_note = (f'{description} {len(links)} roads ({", ".join(terrains)}) connect them. '
                  'Transport takes seasons; mineral seams are finite.')
    return dict(settlements=settlements, links=links, seams=seams, people=people,
                description=description, roads_note=roads_note,
                frontier=frontier(config, seed, settlements, taken))


def frontier(config, seed, settlements, taken):
    """Unsettled sites near the settlements: land a later settlement could be founded on."""
    rng = random.Random(f'eternia-frontier:{seed}:{config.settlements}:{config.people}')
    points = [(s['x'], s['y']) for s in settlements]
    sites = []
    for _ in range(2 + config.settlements):
        for _ in range(200):
            anchor = rng.choice(points)
            angle, reach = rng.uniform(0, 2 * math.pi), rng.uniform(*REACH)
            x = round(anchor[0] + reach * math.cos(angle), 1)
            y = round(anchor[1] + reach * math.sin(angle), 1)
            if (MAP[0] <= x <= MAP[1] and MAP[0] <= y <= MAP[1]
                    and all(math.hypot(x - a, y - b) >= APART for a, b in points)):
                kind = rng.choice(('fertile', 'mining', 'forest', 'mixed'))
                land = LANDSCAPES[kind]
                sites.append(dict(name=_name(rng, taken), landscape=kind, x=x, y=y,
                                  farmland=_between(rng, land['farmland']), fertility=_between(rng, land['fertility']),
                                  forest=_between(rng, land['forest']), ore=_between(rng, land['ore']),
                                  aether=_between(rng, land['aether']),
                                  deposits=dict(zip(('food', 'wood', 'iron'),
                                                    (_between(rng, d) for d in land['deposits']))),
                                  seam=round(rng.uniform(*land['seam']), 1)))
                points.append((x, y))
                break
    return sites
