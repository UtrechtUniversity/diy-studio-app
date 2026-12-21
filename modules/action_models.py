from dataclasses import dataclass
from enum import Enum


@dataclass (frozen=True)
class ActionProperties:
    conds: list
    params: list


class Compare(Enum):
    """Supported comparison operators."""
    EQUAL = "equal"
    GREATER = "greater"
    LESS = "less"
    EQUAL_OR_GREATER = "equal or greater"
    EQUAL_OR_LESS = "equal or less"


@dataclass
class Condition:
    property: str
    operator: Compare = Compare.EQUAL
    value: int | str | bool = 0
