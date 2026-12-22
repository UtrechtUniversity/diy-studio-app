# Copyright © 2026 Utrecht University
# Licensed under the EUPL v1.2

from enum import Enum
from typing import TYPE_CHECKING

from modules.action_manager import Workflow
from modules.action_models import ActionRequest
from modules.backends.cloud_storage import Action as CloudStorageAction
from modules.gui import Pages
from modules.gui_pages.menu import ButtonsMenu
from modules.recorder import Action as RecAction

if TYPE_CHECKING:
    from modules.state_manager import StateManager


class Action(Enum):
    IDLE = "idle"
    TRANSITIONING = "transitioning"
    UPDATING = "updating"
    PROCESSING_EVENT = "processing event"


class State:
    manager: "StateManager"

    def enter(self) -> Workflow | None:
        return None

    def while_active(self):
        State.manager.set_action(Action.UPDATING)

    def leave(self) -> Workflow | None:
        return None


class StateLogin1(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.hide_streamdeck_update_window"
            ),
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.LOGIN.value}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.LOGIN1}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.LOGIN1}
            )
        ])


class StateLogin2(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.LOGIN.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 0}
            ),
            ActionRequest(
                "cloud.auth.start",
                {}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.LOGIN2}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.LOGIN2}
            )
        ])


class StateTutorial(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.TUTORIAL.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 1}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.TUTORIAL}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.browser.close"
            ),
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.TUTORIAL}
            )
        ])

class StateVideotype1(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.VIDEOTYPE.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 2}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.VIDEOTYPE_1}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.VIDEOTYPE_1}
            )
        ])

class StateVideotype2(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "obs.projector.open",
                {"preview": False}
            ),
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.VIDEOTYPE.value}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.VIDEOTYPE_2}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "obs.projector.close"
            ),
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.VIDEOTYPE_2}
            )
        ])


class StatePowerpoint(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "cloud.set.dir",
                {"id": "current"}
            ),
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.POWERPOINT.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 3}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.POWERPOINT}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.POWERPOINT}
            )
        ])


class StateCalibration1(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "recorder.scenes.switch",
                {
                    "preview_scene": "NoPreview",
                    "program_scene": "Program-DeskHeight"
                }
            ),
            ActionRequest(
                "obs.projector.open",
                {"preview": False}
            ),
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.CALIBRATION.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 4}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CALIBRATION_1}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "obs.projector.close"
            ),
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CALIBRATION_1}
            )
        ])


class StateCalibration2(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "audio.mic_check.start",
                continue_on_failure=True
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CALIBRATION_2}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "audio.mic_check.stop",
                continue_on_failure=True
            ),
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CALIBRATION_2}
            )
        ])


class StateCalibrationHelp(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CALIBRATION_HELP}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CALIBRATION_HELP}
            )
        ])


class StateControls1(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.menu.button.activate",
                {"name": ButtonsMenu.CONTROLS.value}
            ),
            ActionRequest(
                "gui.menu.button.unlock",
                {"index": 5}
            ),
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CONTROLS_1}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CONTROLS_1}
            )
        ])


class StateControls2(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CONTROLS_2}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CONTROLS_2}
            )
        ])


class StateControls3(State):
    def enter(self):
        return Workflow([
            ActionRequest(
                "gui.page.enter",
                {"page": Pages.CONTROLS_3}
            )
        ])

    def leave(self):
        return Workflow([
            ActionRequest(
                "gui.page.leave",
                {"page": Pages.CONTROLS_3}
            )
        ])


class StateRecordOverview(State):
    def enter(self):
        State.manager.route_call("recorder_manager", "enable_decklink_input")
        State.manager.route_call("recorder_manager", "switch_scene_to_videotype")
        State.manager.route_call("recorder_manager", "open_projector")
        State.manager.route_call("gui_manager", "menu.set_btn_active",
                                 ButtonsMenu.RECORD.value)
        State.manager.route_call("gui_manager", "menu.set_unlock_index", 6)
        State.manager.route_call("gui_manager", "view_page", Pages.RECORD_OVERVIEW)

    def leave(self):
        State.manager.route_call("gui_manager", "stop_checking_uploads")
        State.manager.route_call("gui_manager", "close_obs_projector")
        State.manager.route_call("gui_manager", "leave_page", Pages.RECORD_OVERVIEW)


class StateRecordActive(State):
    def enter(self):
        State.manager.route_call("gui_manager", "menu.set_btn_active",
            ButtonsMenu.RECORD.value, lock_rest = True)
        State.manager.route_call("recorder_manager", "set_action", RecAction.STARTING_COUNTDOWN)
        State.manager.route_call("gui_manager", "view_page", Pages.RECORD_ACTIVE)

    def leave(self):
        State.manager.route_call("gui_manager", "leave_page", Pages.RECORD_ACTIVE)


class StateRecordReview(State):
    def enter(self):
        State.manager.route_call("gui_manager", "menu.set_unlock_index", 7)
        State.manager.route_call("gui_manager", "menu.set_btn_active",
            ButtonsMenu.RECORD.value, lock_rest = True)
        State.manager.route_call("gui_manager", "view_page", Pages.RECORD_REVIEW)

    def leave(self):
        State.manager.route_call("recorder_manager", "disable_decklink_input")
        State.manager.route_call("gui_manager", "close_browser")
        State.manager.route_call("gui_manager", "leave_page", Pages.RECORD_REVIEW)


class StateEnd(State):
    def enter(self):
        State.manager.route_call("gui_manager", "menu.set_btn_active",
                                 ButtonsMenu.END.value)
        State.manager.route_call("gui_manager", "view_page", Pages.END)
        State.manager.route_call("cloud_manager", "is_internet_available")

    def leave(self):
        State.manager.route_call("gui_manager", "leave_page", Pages.END)


class StateShutdown(State):
    def enter(self):
        shutdown = (
            State.manager._SHUTDOWN_ON_SESSION_END
            or State.manager.route_call(
                "system_manager", "get_shutdown_type"
            ) == "r"
        )

        if shutdown:
            # Quit PowerPoint
            State.manager.route_call(
                "presentation_manager", "quit_presentation_app"
            )

            # Stop OBS Websocket server
            State.manager.route_call("recorder_manager", "disconnect")

            # Stop StreamDeck Websocket server
            State.manager.route_call("control_panel_manager", "shutdown")

        # Initiate shutdown
        State.manager.route_call(
            "system_manager", "start_auto_shutdown", shutdown
        )

    def leave(self):
        pass
