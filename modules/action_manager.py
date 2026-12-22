# Copyright © 2026 Utrecht University
# Licensed under the EUPL v1.2

"""
This is the backbone of the application. It contains a catalogue
of actions and workflows which can be triggered from elsewhere.

Actions are defined, and created from, ACTION_CATALOGUE. Every other
manager in the app can then register a method as a handler for an
Action via ActionManager. An Action is then triggered by calling
ActionManager.queue, which requires the name (key) of the action and
parameters. Each invokation creates an ActionRun, which monitors its
progress and reports its completion. Results are shared via
ActionResult objects. Actions are always queued on the GUI thread via
GuiManager.queue_task.

A workflow is a sequence of actions to be performed one after
another. Workflows are defined, and created from, WORKFLOW_CATALOGUE.
Workflow.actions is a list of key-parameters pairs stored in the
form of ActionRequest objects, each of which will be passed into
ActionManager.queue after the previous one has reported completion.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from operator import eq, ge, gt, le, lt

from modules.action_catalogue import (
    ACTION_CATALOGUE,
    PROPERTIES_CATALOGUE,
    WORKFLOW_CATALOGUE,
)
from modules.action_models import Compare, Condition

logger = logging.getLogger(__name__)


class ActionRequest:
    """Describes an action and its parameters."""
    def __init__(self, key, params=None, continue_on_failure=False):
        self.key = key
        self.params = dict(params) if params is not None else {}
        self.continue_on_failure = continue_on_failure


_COMPARISONS = {
    Compare.EQUAL: eq,
    Compare.GREATER: gt,
    Compare.LESS: lt,
    Compare.EQUAL_OR_GREATER: ge,
    Compare.EQUAL_OR_LESS: le
}


@dataclass
class Registration:
    """Handlers that are registered within an Action."""
    def __init__(self, manager, handler):
        self.manager = manager

        if not callable(handler):
            raise TypeError("Action handler is not callable")

        self.ref = handler


class Workflow:
    """From this class, Workflow definitions can be made.

    A Workflow is simply a list of Actions which will be queued;
    each next step is only executed once the previous step has
    completed. Optionally, a finalize_action may be provided.
    This action will run last, even when a workflow fails
    or is stopped.

    Only a single active run of a Workflow is allowed at a time.
    """
    def __init__(
        self,
        actions: list[ActionRequest],
        finalize_action: ActionRequest | None = None
    ):
        self.actions = actions
        self.finalize_action = finalize_action


class WorkflowRun:
    """Track one run of a workflow."""
    def __init__(self, manager, workflow, on_complete=None):
        self.active = False
        self.manager = manager
        self.on_complete = on_complete
        self.workflow = workflow
        self.result: ActionResult | None = None
        self.stop_requested = False
        self._current_action_run = None
        self._continue_on_failure = False
        self._finalizing = False
        self._pending_actions: list = workflow.actions.copy()
        self._outcome = ActionResult(success=True, workflow=self)

    def _finalize_worflow(self, result):
        """Queue finalize_action or finish the workflow directly."""
        if self._finalizing:
            return

        self._pending_actions = []
        self._finalizing = True

        logger.info("ActionManager : finalizing workflow run")

        if self.workflow.finalize_action is not None:
            # Queue the cleanup action
            logger.info("ActionManager : finalizing workflow")
            self._outcome = result
            request = self.workflow.finalize_action
            self._current_action_run = self.manager.queue(
                request.key,
                params=request.params,
                workflow=self
            )

        else:
            self.manager._finish_workflow(self, result)

    def advance(self):
        """Queue the next action when no action is outstanding."""
        if (
            not self.active
            or self._current_action_run is not None
            or self._finalizing):
            return

        if not self._pending_actions:
            self._finalize_worflow(ActionResult(success=True, workflow=self))
            return

        logger.info("ActionManager : advancing workflow run")

        request = self._pending_actions.pop(0)
        self._continue_on_failure = request.continue_on_failure

        self._current_action_run = self.manager.queue(
            request.key,
            params=request.params,
            workflow=self
        )

    def on_action_complete(self, action_run, result):
        """Advance after success or an allowed failure."""
        if not self.active:
            return

        if action_run is not self._current_action_run:
            return

        self._current_action_run = None

        if self._finalizing:
            outcome = self._outcome
            if outcome.success and not result.success:
                outcome = result

            self.manager._finish_workflow(self, outcome)
            return

        if not result.success and not self._continue_on_failure:
            # Action failed, let's cleanup
            self._finalize_worflow(result)
            return

        if self.stop_requested:
            self._finalize_worflow(ActionResult(
                success=False,
                workflow=self,
                error="Workflow stopped"
            ))
            return

        self.advance()

    def stop(self):
        """Stop a running workflow"""
        if self.stop_requested:
            # A stop has already been requested
            return

        if not self.active:
            return

        self.stop_requested = True



@dataclass
class ActionResult:
    success: bool = False
    workflow: WorkflowRun | None = None
    error: str | None = None


class Action:
    """Allows creation of a prototype for each action.

    Every handler needs to be a callable which accepts
    an on_complete method as callback."""
    def __init__(self, key, manager, conds: list[Condition], params: list[str]):
        self.conditions = conds
        self.key = key
        self.manager = manager
        self.handlers = []
        self.required_params = params

    def register_method(self, manager, method):
        self.handlers.append(Registration(manager, method))

    def unregister_method(self, manager, method):
        """Remove a previously registered action handler."""
        for index, registration in enumerate(self.handlers):
            if (
                registration.manager == manager
                and registration.ref == method
            ):
              self.handlers.pop(index)
              return


class ActionRun:
    """Track one run of an action.

    Every time an action is triggered, an ActionRun is created
    to track progress of this specific action call. Note that while
    self.required_params in class Action is a list with strings,
    self.params here needs to be a dictionary with the parameter
    name as key and a value."""
    def __init__(self, action, params, workflow=None):
        self._handler_failure = None
        self.active = False
        self.action = action
        self.params = dict(params)
        self.pending_handlers = set()
        self.workflow = workflow
        self.result: ActionResult | None = None

    def _record_completion(self, handler_id, result):
     """Record handler completion on the GUI thread."""
     if not self.active or handler_id not in self.pending_handlers:
         # Ignore duplicate or late callbacks.
         return

     self.pending_handlers.remove(handler_id)

     if not result.success and self._handler_failure is None:
         self._handler_failure = result

     if not self.pending_handlers:
         final_result = self._handler_failure
         if final_result is None:
             final_result = ActionResult(
                 success=True,
                 workflow=self.workflow
             )
         self.finalize(final_result)

    def finalize(self, result):
        # Runs when all registered methods have returned,
        # possible cleanup can happen here
        self.action.manager.on_action_run_finished(self, result)

    def on_complete(self, handler_id, result):
        """Accept a handler's completion from any thread."""
        self.action.manager._queue_task(
            self._record_completion,
            handler_id,
            result
        )

    def start(self):
        """Validate parameters and current conditions, then call handlers."""
        error = None

        missing = [
            param
            for param in self.action.required_params
            if param not in self.params
        ]

        if "on_complete" in self.params:
            error = "Parameter name 'on_complete' is reserved"
        elif missing:
            error = f"Missing required parameters: {', '.join(missing)}"
        else:
            try:
                for condition in self.action.conditions:
                    actual = self.action.manager.get_property(
                        condition.property
                    )
                    compare = _COMPARISONS[condition.operator]

                    if not compare(actual, condition.value):
                        error = "Conditions not met"
                        break
            except Exception:
                error = "Could not evaluate conditions"

        if error is not None:
            self.finalize(
                ActionResult(
                    success=False,
                    workflow=self.workflow,
                    error=error
                )
            )
            return

        # Call handlers
        handlers = tuple(self.action.handlers)

        if not handlers:
            self.finalize(
                ActionResult(
                    success=False,
                    workflow=self.workflow,
                    error=f"No handlers for queued action: {self.action.key}"
                )
            )
            return

        self.pending_handlers = set(range(len(handlers)))

        logger.info(f"ActionRun : calling handlers for {self.action.key}")

        for handler_id, registration in enumerate(handlers):
            # functool.partial basically creates a new on_complete
            # function with handler_id already filled in, so later
            # on only the ActionResult needs to be added - as
            # ActionRun.on_complete expects both handler_id and
            # ActionResult.
            callback = partial(self.on_complete, handler_id)

            try:
                registration.ref(
                    on_complete=callback,
                    **self.params
                )
            except Exception:
                callback(
                    ActionResult(
                        success=False,
                        workflow=self.workflow,
                        error="Action handler failed"
                    )
                )


class ActionManager:
    """Manages actions and workflows.

    Creates all action and workflow prototypes and a list of registered
    properties which values can be get by an action.
    Starts, queues and finalizes actions while keeping track of running
    actions. Starts and finalizes workflows and keeps a list of active
    workflows. Actions are queued on the GUI thread via
    GuiManager.queue_task."""
    def __init__(self, queue_task):
        self._active_workflows = []
        self._queue_task = queue_task
        self._running = set()
        self.actions = {}
        self.registered_properties = {}
        self.workflows = {}

        # Action definitions
        for key, properties in ACTION_CATALOGUE.items():
            self.actions[key] = Action(
                key=key,
                manager=self,
                conds=list(properties.conds),
                params=list(properties.params)
            )

        # Property definitions
        for property in PROPERTIES_CATALOGUE:
            self.registered_properties[property] = None

        # Workflow definitions
        for key, requests in WORKFLOW_CATALOGUE.items():
            self.workflows[key] = Workflow(
                actions=[
                    ActionRequest(
                        key=request["key"],
                        params=request.get("params"),
                        continue_on_failure=request.get(
                            "continue_on_failure", False
                        )
                    )
                    for request in requests
                ]
            )

    def _finish_action_run(self, action_run: ActionRun, result: ActionResult):
        """Record completion and notify the workflow on the GUI thread."""
        if action_run not in self._running:
            # Ignore duplicate or late completion notifications.
            return

        self._running.remove(action_run)
        action_run.active = False
        action_run.result = result
        key = action_run.action.key

        if result.success:
            logger.info(
                f"ActionManager : ActionRun finished succesfully : {key}"
            )
        else:
            logger.error(f"ActionManager : ActionRun failed : {key}")

        if action_run.workflow is not None:
            action_run.workflow.on_action_complete(action_run, result)

    def _finish_workflow(self, workflow_run: WorkflowRun, result: ActionResult):
        """Record completion and release the workflow on the GUI thread."""
        if workflow_run not in self._active_workflows:
            return

        self._active_workflows.remove(workflow_run)
        workflow_run.active = False
        workflow_run.result = result

        logger.info(
            f"ActionManager : WorkflowRun finished : {workflow_run.result}"
        )

        if workflow_run.on_complete is not None:
            workflow_run.on_complete(result)

    def _start_action_run(self, action_run: ActionRun):
        """Start an action run."""
        # If a workflow stop has been requested while there were still
        # actions in the queue, don't start those.
        workflow_run = action_run.workflow
        if (
            workflow_run is not None
            and workflow_run.stop_requested
            and not workflow_run._finalizing
        ):
            result = ActionResult(
                workflow=workflow_run, error="Workflow stopped"
            )
            action_run.result = result
            workflow_run.on_action_complete(action_run, result)
            return

        self._running.add(action_run)
        action_run.active = True

        try:
            action_run.start()
        except Exception:
            # Validation and handler failures should normally be handled
            # inside start(); this also catches unexpected startup
            # failures.
            self._finish_action_run(
                action_run,
                ActionResult(
                    success=False,
                    error="Action could not be started"
                )
            )

    def _start_workflow(self, workflow: Workflow, on_complete=None):
        """Start a workflow on the GUI thread, unless already active."""
        for workflow_run in self._active_workflows:
            if workflow_run.workflow is workflow:
                # Workflow is already running.
                if on_complete is not None:
                    on_complete(ActionResult(
                        success=False,
                        error="Workflow is already active"
                    ))
                return

        workflow_run = WorkflowRun(
            manager=self,
            workflow=workflow,
            on_complete=on_complete
        )
        workflow_run.active = True
        self._active_workflows.append(workflow_run)
        workflow_run.advance()

    def _stop_workflow(self, workflow: Workflow):
        """Request a workflow stop."""
        # Check if there's a workflow running that matches the input
        for workflow_run in self._active_workflows:
            if workflow_run.workflow is workflow:
                workflow_run.stop()

    def get_property(self, key):
        """Read a registered property's current value on the GUI thread."""
        if key not in self.registered_properties:
            raise KeyError(f"Unknown property: {key}")

        getter = self.registered_properties[key]

        if getter is None:
            raise RuntimeError(f"No getter registered for property: {key}")

        return getter()

    def on_action_run_finished(self, action_run: ActionRun, result: ActionResult):
        """Submit a final result from any thread."""
        self._queue_task(self._finish_action_run, action_run, result)

    def queue(self, key, params=None, workflow=None) -> ActionRun:
        """Queue an action to run on the GUI thread."""
        action = self.actions.get(key)

        if action is None:
            raise ValueError(f"Unknown action: {key}")

        action_run = ActionRun(
            action,
            params if params is not None else {},
            workflow
        )

        self._queue_task(self._start_action_run, action_run)
        return action_run

    def register_method(self, manager, method, key):
        """Add a method to the list of an Action's registers."""
        action = self.actions.get(key)
        if action is None:
             raise ValueError(f"Unknown action: {key}")

        action.register_method(manager, method)

    def register_multiple_methods(
        self, manager, methods: list[tuple[Callable, str]]
    ):
        """Register multiple methods in one call by providing a list.

        Each item in the list should be a tuple containing
        method and key.
        """
        for method, key in methods:
            self.register_method(manager, method, key)

    def register_multiple_properties(
        self, properties: list[tuple[Callable, str]]
    ):
        """Register multiple properties in one call by providing a list.

        Each item in the list should be a tuple containing
        getter and key.
        """
        for getter, key in properties:
            self.register_property(getter, key)

    def register_property(self, getter, key):
        """Register a getter for a declared property."""
        if key not in self.registered_properties:
            raise ValueError(f"Unknown property: {key}")

        if self.registered_properties[key] is not None:
            raise ValueError(f"Property already registered: {key}")

        if not callable(getter):
            raise TypeError("Property getter must be callable")

        self.registered_properties[key] = getter

    def request_workflow(self, workflow: Workflow, on_complete=None):
        """Request a workflow start from any thread."""
        # Validate before scheduling so the caller receives configuration
        # errors directly, before any workflow actions execute.
        for request in workflow.actions:
            if request.key not in self.actions:
                raise ValueError(f"Unknown action: {request.key}")

        # Validate finalize_action if present
        if (
            workflow.finalize_action is not None
            and workflow.finalize_action.key not in self.actions
        ):
                raise ValueError(
                    f"Unknown action: {workflow.finalize_action.key}"
                )

        self._queue_task(self._start_workflow, workflow, on_complete)

    def stop_workflow(self, workflow: Workflow):
        """Schedule a workflow stop request on the GUI thread."""
        self._queue_task(self._stop_workflow, workflow)

    def unregister_method(self, manager, method, key):
        action = self.actions.get(key)
        if action is None:
            return
        action.unregister_method(manager, method)

    def unregister_property(self, key):
        """Remove a registered property, if present."""
        property = self.registered_properties.get(key, None)

        if property is not None:
            self.registered_properties[key] = None
