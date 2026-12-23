"""How long each test took, which ramjet test cuts its shards by: a file for each kind of
machine on a Modal Volume that the workspace shares. Only the driver reads or writes it."""

import gzip
import hashlib
import io
import json
import time

import modal

from tools.ramjet.logger import log


VOLUME = "ramjet-timings"
PATH = "v1/pytorch/pytorch/{}.json.gz"  # by machine
TTL = 30 * 24 * 3600  # a group that no run has added to for so long goes
# By group, which is a test file, its pool and the settings it ran under: when a run last
# added to it, and the milliseconds of each test's last run, below 0 if that skipped it
History = dict[str, tuple[float, dict[str, int]]]


def digest(name: str) -> str:
    """What a file or a test is called there, as the whole workspace can read it."""
    return hashlib.sha256(name.encode()).hexdigest()[:16]


def _read(volume: modal.Volume, machine: str) -> History:
    try:
        raw = b"".join(volume.read_file(PATH.format(machine)))
    except FileNotFoundError:
        return {}
    try:
        groups = json.loads(gzip.decompress(raw)).items()
        since = time.time() - TTL
        return {
            str(group): (float(at), {str(test): int(ms) for test, ms in tests.items()})
            for group, (at, tests) in groups
            if at > since
        }
    except Exception as error:  # cut off, or no history: the next run replaces it
        log.debug("starting shared test times anew: %s", error)
        return {}


def load(machine: str) -> History:
    """What the workspace has seen on a kind of machine: nothing if it can't be read, as
    the times only size the shards."""
    try:
        return _read(modal.Volume.from_name(VOLUME, version=2), machine)
    except Exception as error:
        log.debug("could not read shared test times: %s", error)
        return {}


def save(machine: str, seen: History) -> None:
    """Add what a run has seen. Of two runs that end at one moment, one may be lost."""
    seen = {group: added for group, added in seen.items() if added[1]}
    if not seen:  # as of a run in which no test passed
        return
    try:
        volume = modal.Volume.from_name(VOLUME, create_if_missing=True, version=2)
        history = _read(volume, machine)
        for group, (at, tests) in seen.items():
            history[group] = at, {**history.get(group, (at, {}))[1], **tests}
        file = io.BytesIO(gzip.compress(json.dumps(history).encode()))
        with volume.batch_upload(force=True) as batch:
            batch.put_file(file, PATH.format(machine))
    except Exception as error:
        log.debug("could not share test times: %s", error)
