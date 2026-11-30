---
inclusion: always
---

# Activity log

`activity_log.json` at the repo root is the project's activity record and is committed to git.

## Automatic entries (hooks in `.kiro/hooks/`)

- `UserPromptSubmit`: the user's prompt, truncated to 500 characters, secrets masked.
- `PostToolUse`: tool name and file paths for file edits and shell commands. Tool output and file contents are not stored.
- `Stop`: end of each agent turn.

## Entries the agent must add

At the end of every task that changes files, data, or decisions, add one summary entry:

```
python3 scripts/log_activity.py note --kind <task|decision|data|demo|issue> \
  --summary "<what changed and why, one or two sentences>" --files <changed files>
```

- Use `decision` when the user chooses something (stack, scope, naming), and quote the choice.
- Use `issue` for known problems left open.
- Write the summary so someone reading only the log understands what happened.

## Rules

- Never put API keys, tokens, passwords or personal data in a summary.
- Never edit or delete existing entries. If an entry is wrong, add a new entry that corrects it.
- Commit `activity_log.json` together with the changes it describes.
