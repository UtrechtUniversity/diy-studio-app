# Copyright © 2026 Utrecht University
# Licensed under the EUPL v1.2

"""
This module manages all things related to presentations.

It handles opening files, starting slide shows and navigating slides.

As of now, it's hardwired to be used in conjunction with Microsoft PowerPoint
on Windows through the win32 COM interface.
"""

import logging

from modules.action_manager import ActionResult
from modules.backends.presentation import Action
from modules.backends.presentation.powerpoint import PowerPointApp
from modules.backends.recorder import PresenterPosition

logger = logging.getLogger(__name__)

APP_CLASSES = {
    "powerpoint": PowerPointApp
}


class PresentationManager:
    enabled = True
    managers: dict = {}

    def __init__(self, root_window, config, assets_dir):
        logger.info("PresentationManager : init")

        try:
            app_class = APP_CLASSES[config.app_name.lower()]
        except KeyError:
            # Can't find the correct backend,
            # disable PresentationManager
            PresentationManager.enabled = False
            raise ValueError(
                "PresentationManager : unknown presentations app: "
                f"{config.app_name}"
            )

        self._app = app_class(
            self, assets_dir, config.default_presenter_position)
        self.presentation_name = "none"
        self.root_window = root_window
        self.teleprompter_x = self._pixels_to_points(config.teleprompter_x)
        self.teleprompter_y = self._pixels_to_points(config.teleprompter_y)

        if not config.enable:
            PresentationManager.enabled = False

    def register_actions(self):
        to_register = [
            (
                self.on_gui_loaded,
                "gui.event.loaded"
            )
        ]

        self.route_call(
            "action_manager",
            "register_mutiple_methods",
            to_register
        )

    # =============================
    # Post-UI-initialization setup
    # =============================
    def on_gui_loaded(self):
        if PresentationManager.enabled:
            self._app.queue_task(self._app.task, Action.START_SLIDESHOW)
        else:
            logger.info("PresentationManager : module not enabled")

    # =============================
    # Private methods
    # =============================
    def _pixels_to_points(self, px, dpi=96):
        return px * 72.0 / dpi

    # =============================
    # Other public methods
    # =============================
    # Important to know is that
    # PowerPoint can only be called
    # from the same thread that
    # initiated it.
    def open_presentation(self, name):
        if PresentationManager.enabled:
            self.presentation_name = name
            self._app.queue_task(
                self._app.task, Action.OPEN_PRESENTATION, name
            )

    def pp_next(self):
        if PresentationManager.enabled:
            self._app.queue_task(self._app.task, Action.SLIDE_NEXT)

    def pp_prev(self):
        if PresentationManager.enabled:
            self._app.queue_task(self._app.task, Action.SLIDE_PREV)

    def pp_rewind(self):
        if PresentationManager.enabled:
            self._app.queue_task(self._app.task, Action.SLIDE_ONE)

    def quit_presentation_app(self):
        if PresentationManager.enabled:
            self._app.stop_thread()

    def request_new_position(self, new_pos: PresenterPosition):
        if PresentationManager.enabled:
            self.route_call("recorder_manager", "request_position", new_pos)

    def set_presenter_view(self, view):
        if PresentationManager.enabled:
            logger.info(
                "PresentationManager : set_presenter_view : " + str(view)
            )
            self._app.show_presenter_view = view
            self.open_presentation(self.presentation_name)

    def update_presenter_position(self, new_pos: PresenterPosition):
        """Store the confirmed presenter position."""
        if PresentationManager.enabled:
            # This should not be queued, as we need it immediately
            # before another queued item is handled. This function
            # will already be called on the PowerPoint thread as
            # it's the result of a previous request from this thread.
            self._app.update_presenter_position(new_pos)

    def reapply_presenter_position(self):
        """Check and request the presenter position when recorder connects."""
        if PresentationManager.enabled:
            self._app.queue_task(self._app.reapply_presenter_position)

    # =============================
    # Outbound communication
    # =============================
    def route_call(self, manager, method, *args, **kwargs):
        action_manager = PresentationManager.managers.get("action_manager")
        gui_manager = PresentationManager.managers.get("gui_manager")
        recorder_manager = PresentationManager.managers.get("recorder_manager")

        if not action_manager:
            logger.error("ControlPanelManager : action_manager not registered")
            return

        if not gui_manager:
            logger.error("ControlPanelManager : gui_manager not registered")
            return

        if not recorder_manager:
            logger.error("ControlPanelManager : recorder_manager not registered")
            return

        match (manager, method):
            case ("action_manager", "register_multiple_methods"):
                action_manager.register_multiple_methods(self, args[0])

            case ("gui_manager", "show_error"):
                gui_manager.call_on_ui_thread(method, *args, **kwargs)

            case ("recorder_manager", "request_position"):
                recorder_manager.request_position(args[0])
