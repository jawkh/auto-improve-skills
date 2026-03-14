# JSON Schemas

This document defines the JSON schemas used by auto-improve-skills.

---

## evals.json

Defines the full eval set for a skill. Located at `<workspace>/evals/evals.json`.

```json
{
  "skill_name": "example-skill",
  "grading_mode": "autonomous",
  "evals": [
    {
      "id": 1,
      "prompt": "User's example prompt",
      "expected_output": "Description of expected result",
      "files": ["evals/files/sample1.pdf"],
      "expectations": [
        "The output includes X",
        "The skill used script Y"
      ]
    }
  ]
}
```

**Fields:**
- `skill_name`: Name matching the target skill's frontmatter
- `grading_mode`: `"autonomous"` or `"hitl"` — determines whether human review is required per iteration
- `evals[].id`: Unique integer identifier
- `evals[].prompt`: The task to execute
- `evals[].expected_output`: Human-readable description of success
- `evals[].files`: Optional list of input file paths (relative to skill root)
- `evals[].expectations`: List of binary assertions (pass/fail only)

---

## train.json / test.json

Subsets of evals.json after 60/40 split. Same schema as `evals.json` but with a subset of the `evals` array. Located at `<workspace>/evals/train.json` and `<workspace>/evals/test.json`.

---

## history.json

Tracks iteration progression. Located at `<workspace>/history.json`.

```json
{
  "started_at": "2026-01-15T10:30:00Z",
  "skill_name": "pdf",
  "skill_path": "/path/to/target/skill",
  "grading_mode": "autonomous",
  "max_iterations": 5,
  "current_best": "v2",
  "iterations": [
    {
      "version": "v0",
      "parent": null,
      "train_pass_rate": 0.65,
      "test_pass_rate": null,
      "grading_result": "baseline",
      "is_current_best": false,
      "human_overrides": 0,
      "human_feedback_count": 0
    },
    {
      "version": "v1",
      "parent": "v0",
      "train_pass_rate": 0.75,
      "test_pass_rate": null,
      "grading_result": "won",
      "is_current_best": false,
      "human_overrides": 0,
      "human_feedback_count": 0
    },
    {
      "version": "v2",
      "parent": "v1",
      "train_pass_rate": 1.0,
      "test_pass_rate": 0.85,
      "grading_result": "won",
      "is_current_best": true,
      "human_overrides": 0,
      "human_feedback_count": 0
    }
  ]
}
```

**Fields:**
- `started_at`: ISO timestamp of when improvement started
- `skill_name`: Name of the skill being improved
- `skill_path`: Absolute path to the target skill directory
- `grading_mode`: `"autonomous"` or `"hitl"`
- `max_iterations`: Maximum number of improvement iterations
- `current_best`: Version identifier of the best performer
- `iterations[].version`: Version identifier (v0, v1, ...)
- `iterations[].parent`: Parent version this was derived from
- `iterations[].train_pass_rate`: Pass rate on training evals
- `iterations[].test_pass_rate`: Pass rate on test evals (null until test set is run)
- `iterations[].grading_result`: `"baseline"`, `"won"`, `"lost"`, or `"tie"`
- `iterations[].is_current_best`: Whether this is the current best version
- `iterations[].human_overrides`: Count of automated grades overridden by human (HITL mode)
- `iterations[].human_feedback_count`: Count of evals with human feedback (HITL mode)

---

## grading.json

Output from the grader agent. Located at `<workspace>/iterations/<version>/eval-<id>/grading.json`.

Compatible with skill-creator's grading.json schema.

```json
{
  "expectations": [
    {
      "text": "The output includes the name 'John Smith'",
      "passed": true,
      "evidence": "Found in transcript Step 3: 'Extracted names: John Smith, Sarah Johnson'"
    },
    {
      "text": "The spreadsheet has a SUM formula in cell B10",
      "passed": false,
      "evidence": "No spreadsheet was created. The output was a text file."
    }
  ],
  "summary": {
    "passed": 1,
    "failed": 1,
    "total": 2,
    "pass_rate": 0.50
  },
  "execution_metrics": {
    "tool_calls": {
      "Read": 5,
      "Write": 2,
      "Bash": 8
    },
    "total_tool_calls": 15,
    "total_steps": 6,
    "errors_encountered": 0,
    "output_chars": 12450,
    "transcript_chars": 3200
  },
  "timing": {
    "executor_duration_seconds": 165.0,
    "grader_duration_seconds": 26.0,
    "total_duration_seconds": 191.0
  },
  "claims": [
    {
      "claim": "The form has 12 fillable fields",
      "type": "factual",
      "verified": true,
      "evidence": "Counted 12 fields in field_info.json"
    }
  ],
  "user_notes_summary": {
    "uncertainties": [],
    "needs_review": [],
    "workarounds": []
  }
}
```

**Fields:**
- `expectations[]`: Graded expectations with evidence
  - `text`: The original expectation text
  - `passed`: Boolean pass/fail
  - `evidence`: Specific quote or description supporting the verdict
- `summary`: Aggregate pass/fail counts
  - `pass_rate`: Fraction passed (0.0 to 1.0)
- `execution_metrics`: Tool usage and output size (from executor's metrics.json, if available)
- `timing`: Wall clock timing (from timing.json, if available)
- `claims`: Extracted and verified claims from the output
- `user_notes_summary`: Issues flagged by the executor

**Note:** Unlike skill-creator's grading.json, this schema omits `eval_feedback` — the auto-improve loop does not feed eval improvement suggestions back to the mutator, as the eval set is fixed after Phase 1.

---

## feedback.json

Human feedback from HITL mode. Located at `<workspace>/iterations/<version>/feedback.json`.

Compatible with skill-creator's feedback.json format.

```json
{
  "reviews": [
    {
      "run_id": "eval-1",
      "feedback": "The tone is too formal for a casual blog post. Should be conversational.",
      "timestamp": "2026-01-15T10:45:00Z",
      "override_verdict": "fail"
    },
    {
      "run_id": "eval-2",
      "feedback": "",
      "timestamp": "2026-01-15T10:46:00Z",
      "override_verdict": null
    }
  ]
}
```

**Fields:**
- `reviews[].run_id`: Matches the eval run directory name
- `reviews[].feedback`: Free-text human feedback (empty string = no feedback)
- `reviews[].timestamp`: ISO timestamp of when feedback was submitted
- `reviews[].override_verdict`: Optional `"pass"` or `"fail"` to override automated grade. `null` = accept automated grade.

---

## mutation_brief.json

Input to the mutator agent. Generated by the orchestrator. Located at `<workspace>/iterations/<version>/mutation_brief.json`.

```json
{
  "iteration": 2,
  "current_skill_path": "/path/to/snapshots/v1/SKILL.md",
  "train_pass_rate": 0.70,
  "failure_evidence": [
    {
      "eval_id": 3,
      "category": "output_format",
      "evidence": "Output was plain text instead of structured markdown with headers",
      "human_feedback": null
    },
    {
      "eval_id": 5,
      "category": "content_completeness",
      "evidence": "Missing the conclusion section entirely",
      "human_feedback": "The skill seems to run out of steam halfway through longer prompts"
    }
  ],
  "iteration_history": [
    {
      "version": "v0",
      "train_pass_rate": 0.50,
      "changes_made": "baseline"
    },
    {
      "version": "v1",
      "train_pass_rate": 0.70,
      "changes_made": "Added explicit output format section with markdown template"
    }
  ]
}
```

**Fields:**
- `iteration`: Current iteration number
- `current_skill_path`: Path to the current SKILL.md snapshot
- `train_pass_rate`: Current train set pass rate
- `failure_evidence[]`: Blinded failure information (no assertion text)
  - `eval_id`: Which eval failed
  - `category`: Failure category (output_format, content_completeness, accuracy, process, etc.)
  - `evidence`: What went wrong (from grader evidence, not assertion text)
  - `human_feedback`: Natural language feedback from human reviewer (HITL mode only, null otherwise)
- `iteration_history[]`: Summary of prior iterations and what was changed
