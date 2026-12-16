# AI-assisted engineering record

## Prompt

User request: “so can you create a similar python project perform it update the nameing convestion author readmd file”

## AI contribution summary

The Python implementation is based on the behavior in the assessment's supplied Python reference and the previously prepared Java version. It includes a one-offering in-memory service, JSON-lines CLI, focused tests, design notes, naming guidance, and setup instructions.

## Decisions

- **Accepted:** the reference's capacity invariant, prerequisite rule, duplicate prevention, FIFO promotion, retained-ineligible policy, and in-process synchronization.
- **Adapted:** applied PEP 8 naming throughout and documented the convention in this README; used standard-library `unittest` and JSON parsing to keep the project dependency-free.
- **Excluded:** frontend, persistence, identity integration, catalog, and multi-offering support because they exceed the assessment scope.

## Files informed

- `course_registration/service.py`: prerequisite validation, state invariants, synchronized mutation, and retained-ineligible FIFO promotion.
- `course_registration/__main__.py`: bounded JSON-lines CLI for the service operations.
- `tests/test_service.py`: acceptance-focused and concurrency tests.
- `DESIGN.md`: service boundary, assumptions, queue policy, and in-memory tradeoffs.
- `README.md`: PEP 8 naming conventions and setup/run instructions.

## Referenced scorecard

The assessment references `Course-Registration-Rubric-Score.md`, but that file was not found in the supplied workspace. I did not invent score categories or scores; add the official scorecard before assigning its ratings.

## Verification evidence

- Ran `python -m unittest discover -s tests -v` with the configured Python 3.14.10 environment: all 10 tests passed, including the concurrent-enrollment test.
- Ran the documented CLI example: `ada` enrolled, `lin` waitlisted, dropping `ada` promoted `lin`, and status reported capacity 1 with `lin` enrolled and no waitlist entries.
- The tests and CLI were executed independently after implementation; generated code was not treated as verified until these runs passed.
