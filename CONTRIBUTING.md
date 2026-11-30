# Contributing to Ustaad AI

Thanks for helping improve Ustaad AI. This repository uses small, reviewable pull requests and keeps production stable.

## Ground rules

- Do not push directly to `main`.
- Do not commit secrets, real customer data, recordings or private images.
- Do not weaken diagnosis grounding, safety rules, media validation or billing confirmation to make a test pass.
- Do not add dependencies or change deployment configuration without explaining why.
- Keep changes focused. Documentation-only work should not modify application code.
- Ask the project maintainer before changing production settings, merging risky code or deploying.

## Branch workflow

Start from the latest `main`:

```bash
git switch main
git pull --ff-only origin main
git switch -c docs/short-description
```

Suggested branch prefixes:

- `docs/` — documentation and examples
- `fix/` — bug fixes
- `feat/` — product features (only when feature development is reopened)
- `test/` — test-only changes
- `chore/` — maintenance and tooling

Use one branch per independently reviewable task. Do not combine unrelated README, API, deployment and code changes into one PR.

## Commit messages

Use a short conventional-style prefix and describe the actual change:

```text
docs(readme): clarify project overview and setup
docs(setup): add local development guide
docs(troubleshooting): document common API failures
docs(api): document request and response contracts
docs(contributing): add pull request workflow
```

Make commits when a coherent unit of work is complete. Do not create empty commits or split one trivial edit into meaningless commits merely to increase a count. The useful goal is a clear contribution history.

## Pull request expectations

Before opening a PR:

1. Rebase is not required; keep the branch based on current main and resolve conflicts carefully.
2. Review `git diff` and ensure only the intended files changed.
3. Run relevant checks.
4. Run `git diff --check`.
5. Confirm no environment files, credentials, generated output or unrelated files are included.

PR description should include:

- **Purpose:** what problem the change solves.
- **Changes:** concise list of files/sections changed.
- **Validation:** exact commands run and their results.
- **Limitations:** anything not verified.
- **Screenshots:** for visual documentation changes, where useful.

Use a normal merge commit when the maintainer approves. Do not squash or rebase-merge unless the maintainer explicitly requests a different merge strategy.

## Documentation standards

- Describe current behaviour, not intended future behaviour.
- Verify endpoint names, fields, defaults and limits against the implementation or live OpenAPI schema.
- Never invent API examples and present them as real responses.
- Mark illustrative values and sample customers clearly.
- Keep links relative within the repository where possible.
- Prefer concise steps that a new contributor can actually follow.
- Do not publish internal credentials, personal data or private support details.

## Testing

### Frontend

Run from `frontend/`:

```bash
npm ci
npm test
npm run lint
npx tsc --noEmit
npm run build
```

### Backend

Run from the repository root with the backend virtual environment active:

```bash
python -m compileall -q backend/app backend/tests
python -m pytest -q backend/tests
```

For documentation-only PRs, at minimum run:

```bash
git diff --check
```

If documentation contains commands or API examples, verify them against the current project before submitting.

## Current production freeze

Ustaad AI is in a production freeze. Routine documentation, typo corrections and non-invasive repository housekeeping are welcome. Do not add product features, change user-facing behaviour, change dependencies, or alter deployment settings without explicit approval from the project maintainer.

## Suggested small documentation tasks

Good independently reviewable contributions include:

- Improve the root README and link the maintained documentation.
- Add or clarify local setup instructions.
- Document troubleshooting for CORS, Render cold starts, media validation and provider errors.
- Document the actual API request/response contracts.
- Maintain this contribution guide as the workflow evolves.

Each task should be its own branch and PR so the contribution history accurately reflects the work.
