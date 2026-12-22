from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modules.action_manager import WorkflowRun


@dataclass (frozen=True)
class ActionProperties:
    conds: list
    params: list


class ActionRequest:
    """Describes an action, its parameters and its failure policy."""

    def __init__(self, key, params=None, continue_on_failure=False):
        self.key = key
        self.params = dict(params) if params is not None else {}
        self.continue_on_failure = continue_on_failure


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
