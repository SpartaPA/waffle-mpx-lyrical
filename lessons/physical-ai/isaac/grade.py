"""Score measured poses and pad impulses, independently of students' plans."""
import math


def check(value, low, high, label):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{label} 값은 {low}~{high} 사이의 수여야 합니다. 입력값 {value!r}")
    return value


def grip(closed):
    if type(closed) is not bool:
        raise ValueError("closed 값은 True 또는 False여야 합니다.")
    return -.0095 if closed else .012


def wheel_targets(speed, turn):
    check(speed, -.12, .12, "선속도(m/s)")
    check(turn, -.65, .65, "각속도(rad/s)")
    return [(speed - .144*turn)/.033, (speed + .144*turn)/.033]


class Grade:
    def __init__(self, distance):
        self.distance = distance
        self.lift = self.carry = self.base = self.stable = self.pinched = 0.
        self.picked = self.delivered = self.released = False
        self.start = None
        self.both = self.moving = 0.

    def update(self, row, dt):
        self.lift = max(self.lift, row["lift_m"])
        both = min(row["left_N"], row["right_N"]) > .01
        high = row["lift_m"] >= .025 and row["tip_gap_m"] <= .026 and row["closed"]
        self.pinched = self.pinched + dt if high and both else 0.
        if row["phase"] == "pick":
            self.picked = self.pinched >= .25 - 1e-6
        if row["phase"] == "drive":
            if high and self.picked:
                if self.start is None:
                    self.start = (row["base_x"], row["load_x"])
                self.base = max(self.base, self.start[0] - row["base_x"])
                self.carry = max(self.carry, self.start[1] - row["load_x"])
                self.both += dt if both else 0.
                self.moving += dt
            else:
                self.start = None
                self.both = self.moving = 0.
            self.delivered = bool(high and self.start and self.moving > .5
                                  and self.both >= .90*self.moving
                                  and self.start[0] - row["base_x"] >= self.distance - .07
                                  and self.start[1] - row["load_x"] >= self.distance - .07
                                  and abs(row["base_x"] + self.distance) <= .012
                                  and abs(row["base_y"]) <= .04)
        if row["phase"] == "place" and row["opening"]:
            self.released = bool(self.delivered and row["inside"] and row["load_z"] <= .020
                                 and row["tip_gap_m"] < .028)
        resting = (self.released and not row["closed"] and row["inside"]
                   and abs(row["load_z"] - .010) <= .003
                   and row["speed_m_s"] < .012 and row["angular_rad_s"] < .20
                   and row["tip_gap_m"] > .035 and row["jaw_m"] >= .006 and max(row["left_N"], row["right_N"]) <= .01)
        self.stable = self.stable + dt if resting else 0.

    def report(self, task):
        checks = dict(pick=self.picked, drive=self.delivered, full=self.stable >= .5 - 1e-6)
        return dict(success=checks[task], picked=self.picked, transported=self.delivered,
                    released_low=self.released, stable_s=round(self.stable, 4),
                    peak_lift_mm=round(float(self.lift)*1000, 2), loaded_travel_mm=round(float(self.base)*1000, 2),
                    load_displacement_mm=round(float(self.carry)*1000, 2),
                    dual_contact_s=round(self.both, 4), transport_s=round(self.moving, 4))
