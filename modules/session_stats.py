# Copyright © 2026 Utrecht University
# Licensed under the EUPL v1.2

import csv
import logging
import os
import shutil
from datetime import datetime

import requests

from modules.http_session import session

logger = logging.getLogger(__name__)


class SessionStats:
    """Track recording and usage statistics for one studio session."""

    def __init__(self, csv: str, studio, enable, *, webhost: str):
        self.enabled = enable
        self.webhost = webhost

        current_date = datetime.now()
        folder = os.getcwd()
        path = os.path.join(folder, csv)

        if not os.path.isfile(path):
            # csv file not found, let's create it from the template
            template_path = os.path.join(folder, "stats_template.csv")
            new_stats_path = os.path.join(folder, "stats.csv")
            try:
                shutil.copy(template_path, new_stats_path)
                csv = "stats.csv"
                logger.info("SessionStats : created stats.csv from template")
            except Exception as e:
                logger.warning("SessionStats : "
                            + f"couldn't create stats.csv from template : {e}")

        self.csv = csv
        self.studio = studio
        self.date = current_date.strftime("%Y-%m-%d")
        self.recs_total: int = 0
        self.recs_good: int = 0
        self.custom_file_names: int = 0
        self.avg_filesize: float = 0.0
        self.file_download_amnt: int = 0
        self.recs_ppt: int = 0
        self.recs_static: int = 0
        self.bg1: int = 0
        self.bg2: int = 0
        self.bg3: int = 0
        self.bg4: int = 0
        self.bg5: int = 0
        self.bg6: int = 0
        self.bg7: int = 0
        self.bg8: int = 0
        self.errors: int = 0
        self.logout: int = 0

    def update(self, attr: str, value: int = 1):
        """Increment a counter or update the running average file size."""
        if not self.enabled:
            return

        if hasattr(self, attr):
            current_value = getattr(self, attr)
            if attr == "avg_filesize":
                # Calculate average filesize
                num = self.recs_total
                # This assumes that rec_totaal already includes the
                # latest recording that value refers to
                new_avg = (current_value * (num - 1) + value) / num
                self.avg_filesize = new_avg
            else:
                setattr(self, attr, current_value + value)
        else:
            raise AttributeError(f"'{self.__class__.__name__}' object has "
                                 f"no attribute '{attr}'")

    def write(self):
        """Send session statistics to the configured server when enabled."""
        if not self.enabled:
            return

        logger.info("SessionStats : trying to send stats to server")

        data = {
            "studio": self.studio,
            "date": self.date,
            "recs_total": self.recs_total,
            "recs_good": self.recs_good,
            "custom_file_names": self.custom_file_names,
            "avg_filesize": self.avg_filesize,
            "ppt_download_amnt": self.file_download_amnt,
            "recs_ppt": self.recs_ppt,
            "recs_static": self.recs_static,
            "bg1": self.bg1,
            "bg2": self.bg2,
            "bg3": self.bg3,
            "bg4": self.bg4,
            "bg5": self.bg5,
            "bg6": self.bg6,
            "bg7": self.bg7,
            "bg8": self.bg8,
            "errors": self.errors,
            "logout": self.logout
        }

        url = self.webhost + "receive_stats.php"

        try:
            response = session.post(
                url,
                json=data,
                timeout=(3.0, 5.0)
            )

            if response.status_code == 200:
                logger.info("SessionStats : stats sent successfully")
            else:
                logger.error("SessionStats : failed to send stats to: "
                                + url + " "
                                + str(response.status_code))
        except requests.Timeout as e:
            logger.error(f"SessionStats : timeout sending stats : {e}")
        except requests.RequestException as e:
            logger.error(f"SessionStats : request failed : {e}")
        except Exception as e:
            logger.error(f"SessionStats : failed to send stats : {e}")

    def write_csv(self):
        """Append the session statistics to the local CSV when enabled."""
        if not self.enabled:
            return

        new_row = [
            self.date, self.recs_total, self.recs_good,
            self.custom_file_names, self.avg_filesize, self.file_download_amnt,
            self.recs_ppt, self.recs_static, self.bg1, self.bg2,
            self.bg3, self.bg4, self.bg5, self.bg6, self.bg7, self.bg8,
            self.errors, self.logout
        ]

        with open(self.csv, mode="a", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(new_row)

        logger.info("SessionStats : added record to stats.csv")
