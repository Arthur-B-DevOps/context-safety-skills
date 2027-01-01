<a href="README.md"><img src="docs/brand/mark.svg" width="40" alt="Context Safety Skills"></a>

[Context Safety Skills](README.md) · [Review status](RELEASE.md) · [Rollback](RELEASE.md#rollback)

# Reporting a safety problem

A wrong-project action, disclosure of private content, accidental write during preview or replacement of an existing file is a safety issue.

Stop using the affected version. Preserve your originals and record the commit ID. Use private vulnerability reporting on the repository if available. If unavailable, open a minimal issue asking for a private contact without describing the sensitive details. Share only fictional reproductions. Never attach private conversations, snapshots or credentials.

## Where protection ends

| Skill | Boundary |
| --- | --- |
| [Check Chat Context](skills/check-chat-context/SKILL.md) | The host must load and follow the instructions. Scope checks cannot enforce operating-system permissions. See the [second-host trial](RELEASE.md#second-host-trial). |
| [Recover Memory History](skills/recover-memory-history/SKILL.md) | Use trusted snapshots and a private output directory under your control. Another user with write access can alter those files. The helper exports exact text without redaction. Review notes before syncing them. |
