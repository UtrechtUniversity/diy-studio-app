"""Tests for action request data and its representation."""

from modules.action_models import ActionRequest


def test_missing_params_create_independent_dictionaries():
    """Omitted and explicit None parameters each get a fresh dictionary."""
    first = ActionRequest("example")
    second = ActionRequest("example", None)

    assert first.params == second.params == {}
    assert first.params is not second.params
    assert first.continue_on_failure is False


def test_request_copies_params_and_compares_by_value():
    """Changing the original dictionary leaves the request unchanged."""
    params = {"page": "first"}
    request = ActionRequest("gui.page.enter", params, continue_on_failure=True)
    params["page"] = "second"

    assert request == ActionRequest("gui.page.enter", {"page": "first"}, True)
    assert request != ActionRequest("gui.page.enter", params, True)


def test_request_repr_omits_params():
    """Keep parameter names and values out of the generated representation."""
    request = ActionRequest("example", {"private_key": "private_value"})

    assert repr(request) == (
        "ActionRequest(key='example', continue_on_failure=False)"
    )
