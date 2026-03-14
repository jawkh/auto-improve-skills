---
name: auto-improve-skills
description: Automated skill improvement using binary evals, iterative mutation, and optional human-in-the-loop feedback
user_invocable: true
argument: "<skill-path-or-name> [--mode autonomous|hitl] [--iterations N]"
---

# Auto-Improve Skills

Iteratively improve a Claude Code skill by running binary evals, grading outputs, and mutating the SKILL.md. Supports fully autonomous mode (objectively verifiable outputs) and human-in-the-loop mode (subjective outputs requiring human judgment).

**Core loop:** Snapshot skill → Run test prompts → Grade outputs → [Human review] → Mutate SKILL.md → Repeat

## Phase 0: Initialization

### Step 0.1: Parse Arguments

Parse the user's invocation to determine:

- **skill_path**: Path to the target skill directory (must contain a SKILL.md)
- **grading_mode**: `autonomous` (default) or `hitl`
- **max_iterations**: Maximum improvement iterations (default: 5)

If the user provided a skill name instead of a path, search for it:
1. Check installed plugins: glob for `**/skills/**/SKILL.md` in `~/.claude/plugins/`
2. Check current workspace: glob for `**/SKILL.md`
3. If multiple matches, ask the user to disambiguate

### Step 0.2: Validate Target Skill

1. Read the target skill's SKILL.md
2. Confirm it exists and is a valid skill (has frontmatter with `name`)
3. Read any files it references (scripts, templates, etc.)

### Step 0.3: Determine Grading Mode

If not specified via `--mode`:

Ask the user:
> Does this skill produce **objectively verifiable** outputs (file transforms, data extraction, structured generation) or **subjective** outputs (writing quality, design, tone, creativity)?
>
> - **Autonomous mode**: Binary evals graded by AI, no human intervention needed per iteration
> - **HITL mode**: Binary evals graded by AI + human review per iteration via the eval viewer

Default to `autonomous` if the user doesn't specify.

### Step 0.4: Create Workspace

Create the workspace directory next to the target skill:

```
<skill-name>-auto-improve-workspace/
├── evals/
├── snapshots/
│   └── v0/
├── iterations/
└── history.json
```

1. Create the directory structure
2. Copy the current SKILL.md to `snapshots/v0/SKILL.md`
3. Copy any skill-referenced files (scripts, templates) to `snapshots/v0/`
4. Initialize `history.json`:

```json
{
  "started_at": "<ISO timestamp>",
  "skill_name": "<from SKILL.md frontmatter>",
  "skill_path": "<absolute path to target skill directory>",
  "grading_mode": "<autonomous|hitl>",
  "max_iterations": 5,
  "current_best": "v0",
  "iterations": [
    {
      "version": "v0",
      "parent": null,
      "train_pass_rate": null,
      "test_pass_rate": null,
      "grading_result": "baseline",
      "is_current_best": true,
      "human_overrides": 0,
      "human_feedback_count": 0
    }
  ]
}
```

## Phase 1: Eval Design

### Step 1.1: Generate Evals

Spawn the **eval-designer** agent:

```
Agent (eval-designer):
  skill_path: <target skill directory>
  output_path: <workspace>/evals/evals.json
  grading_mode: <autonomous|hitl>
```

### Step 1.2: User Confirmation

Present the generated evals to the user for review:

1. Display each eval's prompt and assertions in a readable format
2. Ask the user to confirm, modify, or add evals
3. Apply any user changes to `evals.json`

### Step 1.3: Train/Test Split

Split the confirmed evals 60/40:

1. Randomly assign evals to train or test sets (use `python3 -c` for randomization)
2. Write `<workspace>/evals/train.json` (60% of evals — at least 4)
3. Write `<workspace>/evals/test.json` (40% of evals — at least 2)
4. Tell the user the split: "Using N evals for training, M for testing"

**Important:** The test set is never shown to the mutator and is only used for final validation.

## Phase 2: Improvement Loop

Repeat for up to `max_iterations` iterations (or until perfect on both train and test):

### Step 2.1: Execute Train Evals

For each eval in `train.json`, spawn an **executor** agent in parallel:

```
Agent (executor) — one per eval, run in parallel:
  skill_md_path: <workspace>/snapshots/<current_version>/SKILL.md
  prompt: <eval prompt>
  input_files: <eval files>
  outputs_dir: <workspace>/iterations/<current_version>/eval-<id>/outputs/
  transcript_path: <workspace>/iterations/<current_version>/eval-<id>/transcript.md
```

Also write `eval_metadata.json` to each eval directory before spawning:
```json
{
  "eval_id": <id>,
  "prompt": "<eval prompt>",
  "expected_output": "<expected output description>"
}
```

Save timing data from each executor's task completion notification to `<workspace>/iterations/<current_version>/eval-<id>/timing.json`.

### Step 2.2: Grade Outputs

For each completed executor, spawn a **grader** agent in parallel:

```
Agent (grader) — one per eval, run in parallel:
  expectations: <eval expectations list>
  transcript_path: <workspace>/iterations/<current_version>/eval-<id>/transcript.md
  outputs_dir: <workspace>/iterations/<current_version>/eval-<id>/outputs/
```

### Step 2.3: Human Review (HITL Mode Only)

**Skip this step entirely in autonomous mode.**

In HITL mode:

1. Launch the eval viewer for the current iteration:
   ```bash
   python3 /Users/jonathanaw/.claude/plugins/cache/claude-plugins-official/skill-creator/d5c15b861cd2/skills/skill-creator/eval-viewer/generate_review.py \
     <workspace>/iterations/<current_version>/ \
     --skill-name <skill_name> \
     --port 3117
   ```

   If this is not the first iteration, also pass:
   ```
   --previous-workspace <workspace>/iterations/<previous_version>/
   ```

2. Tell the user:
   > The eval viewer is open at http://localhost:3117. Review the outputs and leave feedback on any that need improvement. Click "Submit All Reviews" when done, then tell me to continue.

3. Wait for the user to confirm they've submitted reviews

4. Read `<workspace>/iterations/<current_version>/feedback.json`

5. Process human feedback:
   - For each review with non-empty `feedback`: this is a "soft fail" for the mutator, even if the automated grade was PASS
   - For each review with `override_verdict`: update the grading result accordingly
   - Count overrides and feedback for `history.json`

6. Stop the eval viewer server (kill the Python process)

### Step 2.4: Aggregate Train Scores

1. Run the aggregation script:
   ```bash
   python3 <plugin-path>/skills/auto-improve-skills/scripts/aggregate_scores.py <workspace>
   ```

2. Compute the overall train pass rate (incorporating any human overrides from Step 2.3)

3. Update `history.json` with the train pass rate for this iteration

### Step 2.5: Check for Early Exit

If train pass rate is 100% (and no human complaints in HITL mode):

1. Run the test set (same as Step 2.1 + 2.2 but using `test.json`)
2. Compute test pass rate
3. If test pass rate is also 100%: **stop — skill is perfect**
4. If test pass rate is acceptable (≥80%): **stop — skill is good enough**
5. Otherwise: continue iterating (test set failures reveal generalization issues)

Update `history.json` with test pass rate.

### Step 2.6: Prepare Mutation Brief

Build `<workspace>/iterations/<current_version>/mutation_brief.json`:

1. For each failing eval (automated FAIL or human soft-fail):
   - Extract the failure **category** from the evidence (output_format, content_completeness, accuracy, process, tone, etc.)
   - Extract the failure **evidence** from grading.json (the grader's evidence field)
   - **DO NOT include assertion text** — the mutator must not see what assertions say
   - Include human feedback text if available (HITL mode)

2. Build iteration history from `history.json` — what was tried before and what the pass rates were

### Step 2.7: Mutate SKILL.md

Spawn the **mutator** agent:

```
Agent (mutator):
  mutation_brief_path: <workspace>/iterations/<current_version>/mutation_brief.json
```

The mutator writes the new SKILL.md to `<workspace>/snapshots/<next_version>/SKILL.md`.

### Step 2.8: Update History

1. Copy any skill-referenced files to the new snapshot directory
2. Add a new iteration entry to `history.json`:
   ```json
   {
     "version": "<next_version>",
     "parent": "<current_version>",
     "train_pass_rate": null,
     "test_pass_rate": null,
     "grading_result": "pending",
     "is_current_best": false,
     "human_overrides": 0,
     "human_feedback_count": 0
   }
   ```
3. Increment the version counter and continue the loop

## Phase 3: Finalization

### Step 3.1: Run Test Set on Best Candidate

1. Identify the best candidate by highest train pass rate
2. Run the full test set against it (executor + grader, same as Phase 2)
3. Record test pass rate in `history.json`

### Step 3.2: Overfitting Detection

Check for overfitting using 5 mechanisms:

1. **Train/test divergence**: If test pass rate is >20% below train pass rate, the skill may have overfit
2. **Review iteration history**: Did train scores keep improving while test stayed flat?
3. **Length check**: Is the final SKILL.md significantly longer than v0? (>15% longer suggests prompt bloat)

If overfitting is detected:
- Fall back to the version with the best **test** score (not train score)
- Warn the user: "Overfitting detected — falling back to version X which generalizes better"

### Step 3.3: Final Human Sign-off (HITL Mode)

In HITL mode:

1. Run the eval viewer one final time showing the best candidate's outputs
2. Ask the user to confirm: "The best version is vN with X% train / Y% test pass rate. Apply this as the new skill?"
3. Wait for user confirmation before applying

In autonomous mode:

1. Show a summary of results
2. Ask: "Apply vN (train: X%, test: Y%) as the improved skill?"

### Step 3.4: Apply Winner

1. Copy the winning SKILL.md back to the original skill path
2. Copy any modified support files (scripts, templates)
3. Tell the user what was applied and where

### Step 3.5: Generate Report

Write `<workspace>/report.md`:

```markdown
# Auto-Improve Report: <skill_name>

## Summary
- Mode: <autonomous|hitl>
- Iterations: <N>
- Best version: <vN>
- Train pass rate: <X%> (v0: <Y%>)
- Test pass rate: <X%>

## Iteration History

| Version | Train | Test | Result | Changes |
|---------|-------|------|--------|---------|
| v0 | 65% | - | baseline | - |
| v1 | 80% | - | won | Added output format section |
| v2 | 100% | 85% | won | Clarified content requirements |

## Key Improvements
- <What changed between v0 and the final version>

## Overfitting Analysis
- Train/test gap: <X%>
- Length change: <+/-X%>
- Assessment: <no overfitting detected / mild overfitting / overfitting detected>
```

### Step 3.6: Optional Post-Loop Review (Autonomous Mode)

In autonomous mode, offer to show the eval viewer for a post-loop review:

> "Would you like to review the outputs in the eval viewer? (This is optional — the improvement loop is complete.)"

If yes, launch the eval viewer with the best version's workspace.

## Key Design Principles

1. **Binary evals only** — no scales, no rubrics. Pass or fail reduces noise and simplifies the mutation signal.
2. **Train/test split** — prevents the mutator from gaming the eval set. The test set is never exposed to the mutator.
3. **Assertion blinding** — the mutator sees failure evidence and categories, never assertion text. This forces structural improvements over assertion gaming.
4. **Length constraint** — SKILL.md must stay approximately the same length. This prevents prompt bloat and forces tradeoffs.
5. **Human feedback is additive** — in HITL mode, human feedback supplements automated grading. It doesn't replace it.

## Error Handling

- **Executor failure**: If an executor agent fails completely, log the error and treat all assertions as FAIL
- **Grader failure**: If a grader fails, re-run once. If it fails again, skip that eval for this iteration
- **Mutator failure**: If the mutator fails, retry with a simplified brief (just top 3 failures). If it fails again, stop the loop
- **No improvement**: If 2 consecutive iterations show no improvement on train set, stop early
- **Eval viewer issues**: If the eval viewer fails to launch, fall back to showing outputs inline and asking for text feedback
