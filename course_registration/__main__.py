"""JSON-lines CLI for the in-memory course registration service."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping
from typing import Any

from .service import CourseOffering, OperationResult


def _parse_course_set(value: object) -> set[str]:
    if not isinstance(value, list) or any(
        not isinstance(course_id, str) or not course_id.strip() for course_id in value
    ):
        raise ValueError("completed_courses must be a JSON array of non-empty strings")
    return set(value)


def _handle_request(
    offering: CourseOffering, request: object
) -> dict[str, Any]:
    if not isinstance(request, Mapping):
        return OperationResult(
            "invalid_request", message="each input line must be a JSON object"
        ).as_dict()

    action = request.get("action")
    learner_id = request.get("learner_id")
    if action == "enroll":
        try:
            completed_courses = _parse_course_set(
                request.get("completed_courses", [])
            )
        except ValueError as error:
            return OperationResult(
                "invalid_request", learner_id, message=str(error)
            ).as_dict()
        return offering.enroll(learner_id, completed_courses).as_dict()
    if action == "drop":
        return offering.drop(learner_id).as_dict()
    if action == "update_completed_courses":
        try:
            completed_courses = _parse_course_set(
                request.get("completed_courses")
            )
        except ValueError as error:
            return OperationResult(
                "invalid_request", learner_id, message=str(error)
            ).as_dict()
        return offering.update_completed_courses(
            learner_id, completed_courses
        ).as_dict()
    if action == "status":
        return {"status": "ok", **offering.snapshot()}
    return OperationResult(
        "invalid_request", learner_id, message="action must be enroll, drop, update_completed_courses, or status"
    ).as_dict()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="One-course enrollment and waitlist CLI")
    parser.add_argument("--capacity", type=int, required=True)
    parser.add_argument("--prerequisite")
    args = parser.parse_args(argv)

    try:
        offering = CourseOffering(args.capacity, args.prerequisite)
    except ValueError as error:
        parser.error(str(error))

    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = _handle_request(offering, request)
        except json.JSONDecodeError as error:
            response = OperationResult(
                "invalid_request", message=f"invalid JSON: {error.msg}"
            ).as_dict()
        print(json.dumps(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
