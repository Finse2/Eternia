"""v1.0 Stage 1: the settings a founding world is generated from.

A ``WorldConfig`` says how many settlements and how many named people a new
society starts with, and whether its settlements evolve (v1.0 Stage 2: grow,
decline, found others and are abandoned; see ``settlement_evolution``); the
world seed decides everything else (``world_genesis``).
The same seed and configuration always found the same world. A society built
without a configuration is the v0.7 three-town world, unchanged, which remains
the regression baseline.

Named people are the inhabitants simulated as individuals; each settlement's
wider population stays an aggregate, as it always has.
"""
from dataclasses import dataclass

SETTLEMENTS = (3, 7)   # founding settlements, for now
PEOPLE = (18, 50)      # named people in all, for now
PER_SETTLEMENT = 3     # named people every settlement starts with at least


@dataclass(frozen=True)
class WorldConfig:
    settlements: int = 3
    people: int = 18
    evolution: bool = True

    def __post_init__(self):
        for field, (low, high) in (('settlements', SETTLEMENTS), ('people', PEOPLE)):
            value = getattr(self, field)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{field} must be a whole number from {low} to {high}')
        if type(self.evolution) is not bool:
            raise ValueError('evolution is True or False')
        if self.people < PER_SETTLEMENT * self.settlements:
            raise ValueError(f'{self.settlements} settlements need at least '
                             f'{PER_SETTLEMENT * self.settlements} named people')

    def to_dict(self):
        return dict(settlements=self.settlements, people=self.people, evolution=self.evolution)

    @classmethod
    def from_dict(cls, data):
        """A recorded configuration. One recorded before v1.0 Stage 2 has no ``evolution``: its world never evolved."""
        if type(data) is not dict or set(data) - {'evolution'} != {'settlements', 'people'}:
            raise ValueError('A world configuration names its settlements, people and evolution, and nothing else')
        return cls(**{'evolution': False, **data})
