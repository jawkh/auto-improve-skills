# auto-improve-skills

A Claude Code plugin that iteratively improves existing skills using binary evals, automated grading, and targeted SKILL.md mutations. Inspired by Karpathy's autoresearch methodology.

## How It Works

**Core loop:** Snapshot skill → Run test prompts → Grade outputs → [Human review] → Mutate SKILL.md → Repeat

The plugin analyzes a target skill, generates binary evals (pass/fail assertions), runs the skill against those evals, grades the outputs, identifies failure patterns, and mutates the SKILL.md to address root causes. This loop repeats until the skill passes all evals or hits the iteration limit.

## Grading Modes

### Autonomous Mode (default)
For skills with objectively verifiable outputs (file transforms, data extraction, structured generation). The loop runs without human intervention after initial eval confirmation.

### Human-in-the-Loop (HITL) Mode
For skills with subjective outputs (writing quality, design, tone, creativity). After each iteration, outputs are presented in the eval viewer for human review. Human feedback supplements automated grading and reaches the mutator alongside failure evidence.

## Usage

```
/auto-improve-skills /path/to/my-skill
/auto-improve-skills my-skill-name --mode hitl
/auto-improve-skills /path/to/my-skill --mode autonomous --iterations 8
```

## Phases

1. **Init** — Locate target skill, create workspace, snapshot v0, determine grading mode
2. **Eval Design** — Generate 6-10 binary evals, user confirms, 60/40 train/test split
3. **Improvement Loop** — Execute → Grade → [Human Review] → Mutate → Repeat (up to N iterations)
4. **Finalization** — Run test set on best candidate, detect overfitting, apply winner, generate report

## Overfitting Prevention

Five mechanisms prevent the mutator from gaming the eval set:

1. **Train/test split** (60/40) — winner validated on held-out test set
2. **Assertion blinding** — mutator sees failure evidence, not assertion text
3. **Length constraint** — SKILL.md stays approximately the same length (±15%)
4. **Generalization instruction** — mutator told to find patterns, not memorize fixes
5. **Overfitting detection** — if test score >20% below train, falls back to best generalizer

## Plugin Structure

```
auto-improve-skills/
├── .claude-plugin/
│   └── plugin.json
├── skills/
│   └── auto-improve-skills/
│       ├── SKILL.md              # Main orchestration
│       ├── agents/
│       │   ├── eval-designer.md  # Generates binary evals
│       │   ├── executor.md       # Runs skill against test prompts
│       │   ├── grader.md         # Binary pass/fail grading
│       │   └── mutator.md        # Analyzes failures, mutates SKILL.md
│       ├── scripts/
│       │   └── aggregate_scores.py
│       └── references/
│           └── schemas.md
├── README.md
└── CLAUDE.md
```

## Runtime Workspace

Created next to the target skill during execution:

```
<skill-name>-auto-improve-workspace/
├── evals/
│   ├── evals.json, train.json, test.json
├── snapshots/
│   ├── v0/SKILL.md, v1/SKILL.md, ...
├── iterations/
│   ├── v0/eval-1/{outputs/, transcript.md, grading.json}
│   └── v1/eval-1/{outputs/, transcript.md, grading.json}
├── history.json
└── report.md
```

## Dependencies

- Python 3.8+ (for `aggregate_scores.py`)
- skill-creator plugin (for eval viewer in HITL mode)
