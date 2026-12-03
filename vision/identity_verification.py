import math


class IdentityVerifier:

    def __init__(self, required_matches=2):

        self.required_matches = required_matches

        self.identities = {}

    def remove_track(self, track_id):

        self.identities.pop(track_id, None)

    def update_active_tracks(self, active_tracks):

        for track_id in list(self.identities):

            if track_id not in active_tracks:

                self.remove_track(track_id)

    def verify(
        self,
        track_id,
        result,
        allowed_student_ids=None
    ):

        if not result or not result.get("recognized"):

            self.remove_track(track_id)

            return None

        try:

            student_id = int(
                result["student_id"]
            )

            distance = float(
                result["distance"]
            )

        except (
            TypeError,
            ValueError,
            KeyError,
            OverflowError
        ):

            self.remove_track(track_id)

            return None

        if student_id <= 0 or not math.isfinite(distance):

            self.remove_track(track_id)

            return None

        if allowed_student_ids is not None:

            if student_id not in allowed_student_ids:

                self.remove_track(track_id)

                print(
                    "Rejected unauthorized student:",
                    student_id
                )

                return None

        identity = self.identities.get(track_id)

        # First recognition or changed identity

        if (
            identity is None
            or identity["student_id"] != student_id
        ):

            self.identities[track_id] = {

                "student_id": student_id,

                "matches": 1,

                "verified": (
                    self.required_matches <= 1
                )
            }

        else:

            identity["matches"] = min(

                identity["matches"] + 1,

                self.required_matches
            )

            identity["verified"] = (
                identity["matches"]
                >= self.required_matches
            )

        identity = self.identities[track_id]

        if not identity["verified"]:

            print(
                f"Track {track_id}: "
                f"Verifying student {student_id} "
                f"({identity['matches']}/"
                f"{self.required_matches})"
            )

            return None

        return result.copy()

    def clear(self):

        self.identities.clear()