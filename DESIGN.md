# Design specification

## Boundary and data

`CourseOffering` models exactly one offering with positive capacity and one optional prerequisite identifier. Learners are keyed by non-empty strings. The service keeps ordered enrolled and waitlisted lists plus each attempted/registered learner's completed-course facts. `OperationResult` returns explicit statuses for ordinary errors; invalid offering configuration raises `ValueError`. `snapshot()` returns detached lists so callers cannot mutate service state.

The operations are `enroll(learner_id, completed_courses)`, `drop(learner_id)`, `update_completed_courses(learner_id, completed_courses)`, and `snapshot()`. `python -m course_registration` exposes these operations as JSON-lines CLI commands.

## Rules and invariants

- A learner must satisfy the one configured prerequisite before enrollment or waitlist entry. With no prerequisite, every valid learner is eligible.
- A learner appears at most once across enrolled and waitlisted records. Duplicate attempts return `already_enrolled` or `already_waitlisted`.
- Enrolled count never exceeds capacity. Unknown, invalid, or repeated drops do not mutate enrollment or queue state.
- Eligible learners arriving at a full offering join the back of the FIFO queue.
- When a seat opens, scan the queue in arrival order and promote the first learner eligible at that moment. Ineligible entries remain in place; later eligible learners can pass them for that seat. Retained entries are checked again on future openings.
- Prerequisite facts may be refreshed for a registered learner. An enrolled learner is not automatically removed if facts change; eligibility is enforced at initial entry and at promotion time.
- A reentrant lock encloses each state-changing service operation, including capacity check plus enqueue/enrollment, and drop plus promotion. The operation is atomic within this process.

## Persistence and tradeoffs

The service is intentionally in-memory, with no database or external identity integration. State disappears on restart, and separate processes do not coordinate. Production use would require durable storage, transactional locking across seat changes and promotion, and an authoritative prerequisite source.

## Verification

The `unittest` suite covers available capacity, full capacity, duplicate and invalid enrollment, FIFO promotion, prerequisite failures, retained and skipped ineligible waitlist entries, prerequisite updates, invalid/repeated drops, invalid capacity, and concurrent enrollment.
