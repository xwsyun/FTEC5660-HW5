# FTEC5660 Homework 5: A Self-Improving Analyst

An equity research desk answers questions about company annual reports in its
own **house style**. For example, it may always answer "the change in revenue"
as a percentage, or "growth over three years" as an average per year. The
house style is **not written down anywhere**. New analysts learn it by being
corrected.

In this homework your LLM analyst learns the house style the same way. You
build a **self-improving loop** (Pattern 16, Learning and Adaptation; Tutorial
11, Part 3):

```
   instructions ──► answer last quarter's questions ──► compare with the desk
        ▲                                                       │
        │ keep the new version only if it scores better         ▼
   new instructions ◄────────── an optimizer LLM reads the mistakes
```

**We grade your loop, not your instructions.** Task 1 runs your `improve()`
on a different desk (also a research desk, with the same kinds of questions)
whose house style is different. Rules you copy by hand from this desk's
answers will not help there: only a loop that really learns will.

## The data

`public_desk/` is the Harbour Equity Research desk:

| File | Questions | What it is for |
| --- | --- | --- |
| `learn.json` | 80 | last quarter's questions **with the desk's answers**: find the mistakes here |
| `check.json` | 100 | more answered questions: test a new version here before you keep it |
| `test.json` | 100 | new questions, used only at the end to print your score |

Each question is about a **real** table and its notes from a company's annual
report (from the TAT-QA dataset, see below). One item looks like this (shortened):

```json
{
  "id": "L000",
  "report": "TABLE\n | 2019 | 2018\nPackaging | 110 | 102\n...\n\nTEXT\n[1] ...",
  "question": "What was the average Packaging over 2018 and 2019?",
  "answer": 106.0
}
```

`answer` is always a number: an amount in the units of the table, or a
percentage written as a number (12.5 means 12.5%). An answer is **correct** if
it is within 0.5% of the desk's number (or within 0.01). So **do not round**:
3.0 for 3.0221 is wrong. Watch for optimizer rules like "round to one decimal".

## Setup

You need **Python 3.10 or newer** (on a Mac, the built-in `python3` may be 3.9:
install a newer Python, e.g. from python.org, and use `python3.12 -m venv .venv`).

```bash
git clone <your fork's url>
cd FTEC5660-HW5
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "DEEPSEEK_API_KEY=your_key_here" > .env
python3 hw5.py --desk public_desk
```

The starter runs as it is, without learning anything. It prints the score of
`INITIAL_INSTRUCTIONS` on `test.json` and writes:

- `best_instructions.txt`: the instructions your loop kept,
- `history.csv`: one row per round of your loop,
- `results.csv`: every test question with your answer and the desk's answer.

A full run with a working loop takes about 5-15 minutes and about US$0.30-0.50
of DeepSeek credit.

## What you write

In `hw5.py`:

| Part | Must you change it? | What it is |
| --- | --- | --- |
| `improve(llm, llm_creative, learn, check, max_rounds)` | **yes** (`### YOUR CODE HERE`) | your self-improving loop; returns `(best_instructions, history)` |
| `INITIAL_INSTRUCTIONS` | optional | where the loop starts (do **not** write this desk's house style here) |
| `answer(llm, instructions, item)` | optional | how the analyst answers one question; e.g. ask for a formula and compute it with `calc()` |

`llm` (temperature 0) answers the questions. `llm_creative` (temperature 0.8)
is for your optimizer, which writes new instructions. Useful helpers, all
provided:

| Helper | What it does |
| --- | --- |
| `score(llm, instructions, items)` | answers every item, returns `(accuracy %, rows)`; each row has `id`, `question`, `report`, `model_answer`, `correct_answer`, `correct` |
| `mistake_text(row)` | one wrong row as text, ready for your optimizer prompt |
| `ask(llm, system, user)` | one model call, returns the reply text |
| `parse_json(text)`, `to_float(x)` | read the model's JSON reply / a number |
| `calc(formula)` | a safe calculator: `calc("(169.8 - 157.5) / 157.5 * 100")` |

Limits (set in `hw5.py`, the same when we grade): at most **5 rounds** and
**1,500 model calls** in `improve()`. After 1,500 calls the model returns empty
replies, so stop before that. One `score()` on `check.json` is 100 calls.

## Data source

The tables and their notes come from TAT-QA (Zhu et al., "TAT-QA: A Question
Answering Benchmark on a Hybrid of Tabular and Textual Content in Finance",
ACL 2021, <https://github.com/NExTplusplus/TAT-QA>), licence CC BY 4.0. The
questions and the desks' answers were written for this course.

## Homework 5 solution

### 1. Learning a desk's reporting conventions

```mermaid
flowchart TD
    A["Neutral instructions → baseline on check"] --> B["Score the incumbent on learn"]
    B --> C["Group mistakes and correct controls by wording"]
    C --> D["Creative model writes a complete candidate"]
    D --> E["Score candidate on all 100 check questions"]
    E --> F{"Gain ≥ 2 points or reach 100%?"}
    F -->|Yes| G["Keep the candidate and clear the error cache"]
    F -->|No| H["Keep the incumbent and its learn rows"]
    G --> I{"Stopping condition met?"}
    H --> I
    I -->|Yes| J["Evaluate the best instructions once on test"]
    I -->|No, accepted| B
    I -->|No, rejected| C
    B -->|No mistakes| J
```

I first measure a neutral analyst on `check`. For each wording family on `learn`, I take up to three mistakes, prioritising different directions and signs, plus one correct example (up to two for an error-free family). The optimizer sees the tables, questions, predictions and reference numbers. I ask it to reconstruct the arithmetic, distinguish a convention from a misread cell, and write a complete set of rules in variables. I keep a candidate if it gains at least two percentage points on the entire check set or improves to 100%. After rejection I resample the incumbent’s learn rows without another scoring pass. I stop at a perfect check score, no learn errors, two consecutive rejections or five proposals. Empty rewrites, a model-call check and elapsed-time checks provide additional exits. The analyst uses one call to select the cells and write a numeric expression. The supplied `calc()` evaluates it without rounding, with a numeric fallback for replies without a usable formula.

Even if all five rounds require fresh learn scores, the loop uses at most **1,005 calls** on the specified splits: 100 baseline calls plus five rounds of 80 learn calls, one rewrite and 100 check calls. The held-out evaluation has its own counter.

### 2. Public-desk run

![Check accuracy of the initial analyst and every proposed rewrite](check_scores.png)

| Round | Check accuracy | Decision | Best so far |
|---|---:|---|---:|
| 0 | 53/100 | Initial instructions | 53% |
| 1 | 100/100 | Accepted, then stopped | 100% |

**Held-out test: 100/100 (100%).** The first proposal gained 47 percentage points. Another round could not improve the validation score. The run from a fresh clone used 281 calls during learning (100 + 80 + 1 + 100) and 100 separate calls for the final test. It took 2.0 minutes with `deepseek-v4-flash`. These observations describe one public run. The private desk learns its own prompt from scratch.

The [round history](history.csv) includes the full proposed prompt and the acceptance decision. The [test predictions](results.csv) give the two numbers and correctness flag for each question.

### 3. What the optimizer learned

The exact [winning instructions](best_instructions.txt) separate wording families that look similar. Let `b` and `f` be the earlier and later values, and `n` the number of elapsed years. For share and ratio questions, `A` is the first row named and `B` the second.

| Wording | Rule inferred on Harbour | Test correct |
|---|---|---:|
| Change | Signed percentage, `100 × (f − b) / b` | 25/25 |
| Growth | Annual compound rate, `100 × ((f / b)^(1/n) − 1)` | 20/20 |
| Share change | Later share minus earlier share, multiplied by 100, in percentage points | 20/20 |
| By how much | `f − b` for an increase, `b − f` for a decrease, in table units | 15/15 |
| Ratio | Same-year `A / B`, without scaling by 100 | 10/10 |
| Average | Arithmetic mean of the named years | 10/10 |

The sign is sensitive to phrasing. In T003, interest income fell from 1,826 to 1,737. The size of the decrease is positive 89. In T004, the Class B share fell from `403657038 / 514812675` to `393770507 / 504925318`. The signed answer is **−0.422637 percentage points**. Applying an absolute value to both would erase the direction of the second result.

One phrase in the prompt deserves scrutiny. It calls the “by how much” rule an “absolute difference” and then asks to retain the sign if the direction conflicts with the wording. Those instructions could disagree on an inconsistent question. The explicit subtraction order is more precise. The prompt also leaves zero denominators unspecified. Neither issue caused a scored error here. The optimizer preserved precision through the calculation and did not introduce a rounding rule.

### 4. Error analysis

**No final test row failed the supplied tolerance.** The largest absolute discrepancy was T084 (growth in the opening unrecognised tax benefit). The model returned 15.8730526455 and the reference was 15.8731. Their difference of about 0.00004735 is consistent with the four-decimal reference. Calling this a failure would contradict the scorer.

To examine an actual error, I froze the final run and separately replayed **T005** once with the initial instructions. This diagnostic was outside the optimization loop and did not change the selected prompt or the results file. Operating cash flow rose from 210,027 in 2017 to 339,096 in 2019. The initial analyst gave **61.4535%**, exactly the cumulative increase. Harbour expected **27.0644%**. The final analyst computed `100 × ((339096 / 210027)^(1/2) − 1)`. Both answers use the same two cells. The discrepancy comes from treating the two years as one interval instead of compounding over two annual periods. More arithmetic precision alone would leave that error intact.

### 5. Reflection

[What I would check before trusting an AI analyst (PDF)](reflection.pdf)

### Reproducing this run

Use Python 3.10 or newer, install `requirements.txt`, set `DEEPSEEK_API_KEY` locally and run `python3 hw5.py --desk public_desk`. The recorded run used Python 3.14, `langchain-core` 1.9.5 and `langchain-deepseek` 1.2.1. The optimizer samples at temperature 0.8, so rewrites and scores can vary. The diagram, chart and discussion above refer to the committed run. Local control-flow tests can be run without credentials with `python3 -m unittest test_loop`.
