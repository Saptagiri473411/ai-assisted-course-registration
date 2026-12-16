"""Focused tests for one-offering registration and waitlist behavior."""

from concurrent.futures import ThreadPoolExecutor
import unittest

from course_registration import CourseOffering


class CourseOfferingTests(unittest.TestCase):
    def test_available_capacity_enrolls_eligible_learner(self) -> None:
        offering = CourseOffering(2, "INTRO")

        result = offering.enroll("ada", {"INTRO"})

        self.assertEqual(result.status, "enrolled")
        self.assertEqual(offering.snapshot()["enrolled"], ["ada"])
        self.assertEqual(offering.snapshot()["available_seats"], 1)

    def test_full_capacity_adds_eligible_learner_to_waitlist_once(self) -> None:
        offering = CourseOffering(1)
        offering.enroll("ada")

        self.assertEqual(offering.enroll("lin").status, "waitlisted")
        self.assertEqual(offering.enroll("lin").status, "already_waitlisted")
        self.assertEqual(offering.snapshot()["waitlist"], ["lin"])

    def test_duplicate_enrollment_and_invalid_request_preserve_state(self) -> None:
        offering = CourseOffering(1)
        offering.enroll("ada")
        before = offering.snapshot()

        self.assertEqual(offering.enroll("ada").status, "already_enrolled")
        self.assertEqual(offering.enroll(" ").status, "invalid_request")
        self.assertEqual(offering.snapshot(), before)

    def test_drop_promotes_earliest_eligible_waitlisted_learner(self) -> None:
        offering = CourseOffering(1)
        offering.enroll("first")
        offering.enroll("second")
        offering.enroll("third")

        result = offering.drop("first")

        self.assertEqual(result.promoted_learner_id, "second")
        self.assertEqual(offering.snapshot()["enrolled"], ["second"])
        self.assertEqual(offering.snapshot()["waitlist"], ["third"])

    def test_prerequisite_failure_does_not_enroll_or_waitlist(self) -> None:
        offering = CourseOffering(1, "INTRO")

        result = offering.enroll("ada", set())

        self.assertEqual(result.status, "ineligible")
        self.assertEqual(offering.snapshot()["enrolled"], [])
        self.assertEqual(offering.snapshot()["waitlist"], [])

    def test_ineligible_waitlist_entry_is_retained_and_skipped(self) -> None:
        offering = CourseOffering(1, "INTRO")
        offering.enroll("incumbent", {"INTRO"})
        offering.enroll("first", {"INTRO"})
        offering.enroll("second", {"INTRO"})
        offering.update_completed_courses("first", set())

        result = offering.drop("incumbent")

        self.assertEqual(result.promoted_learner_id, "second")
        self.assertEqual(offering.snapshot()["waitlist"], ["first"])

    def test_retained_learner_can_be_promoted_after_eligibility_update(self) -> None:
        offering = CourseOffering(1, "INTRO")
        offering.enroll("incumbent", {"INTRO"})
        offering.enroll("first", {"INTRO"})
        offering.enroll("second", {"INTRO"})
        offering.update_completed_courses("first", set())
        offering.drop("incumbent")

        self.assertEqual(
            offering.update_completed_courses("first", {"INTRO"}).status, "updated"
        )
        self.assertEqual(offering.drop("second").status, "dropped")
        self.assertEqual(offering.snapshot()["enrolled"], ["first"])

    def test_invalid_unknown_and_repeated_drops_preserve_state(self) -> None:
        offering = CourseOffering(1)
        offering.enroll("ada")
        before = offering.snapshot()

        self.assertEqual(offering.drop("missing").status, "not_enrolled")
        self.assertEqual(offering.drop("").status, "invalid_request")
        self.assertEqual(offering.snapshot(), before)
        self.assertEqual(offering.drop("ada").status, "dropped")
        after = offering.snapshot()
        self.assertEqual(offering.drop("ada").status, "not_enrolled")
        self.assertEqual(offering.snapshot(), after)

    def test_capacity_must_be_a_positive_integer(self) -> None:
        for invalid_capacity in (0, -1, True, 1.5):
            with self.subTest(capacity=invalid_capacity):
                with self.assertRaises(ValueError):
                    CourseOffering(invalid_capacity)  # type: ignore[arg-type]

    def test_concurrent_enrollments_preserve_capacity_and_uniqueness(self) -> None:
        capacity = 7
        offering = CourseOffering(capacity)
        with ThreadPoolExecutor(max_workers=16) as executor:
            results = list(
                executor.map(
                    lambda learner_number: offering.enroll(
                        f"learner-{learner_number}"
                    ),
                    range(50),
                )
            )

        state = offering.snapshot()
        all_registered = state["enrolled"] + state["waitlist"]
        self.assertEqual(len(state["enrolled"]), capacity)
        self.assertEqual(len(state["waitlist"]), 43)
        self.assertEqual(sum(result.status == "enrolled" for result in results), capacity)
        self.assertEqual(len(all_registered), 50)
        self.assertEqual(len(set(all_registered)), 50)


if __name__ == "__main__":
    unittest.main()
