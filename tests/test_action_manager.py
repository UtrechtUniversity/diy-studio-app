"""Test action scheduling without GUI or integration side effects."""

from queue import Empty, Queue
from threading import Thread

import pytest

from modules.action_manager import ActionManager, Workflow
from modules.action_models import ActionRequest, ActionResult


class FakeGuiQueue:
    """Run queued callbacks manually without creating a GUI."""

    def __init__(self):
        self.tasks = Queue()

    def queue_task(self, func, *args, **kwargs):
        """Accept a callback from any thread."""
        self.tasks.put((func, args, kwargs))

    def run_pending(self):
        """Process queued callbacks on the test's main thread."""
        while True:
            try:
                func, args, kwargs = self.tasks.get_nowait()
            except Empty:
                return

            func(*args, **kwargs)


def test_queued_action_waits_for_each_registered_handler():
    """Complete a queued action after both handler callbacks arrive."""
    gui = FakeGuiQueue()
    manager = ActionManager(queue_task=gui.queue_task)
    callbacks = []

    def handler(page, on_complete):
        callbacks.append(on_complete)

    key = "gui.page.enter"
    manager.register_method(object(), handler, key)
    manager.register_method(object(), handler, key)
    action_run = manager.queue(key, {"page": "first"})
    gui.run_pending()

    assert action_run.result is None
    assert len(callbacks) == 2

    callbacks[1](ActionResult(success=True))
    gui.run_pending()
    assert action_run.result is None

    callbacks[0](ActionResult(success=True))
    gui.run_pending()
    assert action_run.result == ActionResult(success=True)


def test_workflow_waits_without_blocking_independent_actions():
    """Wait for workflow completion while allowing independent actions."""
    gui = FakeGuiQueue()
    manager = ActionManager(queue_task=gui.queue_task)

    started = []
    callbacks = {}

    def handler(page, on_complete):
        started.append(page)
        callbacks[page] = on_complete

    manager.register_method(None, handler, "gui.page.enter")

    workflow = Workflow([
        ActionRequest("gui.page.enter", {"page": "first"}),
        ActionRequest("gui.page.enter", {"page": "second"}),
    ])

    manager.request_workflow(workflow)
    gui.run_pending()

    # The second workflow action must wait.
    assert started == ["first"]

    independent = manager.queue(
        "gui.page.enter",
        {"page": "independent"},
    )
    gui.run_pending()

    assert started == ["first", "independent"]

    # Simulate completion arriving from a worker thread.
    worker = Thread(
        target=callbacks["first"],
        args=(ActionResult(success=True),),
    )
    worker.start()
    worker.join(timeout=2)

    assert not worker.is_alive()

    # Workflow state cannot advance until the GUI queue processes it.
    assert started == ["first", "independent"]

    gui.run_pending()
    assert started == ["first", "independent", "second"]

    callbacks["second"](ActionResult(success=True))
    callbacks["independent"](ActionResult(success=True))
    gui.run_pending()

    assert independent.result.success

    # A completed workflow can run again.
    manager.request_workflow(workflow)
    gui.run_pending()

    assert started == ["first", "independent", "second", "first"]


@pytest.mark.parametrize(
    "in_progress, action_result, expected_error",
    [
        (False, None, "Workflow stopped"),
        (True, ActionResult(success=True), "Workflow stopped"),
        (True, ActionResult(error="Regular action failed"), "Regular action failed"),
    ],
)
def test_stopped_workflow_waits_for_cleanup(
    in_progress, action_result, expected_error,
):
    gui = FakeGuiQueue()
    manager = ActionManager(queue_task=gui.queue_task)
    started = []
    callbacks = {}
    results = []
    key = "gui.page.enter"

    def handler(page, on_complete):
        started.append(page)
        callbacks[page] = on_complete

    manager.register_method(None, handler, key)
    workflow = Workflow(
        [
            ActionRequest(key, {"page": "first"}),
            ActionRequest(key, {"page": "second"}),
        ],
        finalize_action=ActionRequest(key, {"page": "cleanup"}),
    )
    manager.request_workflow(workflow, on_complete=results.append)
    if in_progress:
        gui.run_pending()
        assert started == ["first"]

    manager.stop_workflow(workflow)
    gui.run_pending()

    if in_progress:
        assert started == ["first"]
        assert results == []
        callbacks["first"](action_result)
        gui.run_pending()

    expected_actions = ["first", "cleanup"] if in_progress else ["cleanup"]
    assert started == expected_actions
    assert results == []

    manager.stop_workflow(workflow)
    gui.run_pending()
    assert started == expected_actions
    assert results == []

    callbacks["cleanup"](ActionResult(success=True))
    gui.run_pending()
    assert len(results) == 1
    assert results[0].success is False
    assert results[0].error == expected_error


def test_unknown_cleanup_action_is_rejected_before_start():
    gui = FakeGuiQueue()
    manager = ActionManager(queue_task=gui.queue_task)
    workflow = Workflow([], finalize_action=ActionRequest("unknown.cleanup"))

    with pytest.raises(ValueError, match=r"unknown\.cleanup"):
        manager.request_workflow(workflow)

    assert gui.tasks.empty()

