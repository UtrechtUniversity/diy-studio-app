from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modules.action_manager import WorkflowRun


@dataclass (frozen=True)
class ActionProperties:
    conds: list
    params: list


@dataclass
class ActionRequest:
    """Describes an action, its parameters and its failure policy.

    repr=False hides params from logging as it might carry
    sensitive information.
    """
    key: str
    params: dict | None = field(default=None, repr=False)
    continue_on_failure: bool = False

    def __post_init__(self):
        self.params = dict(self.params) if self.params is not None else {}


@dataclass
class ActionResult:
    """Report the outcome of an action or workflow."""
    success: bool = False
    workflow: WorkflowRun | None = None
    error: str | None = None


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
