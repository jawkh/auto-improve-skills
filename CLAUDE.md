# auto-improve-skills — Claude Code Guidance

Extends: [Coding CLAUDE.md](../CLAUDE.md)

## Project Overview

Plugin that iteratively improves Claude Code skills via binary evals, automated grading, and SKILL.md mutation. Two modes: autonomous (AI-only grading) and HITL (human review per iteration via skill-creator's eval viewer).

## Architecture

- **SKILL.md**: Orchestrates 4 phases (init, eval design, improvement loop, finalization)
- **Agents**: eval-designer (sonnet), executor (sonnet), grader (sonnet), mutator (opus)
- **Scripts**: `aggregate_scores.py` for pass rate computation
- **Schemas**: `references/schemas.md` defines all JSON formats

## Key Design Decisions

- Binary evals only (no scales) to reduce grading noise
- 60/40 train/test split to prevent overfitting
- Assertion blinding: mutator never sees assertion text
- Length constraint: SKILL.md must stay ±15% of original size
- Grading.json is compatible with skill-creator's schema
- HITL mode reuses skill-creator's eval viewer (generate_review.py)

## Integration Points

- **skill-creator eval viewer**: Used for HITL mode human review. Located at `~/.claude/plugins/cache/claude-plugins-official/skill-creator/*/skills/skill-creator/eval-viewer/generate_review.py`
- **feedback.json**: Same format as skill-creator's feedback schema
- **grading.json**: Compatible with skill-creator's grading schema (minus eval_feedback field)

## Development Notes

- Agents run as subagents via the Agent tool, not as separate processes
- Executor agents run in parallel (one per eval) for speed
- Grader agents also run in parallel after executors complete
- The mutator runs sequentially (needs all grading results)
- Test set is NEVER shown to the mutator — only used for validation
