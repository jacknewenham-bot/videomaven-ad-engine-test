"""Run state with checkpoint gates.

A run lives in one folder. state.json records each stage's status. A stage can
only be marked done once every checkpoint before it is approved. Every review
decision is appended to decisions.jsonl so later runs can learn from it.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from .stages import BOTH, BY_ID, MODES, STAGES, index_of

PENDING, DONE, APPROVED, REJECTED = "pending", "done", "approved", "rejected"
SKIPPED = "not needed"  # the stage doesn't apply to who makes the video
FINISHED = (DONE, APPROVED, SKIPPED)


class GateError(RuntimeError):
    """Raised when work is attempted past an unapproved checkpoint."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Run:
    def __init__(self, folder):
        self.folder = Path(folder)
        from . import theme
        theme.CURRENT_RUN = self.folder  # pages built next get this run's sidebar
        self.state_path = self.folder / "state.json"
        self.log_path = self.folder / "decisions.jsonl"

    @classmethod
    def init(cls, folder, brand: str, offer: str = "", market: str = "US", test: bool = False, decide: str = "me"):
        run = cls(folder)
        if run.state_path.exists():
            raise FileExistsError(f"A run already exists in {run.folder}")
        run.folder.mkdir(parents=True, exist_ok=True)
        state = {
            "brand": brand,
            "offer": offer,
            "market": market,
            "created": _now(),
            "stages": {s.id: {"status": PENDING} for s in STAGES},
        }
        if test:
            # Test mode: dummy data, Claude fills in every answer; decide="claude" also takes the recommendation at each checkpoint
            state["test"] = {"decide": decide if decide in ("me", "claude") else "me"}
        run._save(state)
        return run

    def _load(self) -> dict:
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def _save(self, state: dict) -> None:
        self.state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    def test_mode(self) -> dict:
        """{} for a real run; {"decide": "me"|"claude"} for a test run with dummy data."""
        return self._load().get("test") or {}

    def is_demo(self) -> bool:
        return bool(self._load().get("demo"))

    def mode(self) -> str:
        """Who makes the video: "videoclaw", "film", or "both". Before the production check, "both"."""
        prod = self.folder / "production.json"
        if prod.exists():
            try:
                maker = str(json.loads(prod.read_text(encoding="utf-8")).get("maker", BOTH)).lower()
            except ValueError:
                maker = BOTH
            return maker if maker in MODES else BOTH
        return BOTH

    def applies(self, stage) -> bool:
        return not stage.only or self.mode() in stage.only

    def status(self) -> list:
        state = self._load()
        return [(s, state["stages"].get(s.id, {"status": PENDING})["status"] if self.applies(s) else SKIPPED) for s in STAGES]

    def next_stage(self):
        """The first stage that is not finished, or None when the run is complete."""
        for stage, status in self.status():
            if status not in FINISHED:
                return stage
        return None

    def _check_gates(self, stage_id: str, state: dict) -> None:
        for earlier in STAGES[: index_of(stage_id)]:
            if not self.applies(earlier):
                continue
            if earlier.kind == "checkpoint" and state["stages"].get(earlier.id, {}).get("status") != APPROVED:
                raise GateError(
                    f"'{BY_ID[stage_id].name}' is blocked: {earlier.name} has not been approved."
                )

    def complete(self, stage_id: str, output: str = "") -> None:
        index_of(stage_id)  # a clear message for an unknown stage
        stage = BY_ID[stage_id]
        if stage.kind == "checkpoint":
            raise ValueError("Checkpoints are approved or rejected, not completed.")
        if not self.applies(stage):
            raise ValueError(f"'{stage.name}' isn't needed: production.json says {self.mode()} makes the video.")
        state = self._load()
        self._check_gates(stage_id, state)
        state["stages"][stage_id] = {"status": DONE, "output": output, "at": _now()}
        self._save(state)

    def review(self, checkpoint_id: str, reviewer: str, approve: bool, notes: str = "", picks=None) -> None:
        stage = BY_ID[checkpoint_id]
        if stage.kind != "checkpoint":
            raise ValueError(f"'{checkpoint_id}' is not a checkpoint.")
        if not notes.strip():
            raise ValueError("Every review needs a one-line reason, so the next run can learn from it.")
        state = self._load()
        self._check_gates(checkpoint_id, state)
        for earlier in STAGES[: index_of(checkpoint_id)]:
            if self.applies(earlier) and earlier.kind != "checkpoint" and state["stages"].get(earlier.id, {}).get("status") != DONE:
                raise GateError(f"Cannot review yet: '{earlier.name}' is not done.")
        status = APPROVED if approve else REJECTED
        picks = list(picks or [])
        state["stages"][checkpoint_id] = {"status": status, "reviewer": reviewer, "notes": notes, "picks": picks, "at": _now()}
        self._save(state)
        entry = {"checkpoint": checkpoint_id, "reviewer": reviewer, "decision": status, "picks": picks, "notes": notes, "at": _now()}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def reopen(self, stage_id: str) -> None:
        """Send a stage back to pending, for example after a rejected checkpoint."""
        state = self._load()
        state["stages"][stage_id] = {"status": PENDING}
        self._save(state)
