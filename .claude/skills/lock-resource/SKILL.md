---
name: lock-resource
description: Lock a shared test resource, such as a physical phone, Pixel 10a (android-pixel10a) or Pixel 5 (android-pixel5), so that only one agent uses it at a time, and release it afterwards. Use before any use of a listed resource - for a phone, before adb install, connectedAndroidTest, screenshots, logcat or any other adb command that targets it - even when the user does not mention other agents. Also use when the user says "/lock-resource <resource name>" or asks who is using a resource.
argument-hint: <resource name>
metadata:
  author: drehtuer
  managed-by: ansible-github (lock_resource_skill); changes made in other repositories are overwritten
---

# Lock a shared resource

Get exclusive use of a shared resource. Requested resource: `$ARGUMENTS`

If no resource is named above, pick the one the task needs from the list. If any
phone will do, take one that is free (`status`).

```bash
python3 "${CLAUDE_SKILL_DIR}/lock_resource.py" list
```

The script and the list, `resources.txt`, are next to this file. Other names are rejected, so that all agents use the
same one. If a resource is missing, tell the user: it has to be added in the ansible-github repository, in
`roles/github_repo/files/skills/lock-resource/resources.txt`.

## Your id

The lock file `/tmp/<resource>-in-use` holds the id of the agent that has the
resource. The script uses the session id (`CLAUDE_CODE_SESSION_ID`).

**Subagents share the session id of their parent**, so the script cannot tell
them apart. If you are a subagent, or not Claude Code, add `--id <unique id>` to
every command, for example `--id "$CLAUDE_CODE_SESSION_ID/<your task name>"`,
and use the same id each time.

## 1. Lock

```bash
python3 "${CLAUDE_SKILL_DIR}/lock_resource.py" acquire <resource> --timeout 0
```

| Exit code | Meaning |
| --- | --- |
| 0 | The resource is yours. Go on. |
| 3 | Another agent has it. Do not touch the resource; wait as below. |
| other | Error. You do **not** have the resource. |

To wait, run the same command without `--timeout`, as a background task
(`run_in_background`). It sleeps until the lock file changes and exits with 0
once the resource is yours. Do other work meanwhile, or tell the user who you
are waiting for. If you no longer need the resource, stop that task, then run
`release` in case it got the lock just before.

Use the resource only after an exit code of 0. Never edit or delete the lock
file by hand.

## 2. Use

Keep the lock only while you need the resource: build first, then lock. Before
going back to the resource after a long break, run `acquire` again; it confirms
that the lock is still yours.

### Phones

There is more than one phone, and all agents share the adb server. Name yours in
every command, or it may reach a phone that another agent has locked:

- Find its serial with `adb devices -l`; the `model:` field tells the phones
  apart. Over Wi-Fi the serial is `<IP>:<port>` or an mDNS name. The port can
  change even if `list` shows a fixed IP, so look it up each time.
- If the phone is not connected, find the current port of its IP with
  `adb mdns services` (`_adb-tls-connect._tcp`), then run
  `adb connect <IP>:<port>`.
- Use `adb -s <serial> ...`, and `ANDROID_SERIAL=<serial>` for Gradle. Without
  it, `connectedAndroidTest` and `installDebug` use **every** connected phone.
- Do not run `adb kill-server` or a bare `adb disconnect`: both cut off the
  other agents' phones too.

## 3. Release

```bash
python3 "${CLAUDE_SKILL_DIR}/lock_resource.py" release <resource>
```

Always release: also when the test failed, when you give up, and before you end
your turn, unless the user is to go on with the resource in this session.

## A lock that is never released

An agent that crashed leaves its lock behind.

```bash
python3 "${CLAUDE_SKILL_DIR}/lock_resource.py" status
```

This shows who has each resource and since when. A long time alone does not
prove that a lock is stale. Tell the user the id and the time and let them
decide; only when they agree, run `release <resource> --id <that id>`.

## Limits

The lock is a convention: it stops only agents that use this skill, on this
machine. A container with its own `/tmp` does not see the lock, so take it on
the host.
