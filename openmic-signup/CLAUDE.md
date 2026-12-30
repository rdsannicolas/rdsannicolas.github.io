# OpenMic Signup

A webpage that helps musicians sign up for an open mic at a particular place, then emails the host a list of participants.

This project uses spec driven development. The specs decide what gets built, and the code follows them.

## Workflow

Work through these files in order. Each has a `Status:` line near the top, either `Draft` or `Approved`.

1. `specs/requirements.md`: what it should do, and for whom. Roland writes it; Claude asks questions, finds gaps and tidies the wording.
2. `specs/design.md`: how it will work. Claude drafts it once the requirements are approved.
3. `specs/tasks.md`: small build steps in order. Claude drafts it once the design is approved.
4. Code: one task at a time, once the tasks are approved.

## Rules

- Do not write or change code until all three specs are `Approved`. The existing `index.html` placeholder predates this rule.
- Only Roland approves a spec. Change a status to `Approved` only when Roland says so.
- Do not guess at missing requirements. Ask, or list them under "Open questions".
- If a requirement changes, update `requirements.md` first, then the design and tasks, then the code. Set each changed spec back to `Draft` until Roland approves it again.
- Each design section and task names the requirements it covers, such as "Covers: 1.2, 3.1".
- Build one task at a time. Check it against its requirements, mark it done in `tasks.md`, then stop for review.
- Do not add features that no requirement asks for. Suggest them instead.

## Writing requirements

Number each requirement, and number its acceptance criteria under it (1.1, 1.2). Each criterion must be something we can test. Use these patterns:

- Always true: The system shall [do something].
- Event: When [something happens], the system shall [do something].
- State: While [something is true], the system shall [do something].
- Problem: If [something goes wrong], then the system shall [do something].

## Privacy

This repo and its site are public, including these specs. Never commit real host emails, musician details, passwords or keys. Use made-up examples such as `host@example.com`.
