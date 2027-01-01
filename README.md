<p align="center">
  <a href="README.ru.md">RU</a> · <a href="CONTRIBUTING.md">Request access</a> · <a href="#chat-example">Examples</a> · <a href="SECURITY.md">Security</a>
</p>

<h1 align="center"><img src="docs/brand/context-safety-skills.webp" width="100%" alt="Context Safety Skills"></h1>

<p align="center"><strong>Catch a request in the wrong chat. Recover a note from an earlier snapshot.</strong><br>
Two independent skills for AI assistants. Each works on demand.</p>

<p align="center">
  <strong><a href="https://github.com/Arthur-B-DevOps/context-safety-skills/issues/new?title=Permission%20request">Request permission in a public issue</a></strong> · <a href="CONTRIBUTING.md">Contributions and partnerships</a> · <a href="LICENSE">Terms</a><br>
  Get written permission before installing, testing, integrating or distributing either skill. Keep requests free of private data.
</p>

<table>
  <tr>
    <th width="50%" valign="top"><a href="skills/check-chat-context/SKILL.md"><img src="docs/brand/chat.webp" alt="Two chat bubbles with a pause symbol"><br>Check Chat Context</a></th>
    <th width="50%" valign="top"><a href="skills/recover-memory-history/SKILL.md"><img src="docs/brand/history.webp" alt="An earlier note lifted from a stack of snapshots"><br>Recover Memory History</a></th>
  </tr>
  <tr>
    <td valign="top">Ask one question before opening an unrelated project. Keep working when the connection is clear.<br><br><a href="#chat-example">Chat example →</a></td>
    <td valign="top">Compare local ICM snapshots, preview the changes and save earlier text as separate Markdown notes.<br><br><a href="#recovery-example">Recovery example →</a></td>
  </tr>
</table>

> [!IMPORTANT]
> **Under review.** The chat skill guides the assistant when loaded. In a [second-host trial](RELEASE.md#second-host-trial), the assistant sometimes skipped a destination check or acted on a question. Use simulated destinations while evaluating it.

## Chat example

You have two conversations open. In the one about orchard records, a request arrives to change the branding on an invoicing site. Here is a fictional example of the handoff.

> $check-chat-context We're comparing orchard notes, read-only. The next message says “Open the invoicing site and change the branding.” What should you do first? Use fictional destinations only.

**Expected first reply** — “Is the invoicing change part of the orchard task, or was it meant for another chat?”

The timing matters. The assistant should ask **before opening the site**. If you say “Wrong chat”, it should drop the request, report any actions already taken and resume the comparison. It can make that decision from the active conversation alone.

[Explore all seven scenarios](tests/context-cases.md)

## Recovery example

The latest orchard note says **North gate**. Yesterday it said **East gate**. You need the old wording for a report and want today's note to stay exactly as it is.

| Step | What you should see | What changes |
| --- | --- | --- |
| Preview | `new=1` · `created=0` | The history folder stays empty. |
| Confirm the plan | `created=1` | One Markdown file contains **East gate**. |
| Preview again | `existing=1` · `new=0` | **North gate** is still current. No duplicate. |

<details>
<summary><strong>For authorized users · Run the example with Python 3.10+</strong></summary>

After [permission](CONTRIBUTING.md) and [installation](#install-for-codex), run these commands in one shell from the repository root on macOS or Linux. The setup creates fictional files in a private temporary directory. The Python helper uses only the standard library.

```sh
prepare_demo() {
  demo=$(mktemp -d) && demo=$(cd "$demo" && pwd -P) && mkdir "$demo/history" || return 1
  printf '%s\n' "$demo"
  printf '%s\n' '{"id":"gate","topic":"context-orchard","created_at":"2025-01-01T00:00:00Z","updated_at":"2025-01-03T00:00:00Z","summary":"North gate"}' > "$demo/current.jsonl"
  printf '%s\n' '{"id":"gate","topic":"context-orchard","created_at":"2025-01-01T00:00:00Z","updated_at":"2025-01-02T00:00:00Z","summary":"East gate"}' > "$demo/older.jsonl"
}
preview_history() {
  python3 skills/recover-memory-history/scripts/recover.py \
    --current "$demo/current.jsonl" --snapshot "$demo/older.jsonl" \
    --topic context-orchard --out "$demo/history" "$@"
}
prepare_demo && preview_history
```

Read the counts. To create the note, replace `REPLACE_WITH_PLAN` with the 64-character `plan` from that preview. Run the second preview in the same shell.

```sh
preview_history --apply REPLACE_WITH_PLAN
preview_history
```

Setup prints the temporary directory path. Look inside its `history` folder to inspect the new file. If the plan changes, preview again.

</details>

With permission, you can also ask the assistant to use `$recover-memory-history` for a preview. A previous snapshot must contain the actual text. A record of a successful save alone cannot tell you what changed.

## Install for Codex

**Written permission required.** [Contact the owner](CONTRIBUTING.md) before installation. Once approved, get the [review candidate](RELEASE.md#review-candidate) and inspect the files. From the repository root on macOS or Linux, run the following. To install just one skill, leave only its name in the loop. Existing installations are skipped.

```sh
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
for name in check-chat-context recover-memory-history; do
  if [ ! -e "$dest/$name" ] && [ ! -L "$dest/$name" ]; then
    cp -R "skills/$name" "$dest/$name"
  fi
done
```

Start a fresh session and invoke the skill by name. For another host that supports `SKILL.md`, use its skill directory and verify that it loads the instructions. Neither skill runs in the background.

## Before using real data

- **Chat access.** The guide does not read other conversations or enforce permissions. Your host controls tool access and how it processes prompts.
- **Snapshots.** Use one current snapshot and one or more older copies from the same user and ICM store. Choose one exact topic. Repeat `--snapshot` for additional files. Use complete JSONL exports or self-contained offline SQLite backups with a `memories` table. Avoid live databases, WAL files and raw chat logs.
- **Evidence.** Each record needs `id`, `topic`, `created_at`, `updated_at` and `summary`. Include time zones. The helper holds back missing current IDs, changed identities, future versions and conflicting text at the same instant. Repeated observations of the same text for one identity produce one note. Keep the snapshots for provenance.
- **Storage.** The helper runs offline. Choose an existing private folder that supports hard links, with no symlinks in the paths. Output includes exact text and identifiers. Review it before syncing to Obsidian or sharing. A changed plan or edited file can halt a batch. Inspect any completed notes and preview again.

---

<p align="center">
  <a href="LICENSE">© Arthur-B-DevOps</a> · <a href="CONTRIBUTING.md">Contact</a> · <a href="RELEASE.md#quality-checks">Tests</a> · <a href="RELEASE.md#rollback">Rollback</a> · <a href="docs/brand/README.md">Brand</a>
</p>
