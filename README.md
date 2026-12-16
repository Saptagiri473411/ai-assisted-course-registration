# AI-Assisted Course Registration

A small in-memory Python service and command-line prototype for enrollment, dropping, and FIFO waitlist promotion for one course offering. It follows the behavior of the supplied assessment reference while using standard Python naming conventions and the standard library only.

## Naming conventions

This project follows PEP 8:

- Project directory and import package: `ai-assisted-course-registration` / `course_registration`
- Modules and functions/methods: `snake_case` (`service.py`, `update_completed_courses`)
- Classes: `CapWords` (`CourseOffering`, `OperationResult`)
- Constants: `UPPER_SNAKE_CASE`
- Tests: `tests/test_*.py`, with test methods named `test_*`

## Requirements

Python 3.10 or newer. No third-party packages are required.

## Run the tests (PowerShell)

From `C:\AI Assesement\ai-assisted-course-registration`:

```powershell
python -m unittest discover -s tests -v
```

## Run the CLI (PowerShell)

```powershell
@'
{"action":"enroll","learner_id":"ada","completed_courses":["INTRO"]}
{"action":"enroll","learner_id":"lin","completed_courses":["INTRO"]}
{"action":"drop","learner_id":"ada"}
{"action":"status"}
'@ | python -m course_registration --capacity 1 --prerequisite INTRO
```

The CLI reads one JSON object per line. Supported actions: `enroll`, `drop`, `update_completed_courses`, and `status`. Enrollment and update requests accept `completed_courses` as a JSON array of strings.

## Policy and limitations

Eligibility requires the configured prerequisite before enrollment or waitlist entry. On a drop, the service promotes the earliest currently eligible waitlisted learner. An ineligible queued learner remains in its original position while later eligible learners may be promoted ahead; the skipped learner is checked again on a later opening. See [DESIGN.md](DESIGN.md) for invariants and tradeoffs and [AI_USE.md](AI_USE.md) for the AI-use and verification record.

State is in memory and scoped to one process. It is lost on restart and does not coordinate across multiple processes. There is no frontend, persistence, authentication, course catalog, or multi-offering support.
