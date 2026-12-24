# Managed by ansible-github; changes made in other repositories are overwritten.
# No shebang: the file is not executable, run it with python3. The repositories
# format Python differently, so their ruff leaves this file alone:
# ruff: noqa
# fmt: off
"""Lock a shared resource so that only one agent uses it at a time.

/tmp/<resource>-in-use holds the id of the agent that has the resource; a
missing or empty file means it is free. Exit codes: 0 ok, 1 error, 2 wrong
usage, 3 another agent has the resource.
"""

import argparse
import ctypes
import fcntl
import os
import re
import select
import sys
import time
from contextlib import contextmanager
from pathlib import Path

RESOURCES = Path(__file__).resolve().parent / "resources.txt"
BUSY = 3

# <sys/inotify.h>
IN_MODIFY = 0x002
IN_ATTRIB = 0x004  # also sent when the file is deleted
IN_MOVE_SELF = 0x800


def resources():
    """Return {name: description} from resources.txt."""
    found = {}
    for line in RESOURCES.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            name, _, description = line.strip().partition(" ")
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
                sys.exit(f"{RESOURCES}: invalid name {name!r}")
            found[name] = description.strip()
    return found


def lock_path(resource):
    # /tmp on purpose: all agents have to find the file. It holds no secret,
    # its name comes from resources.txt, and symlinks are never followed.
    return f"/tmp/{resource}-in-use"  # NOSONAR


@contextmanager
def opened(path):
    """Open the lock file, created if missing, and yield its descriptor.

    The flock makes "read the id, then write mine" one step for all agents. It
    is held for that moment only: what locks the resource is the id in the file.
    """
    while True:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                current = os.path.samestat(os.fstat(fd), os.stat(path))
            except FileNotFoundError:
                current = False
            if current:
                yield fd
                return
        finally:
            os.close(fd)
        # Deleted between open and flock: start again with the new file.


def read_id(fd):
    return os.pread(fd, 4096, 0).decode(errors="replace").strip()


def write_id(fd, agent):
    os.ftruncate(fd, 0)
    os.pwrite(fd, f"{agent}\n".encode() if agent else b"", 0)


def watch(fd):
    """Return an inotify descriptor that reports changes of the open file."""
    libc = ctypes.CDLL(None, use_errno=True)
    notify = libc.inotify_init1(os.O_CLOEXEC)
    # Through /proc, so that it is this very file and not a successor.
    target = f"/proc/self/fd/{fd}".encode()
    mask = IN_MODIFY | IN_ATTRIB | IN_MOVE_SELF
    if notify < 0 or libc.inotify_add_watch(notify, target, mask) < 0:
        error = ctypes.get_errno()
        raise OSError(error, f"inotify: {os.strerror(error)}")
    return notify


def agent_gone():
    """True if the Claude Code process that started this script has ended."""
    pid = os.environ.get("CLAUDE_PID", "")
    return pid.isdigit() and not os.path.exists(f"/proc/{pid}")


def try_lock(path, agent):
    """Lock the resource if it is free.

    Return who had it before ("" if it was free) and, if that is another agent,
    an inotify descriptor that reports the next change of the lock file.
    """
    with opened(path) as fd:
        holder = read_id(fd)
        if not holder:
            write_id(fd, agent)
            if read_id(fd) != agent:
                sys.exit(f"{path}: could not write the id")
        if holder in ("", agent):
            return holder, None
        # Watch before the flock is gone, so that no change is missed.
        return holder, watch(fd)


def wait_for_change(notify, deadline):
    """Wait for a change of the lock file; False if the time is up."""
    try:
        left = None if deadline is None else max(0, deadline - time.monotonic())
        return bool(select.select([notify], [], [], left)[0])
    finally:
        os.close(notify)


def acquire(resource, agent, timeout):
    deadline = None if timeout is None else time.monotonic() + timeout
    announced = None
    while True:
        # A waiter that outlived its agent must not take the resource.
        if agent_gone():
            sys.exit("The agent that was waiting has ended.")
        holder, notify = try_lock(lock_path(resource), agent)
        if notify is None:
            already = "already " if holder else ""
            print(f"{resource}: {already}locked by you ({agent})")
            return 0
        if holder != announced:
            print(f"{resource}: in use by {holder}", flush=True)
            announced = holder
        if not wait_for_change(notify, deadline):
            return BUSY


def release(resource, agent):
    with opened(lock_path(resource)) as fd:
        holder = read_id(fd)
        if holder == agent:
            write_id(fd, "")
            print(f"{resource}: released")
        elif holder:
            print(f"{resource}: not yours, in use by {holder}", file=sys.stderr)
            return 1
        else:
            print(f"{resource}: was not locked")
    return 0


def status(names):
    for name in names:
        try:
            fd = os.open(lock_path(name), os.O_RDONLY | os.O_NOFOLLOW)
        except FileNotFoundError:
            holder = ""
        else:
            holder = read_id(fd)
            since = time.localtime(os.fstat(fd).st_mtime)
            os.close(fd)
        if holder:
            print(f"{name}: in use by {holder} since {time.strftime('%F %T', since)}")
        else:
            print(f"{name}: free")
    return 0


def main():
    known = resources()
    parser = argparse.ArgumentParser(description="Lock a shared resource.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="show the known resources")
    sub = commands.add_parser("status", help="show who uses a resource")
    sub.add_argument("resource", nargs="?", choices=known)
    for command, text in (("acquire", "lock a resource"), ("release", "free it")):
        sub = commands.add_parser(command, help=text)
        sub.add_argument("resource", choices=known)
        sub.add_argument("--id", default=os.environ.get("CLAUDE_CODE_SESSION_ID"),
                         help="your unique id (default: Claude Code session id)")
        if command == "acquire":
            sub.add_argument("--timeout", type=float, metavar="SECONDS",
                             help="stop waiting after this time (default: never)")
    args = parser.parse_args()

    if args.command == "list":
        for name, description in known.items():
            print(f"{name}  {description}")
        return 0
    # The name as resources.txt has it, so that no path is built from input.
    names = [name for name in known if args.resource in (None, name)]
    if args.command == "status":
        return status(names)
    agent = (args.id or "").strip()
    if not agent or "\n" in agent or len(agent) > 200:
        parser.error("a unique one-line --id is needed")
    if args.command == "acquire":
        return acquire(names[0], agent, args.timeout)
    return release(names[0], agent)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
