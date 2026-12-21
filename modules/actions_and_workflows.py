# Copyright © 2026 Utrecht University
# Licensed under the EUPL v1.2

from dataclasses import dataclass


@dataclass (frozen=True)
class ActionProperties:
    conds: list
    params: list


ACTION_CATALOGUE = {
    "audio.mic_check.start": ActionProperties(
        conds=[],
        params=[]
    ),
    "cloud.auth.start": ActionProperties(
        conds=[],
        params=[]
    ),
    "cloud.set.dir": ActionProperties(
        conds=[],
        params=["id"]
    ),
    "gui.browser.close": ActionProperties(
        conds=[],
        params=[]
    ),
    "gui.event.loaded": ActionProperties(
        conds=[],
        params=[]
    ),
    "gui.hide_streamdeck_update_window": ActionProperties(
        conds=[],
        params=[]
    ),
    "gui.menu.button.activate": ActionProperties(
        conds=[],
        params=["name"]
    ),
    "gui.menu.button.unlock": ActionProperties(
        conds=[],
        params=["index"]
    ),
    "gui.page.enter": ActionProperties(
        conds=[],
        params=["page"]
    ),
    "gui.page.leave": ActionProperties(
        conds=[],
        params=["page"]
    ),
    "obs.projector.close": ActionProperties(
        conds=[],
        params=[]
    ),
    "obs.projector.open": ActionProperties(
        conds=[],
        params=["preview"]
    ),
}

WORKFLOW_CATALOGUE = {
    "record": [
        {"key": "rec.start", "params": {}}
    ]
}
