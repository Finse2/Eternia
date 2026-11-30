"""v1.0 Stage 1: what a long history costs, and whether it stays consistent.

One world runs, nobody playing, through a list of milestones (by default 25,
100 and 500 years). At each it records the processor time and wall time so far,
the process's memory then and at its peak (saving included), the size of a checkpoint and of the exported
history, and how many records each history holds. Consistency is checked three
ways: a second world built from the same seed and configuration reaches the
first milestone with an identical history; every checkpoint restores to a world
that checkpoints identically; and a world resumed from the first milestone's
checkpoint reaches the second milestone with the same history as the world
that never stopped.
"""
from hashlib import sha256
import json
import sys
import time

from .persistence import checkpoint, checkpoint_bytes, restore_checkpoint
from .society import SocietyWorld

HISTORIES = ('events', 'action_log', 'decisions', 'snapshots', 'work_history', 'price_history', 'trade_history',
             'goal_log', 'opportunity_log', 'need_episodes')


def peak_memory(current=False):
    """The process's peak (or, with ``current``, present) resident memory in bytes; None where unknown."""
    try:
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                            ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                            ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                            ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                            ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
            counters = Counters()
            counters.cb = ctypes.sizeof(Counters)
            process = ctypes.windll.kernel32.GetCurrentProcess
            process.restype = wintypes.HANDLE
            query = ctypes.windll.psapi.GetProcessMemoryInfo
            query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            if query(process(), ctypes.byref(counters), counters.cb):
                return int(counters.WorkingSetSize if current else counters.PeakWorkingSetSize)
            return None
        if current and sys.platform.startswith('linux'):
            import os
            with open('/proc/self/statm') as stream:
                return int(stream.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')
        if current:
            return None
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(peak if sys.platform == 'darwin' else peak * 1024)
    except (ImportError, OSError, AttributeError):
        return None


def history_digest(world):
    """A fingerprint of everything that happened, without the run's provenance."""
    data = world.export()
    data.pop('provenance', None)
    text = json.dumps(data, sort_keys=True, default=str) + json.dumps(world.knowledge, sort_keys=True, default=str)
    return sha256(text.encode('utf-8')).hexdigest()


def outcome_digest(world):
    """A fingerprint of everything that happened and how the world stands, however it is stored.

    Every action, decision and event; people, settlements, organizations, routes,
    journeys and jobs; markets, ledgers, minds and the random state; and what everyone
    knows or knew, the living's and the archived alike. Yearly snapshots are left out
    except for who was alive and what they held, since v1.0 stores them compactly.
    """
    from dataclasses import asdict
    knowledge = {str(holder): claims for holder, claims in world.knowledge.items()}
    for entry in getattr(world, 'knowledge_archive', ()):
        knowledge[str(entry['holder'])] = entry['claims']
    parts = dict(
        tick=world.tick, rng=world.rng.getstate(), action_log=world.action_log, decisions=world.decisions,
        events=world.events, agents=[asdict(a) for a in world.agents],
        settlements=[asdict(s) for s in world.settlements], institutions=[asdict(i) for i in world.institutions],
        routes=world.routes, journeys=world.journeys, work_orders=world.work_orders, ledger=world.ledger,
        prices=world.market_prices, price_history=world.price_history, trade_history=world.trade_history,
        work_history=world.work_history, goal_log=world.goal_log, minds=world.minds, offers=world.offers,
        diplomacy=world.diplomacy, reserves=world.mineral_reserves, links=world.links, knowledge=knowledge,
        opportunity_log=world.opportunity_log, need_episodes=world.need_episodes,
        snapshots=[(s['year'], [(a['id'], a['name'], a['inventory']) for a in s['agents']]) for s in world.snapshots])
    return sha256(json.dumps(parts, sort_keys=True, default=str).encode('utf-8')).hexdigest()


def _build(seed, config):
    return SocietyWorld(seed=seed, config=config)


def run_benchmark(seed=42, config=None, milestones=(25, 100, 500), check=True, progress=None):
    """Run one world through the milestones; ``progress`` is called with each milestone's row as it is reached.

    The round trip through a checkpoint is checked at the first two milestones; past them only the
    checkpoint's size is measured, since reading a very long history back roughly doubles the memory.
    """
    milestones = sorted(set(milestones))
    if not milestones or milestones[0] < 1 or milestones[-1] > 1000 or any(type(m) is not int for m in milestones):
        raise ValueError('Milestones are whole numbers of years from 1 to 1000')
    start_cpu, start_wall = time.process_time(), time.perf_counter()
    world = _build(seed, config)
    rows, saved, digests = [], {}, {}
    for years in milestones:
        world.run(years - world.year)
        cpu, wall = time.process_time() - start_cpu, time.perf_counter() - start_wall
        memory = peak_memory(current=True)  # the world itself, before any saving below
        data = checkpoint(world)
        stored = checkpoint_bytes(data)
        del data
        restored = (checkpoint_bytes(checkpoint(restore_checkpoint(json.loads(stored)))) == stored
                    if check and len(rows) < 2 else None)
        exported = len(json.dumps(world.export(), allow_nan=False))
        digests[years] = history_digest(world)
        if len(saved) < 1:
            saved[years] = stored
        rows.append(dict(years=years, cpu_seconds=round(cpu, 1), wall_seconds=round(wall, 1), memory=memory,
                         peak_memory=peak_memory(),
                         checkpoint_bytes=len(stored), history_bytes=exported, named_people=len(world.agents),
                         population=sum(s.population for s in world.settlements),
                         records={name: len(getattr(world, name, ())) for name in HISTORIES},
                         checkpoint_restores_identically=restored, history=digests[years][:16]))
        if progress is not None:
            progress(rows[-1])
    consistency = {}
    if check:
        first = milestones[0]
        again = _build(seed, config).run(first)
        consistency['same_seed_same_history'] = history_digest(again) == digests[first]
        if len(milestones) > 1:
            second = milestones[1]
            resumed = restore_checkpoint(json.loads(saved[first]))
            resumed.run(second - resumed.year)
            consistency['resumed_matches_uninterrupted'] = history_digest(resumed) == digests[second]
    return dict(schema='eternia.benchmark.v1', seed=seed, config=config.to_dict() if config else None,
                milestones=rows, consistency=consistency)
