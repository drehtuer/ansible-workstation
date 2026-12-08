# Security policy

ansible-workstation is a personal project, maintained by one person in their own
time. This file says how to report a vulnerability and what to expect back.

## Reporting a vulnerability

**Please do not open a public issue for a vulnerability.** A public issue is a
disclosure, whatever its title.

Use GitHub's private vulnerability reporting:
[report a vulnerability][new].
It keeps the report private until there is a fix, and the report, the fix and
the advisory stay in one place.

What helps most:

- What an attacker gains, and under which conditions.
- The steps to reproduce it, and the environment you saw it in.
- The commit or release it was found in.

## What to expect

- A first reply within about **7 days**. This is a hobby project, so that is
  an honest estimate rather than a service level; if you have heard nothing,
  say so on the same report.
- A fix as soon as possible for anything exploitable, and coordinated
  disclosure: please allow 90 days, or until a fixed release is out, whichever
  comes first.
- Credit in the advisory, unless you prefer not to be named.

## Supported versions

Only the latest release, or `main` where there are no releases. Fixes are
not backported.

[new]: https://github.com/drehtuer/ansible-workstation/security/advisories/new
