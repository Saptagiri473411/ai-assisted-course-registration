"""In-memory enrollment service for one course offering."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(frozen=True)
class OperationResult:
    """Result returned by an enrollment, drop, or prerequisite update."""

    status: str
    learner_id: str | None = None
    promoted_learner_id: str | None = None
    message: str = ""

    def as_dict(self) -> dict[str, str | None]:
        """Return the result as a JSON-serializable dictionary."""
        return {
            "status": self.status,
            "learner_id": self.learner_id,
            "promoted_learner_id": self.promoted_learner_id,
            "message": self.message,
        }


class CourseOffering:
    """Manage enrollment and eligible FIFO promotion for one offering.

    The optional prerequisite is one course identifier. Eligibility requires
    that identifier in the learner's completed-course set.
    """

    def __init__(self, capacity: int, prerequisite: str | None = None) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise ValueError("capacity must be a positive integer")
        if prerequisite is not None and not self._valid_identifier(prerequisite):
            raise ValueError("prerequisite must be a non-empty string or None")

        self.capacity = capacity
        self.prerequisite = prerequisite
        self._enrolled: list[str] = []
        self._waitlist: list[str] = []
        self._completed_courses: dict[str, frozenset[str]] = {}
        self._lock = RLock()

    def enroll(
        self,
        learner_id: str,
        completed_courses: set[str] | frozenset[str] = frozenset(),
    ) -> OperationResult:
        """Enroll or waitlist an eligible learner, without duplicate records."""
        with self._lock:
            if not self._valid_identifier(learner_id):
                return OperationResult(
                    "invalid_request", message="learner_id must be a non-empty string"
                )
            if not self._valid_course_set(completed_courses):
                return OperationResult(
                    "invalid_request",
                    learner_id,
                    message="completed_courses must be a set of non-empty strings",
                )
            if learner_id in self._enrolled:
                return OperationResult(
                    "already_enrolled", learner_id, message="learner is already enrolled"
                )
            if learner_id in self._waitlist:
                return OperationResult(
                    "already_waitlisted", learner_id, message="learner is already waitlisted"
                )

            self._completed_courses[learner_id] = frozenset(completed_courses)
            if not self._is_eligible(learner_id):
                return OperationResult(
                    "ineligible",
                    learner_id,
                    message=f"required prerequisite not completed: {self.prerequisite}",
                )
            if len(self._enrolled) < self.capacity:
                self._enrolled.append(learner_id)
                self._assert_invariants()
                return OperationResult("enrolled", learner_id, message="seat assigned")

            self._waitlist.append(learner_id)
            self._assert_invariants()
            return OperationResult(
                "waitlisted", learner_id, message="course is full; learner added to waitlist"
            )

    def drop(self, learner_id: str) -> OperationResult:
        """Drop an enrolled learner and promote the first currently eligible entry."""
        with self._lock:
            if not self._valid_identifier(learner_id):
                return OperationResult(
                    "invalid_request", message="learner_id must be a non-empty string"
                )
            if learner_id not in self._enrolled:
                return OperationResult(
                    "not_enrolled", learner_id, message="learner is not enrolled"
                )

            self._enrolled.remove(learner_id)
            promoted_learner_id = None
            for candidate in self._waitlist:
                if self._is_eligible(candidate):
                    promoted_learner_id = candidate
                    break
            if promoted_learner_id is not None:
                self._waitlist.remove(promoted_learner_id)
                self._enrolled.append(promoted_learner_id)

            self._assert_invariants()
            message = "enrollment dropped"
            if promoted_learner_id is not None:
                message += f"; promoted {promoted_learner_id}"
            return OperationResult(
                "dropped", learner_id, promoted_learner_id, message
            )

    def update_completed_courses(
        self, learner_id: str, completed_courses: set[str] | frozenset[str]
    ) -> OperationResult:
        """Refresh prerequisite facts for an enrolled or waitlisted learner."""
        with self._lock:
            if not self._valid_identifier(learner_id):
                return OperationResult(
                    "invalid_request", message="learner_id must be a non-empty string"
                )
            if learner_id not in self._enrolled and learner_id not in self._waitlist:
                return OperationResult(
                    "not_registered",
                    learner_id,
                    message="learner is neither enrolled nor waitlisted",
                )
            if not self._valid_course_set(completed_courses):
                return OperationResult(
                    "invalid_request",
                    learner_id,
                    message="completed_courses must be a set of non-empty strings",
                )
            self._completed_courses[learner_id] = frozenset(completed_courses)
            return OperationResult(
                "updated", learner_id, message="prerequisite facts updated"
            )

    def snapshot(self) -> dict[str, object]:
        """Return a detached view of capacity, enrollment, and waitlist state."""
        with self._lock:
            return {
                "capacity": self.capacity,
                "available_seats": self.capacity - len(self._enrolled),
                "enrolled": list(self._enrolled),
                "waitlist": list(self._waitlist),
            }

    def _is_eligible(self, learner_id: str) -> bool:
        return (
            self.prerequisite is None
            or self.prerequisite
            in self._completed_courses.get(learner_id, frozenset())
        )

    @staticmethod
    def _valid_identifier(value: object) -> bool:
        return isinstance(value, str) and bool(value.strip())

    @classmethod
    def _valid_course_set(cls, value: object) -> bool:
        return isinstance(value, (set, frozenset)) and all(
            cls._valid_identifier(course_id) for course_id in value
        )

    def _assert_invariants(self) -> None:
        assert len(self._enrolled) <= self.capacity
        assert len(set(self._enrolled)) == len(self._enrolled)
        assert len(set(self._waitlist)) == len(self._waitlist)
        assert not (set(self._enrolled) & set(self._waitlist))
