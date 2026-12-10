"""Retry an owned-tree scan when a Journal temporary file has just been renamed."""

from pathlib import Path
import re

STAGING_FILE = re.compile(r"journal-stage-\d+-\d+\.tmp")


def scan_owned_bytes(scan, path):
    for attempt in range(8):
        try:
            return scan(path)
        except FileNotFoundError as error:
            if error.filename is None:
                raise
            vanished = Path(error.filename)
            renamed_stage = vanished.is_relative_to(path) and STAGING_FILE.fullmatch(vanished.name)
            if not renamed_stage or attempt == 7:
                raise
