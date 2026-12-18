"""Run state with checkpoint gates.

A run lives in one folder. state.json records each stage's status. A stage can
only be marked done once every checkpoint before it is approved. Every review
decision is appended to decisions.jsonl so later runs can learn from it.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from .stages import BOTH, BY_ID, MODES, STAGES, index_of

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"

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
    def init(cls, folder, brand: str, offer: str = "", market: str = "", test: bool = False, decide: str = "me", budget=None):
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
        elif decide == "claude":
            # Delegated: real research, and Claude takes its recommendation at each checkpoint, labeled as Claude's.
            # It still stops before any paid call over budget, before launch, and before anything is published.
            state["delegate"] = True
        if budget not in (None, ""):
            state["budget"] = float(budget)
        run._save(state)
        return run

    def _load(self) -> dict:
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def _save(self, state: dict) -> None:
        self.state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    def test_mode(self) -> dict:
        """{} for a real run; {"decide": "me"|"claude"} for a test run with dummy data."""
        return self._load().get("test") or {}

    def delegated(self) -> bool:
        return bool(self._load().get("delegate"))

    def is_demo(self) -> bool:
        return bool(self._load().get("demo"))

    def mode(self) -> str:
        """Who makes the video: "videoclaw", "film", or "both". Before the production check, "both"."""
        prod = self.folder / "production.json"
        if prod.exists():
            try:
                data = json.loads(prod.read_text(encoding="utf-8"))
                maker = str(data.get("maker", BOTH)).lower() if isinstance(data, dict) else ""
            except (ValueError, OSError):
                maker = ""
            if maker in MODES:
                return maker
            # A broken or half-edited production.json never switches the run's path silently:
            # keep the maker recorded when the production check closed.
            return self._load().get("maker", BOTH) if (self.folder / "state.json").exists() else BOTH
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
        """Stages run in order: every earlier stage that applies is finished first."""
        for earlier in STAGES[: index_of(stage_id)]:
            if not self.applies(earlier):
                continue
            st = state["stages"].get(earlier.id, {}).get("status")
            if earlier.kind == "checkpoint" and st != APPROVED:
                raise GateError(f"'{BY_ID[stage_id].name}' is blocked: {earlier.name} has not been approved.")
            if earlier.kind != "checkpoint" and st != DONE:
                raise GateError(f"'{BY_ID[stage_id].name}' is blocked: '{earlier.name}' isn't done yet. Stages run in order.")

    def output_problem(self, stage_id: str):
        """Why a stage's output isn't real yet, or None. Files must exist and not be the blank template; folders must hold a file."""
        stage = BY_ID[stage_id]
        out = (stage.output or "").split(" (")[0].strip()
        if not out:
            return None
        path = self.folder / out
        if out.endswith("/"):
            files = [f for f in path.glob("**/*") if f.is_file() and not f.name.startswith(".")] if path.exists() else []
            if out == "scripts/":
                files = [f for f in files if f.suffix == ".md"]
            if out in ("cuts/", "footage/"):
                files = [f for f in files if f.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm")]
            return None if files else f"{out} is empty"
        if not path.exists():
            return f"{out} doesn't exist"
        text = path.read_text(encoding="utf-8", errors="ignore").strip()
        if not text:
            return f"{out} is empty"
        if out.endswith(".json"):
            try:
                data = json.loads(text)
            except ValueError as e:
                return f"{out} isn't valid JSON ({e.msg}, line {e.lineno})"
            if out == "production.json":
                maker = str(data.get("maker", "")).lower() if isinstance(data, dict) else ""
                if maker not in MODES:
                    return f"production.json needs \"maker\" set to one of {', '.join(sorted(MODES))}"
        tpl = {"brand.md": "brand-brief.md", "production.json": "production-profile.json"}.get(out)
        if tpl:
            t = (TEMPLATES / tpl).read_text(encoding="utf-8").replace("<brand name>", self._load().get("brand", "")).strip()
            if text == t:
                return f"{out} is still the blank template"
        return None

    def complete(self, stage_id: str, output: str = "", skip: str = "") -> None:
        """Close a step. Its output has to be real, unless skip gives the reason it isn't needed this time."""
        index_of(stage_id)  # a clear message for an unknown stage
        stage = BY_ID[stage_id]
        if stage.kind == "checkpoint":
            raise ValueError("Checkpoints are approved or rejected, not completed.")
        if not self.applies(stage):
            raise ValueError(f"'{stage.name}' isn't needed: production.json says {self.mode()} makes the video.")
        state = self._load()
        self._check_gates(stage_id, state)
        problem = self.output_problem(stage_id)
        if problem and not skip.strip():
            raise GateError(f"'{stage.name}' can't close: {problem}. Do the work first, or close it with --skip \"reason\" if it really isn't needed.")
        state["stages"][stage_id] = {"status": DONE, "output": output, "at": _now(), **({"skipped": skip.strip()} if skip.strip() else {})}
        if (stage.output or "").startswith("production.json") and not problem:
            state["maker"] = self.mode()
        self._save(state)

    # The step each checkpoint reviews: sending a checkpoint back reopens it, and everything after it.
    REDO = {"cp1": "building-blocks", "cp2": "evidence", "cp3": "shortlist", "cp3b": "references", "cp4": "copy", "cp6": "launch"}

    def redo_stage(self, checkpoint_id: str) -> str:
        if checkpoint_id == "cp5":
            return "edit" if self.mode() == "film" else "videoclaw"
        return self.REDO.get(checkpoint_id, checkpoint_id)

    def check_picks(self, checkpoint_id: str, approve: bool, picks: list) -> None:
        """Picks must be options on the proposal, within its pick rule. Rejections need no picks."""
        prop_file = self.folder / "proposals" / f"{checkpoint_id}.json"
        if not prop_file.exists():
            raise ValueError(f"No proposal for {checkpoint_id}. Write {prop_file} and build the page with: ./wma review {self.folder} {checkpoint_id}")
        if not approve:
            return
        proposal = json.loads(prop_file.read_text(encoding="utf-8"))
        options = proposal.get("options", [])
        ids = {str(o.get("id")) for o in options}
        unknown = [x for x in picks if x not in ids]
        if unknown:
            raise ValueError(f"{', '.join(unknown)} {'is' if len(unknown) == 1 else 'are'} not an option at {checkpoint_id}. The options are {', '.join(sorted(ids)) or 'none'}.")
        if len(set(picks)) != len(picks):
            raise ValueError("Each option can be picked once.")
        groups = proposal.get("groups") or [{"id": None, **(proposal.get("pick") or {})}]
        for g in groups:
            in_g = [x for x in picks if g.get("id") is None or next((o for o in options if str(o.get("id")) == x), {}).get("group") == g.get("id")]
            mn, mx = int(g.get("min", 0) or 0), g.get("max")
            label = g.get("label") or "this checkpoint"
            if len(in_g) < mn:
                raise ValueError(f"Pick at least {mn} for {label}. You picked {len(in_g)}.")
            if mx is not None and len(in_g) > int(mx):
                raise ValueError(f"Pick at most {mx} for {label}. You picked {len(in_g)}.")
        if proposal.get("total_max") and len(picks) > int(proposal["total_max"]):
            raise ValueError(f"Pick at most {proposal['total_max']} in total.")

    def review(self, checkpoint_id: str, reviewer: str, approve: bool, notes: str = "", picks=None) -> list:
        """Record a decision. Returns the stages it reset: a changed decision resets everything after it,
        and a send-back reopens the step the checkpoint reviews."""
        stage = BY_ID[checkpoint_id]
        if stage.kind != "checkpoint":
            raise ValueError(f"'{checkpoint_id}' is not a checkpoint.")
        if not notes.strip():
            raise ValueError("Every review needs a one-line reason. It goes in the decision log, which the next run reads at kickoff.")
        if not str(reviewer or "").strip() or str(reviewer).strip().lower() == "unnamed":
            raise ValueError("Every review needs the reviewer's name.")
        picks = list(picks or [])
        state = self._load()
        self._check_gates(checkpoint_id, state)
        self.check_picks(checkpoint_id, approve, picks)
        before = state["stages"].get(checkpoint_id, {})
        status = APPROVED if approve else REJECTED
        reset = []
        if before.get("status") == APPROVED and (not approve or sorted(before.get("picks") or []) != sorted(picks)):
            reset = self._reset_after(state, checkpoint_id, f"{stage.name.split(':')[0]} changed to {', '.join(picks) or 'nothing'}" if approve else f"{stage.name.split(':')[0]} was sent back")
        state["stages"][checkpoint_id] = {"status": status, "reviewer": reviewer, "notes": notes, "picks": picks, "at": _now()}
        if checkpoint_id == "cp4" and approve:
            # What was approved, so the final review can tell if the script or brief changed afterwards
            state["stages"]["cp4"]["hashes"] = self.fingerprints(picks)
        if not approve:
            redo = self.redo_stage(checkpoint_id)
            more = self._reset_from(state, redo, f"sent back at {stage.name.split(':')[0]}: {notes}", keep=checkpoint_id)
            reset = list(dict.fromkeys(reset + more))
        self._save(state)
        entry = {"checkpoint": checkpoint_id, "reviewer": reviewer, "decision": status, "picks": picks, "notes": notes, "at": _now(), "reset": reset}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return reset

    def fingerprints(self, script_ids=None) -> dict:
        import hashlib
        out = {}
        # Everything the approved video is built from: the brief, the video to copy, the concepts, and the scripts
        files = [self.folder / "brief.json", self.folder / "style.json", self.folder / "concepts.json"] + \
                [self.folder / "scripts" / f"{x}.md" for x in (script_ids or [])]
        for f in files:
            if f.exists():
                out[str(f.relative_to(self.folder))] = hashlib.sha256(f.read_bytes()).hexdigest()
        return out

    def _reset_after(self, state: dict, stage_id: str, why: str) -> list:
        """Every finished stage after stage_id goes back to pending, marked with why."""
        out = []
        for later in STAGES[index_of(stage_id) + 1:]:
            st = state["stages"].get(later.id, {})
            if st.get("status") in (DONE, APPROVED, REJECTED):
                state["stages"][later.id] = {"status": PENDING, "stale": why}
                out.append(later.id)
        return out

    def _reset_from(self, state: dict, stage_id: str, why: str, keep: str = "") -> list:
        """stage_id and everything after it go back to pending (keep stays as it is)."""
        out = []
        for st_ in STAGES[index_of(stage_id):]:
            if st_.id == keep:
                continue
            cur = state["stages"].get(st_.id, {})
            if st_.id == stage_id or cur.get("status") in (DONE, APPROVED, REJECTED):
                state["stages"][st_.id] = {"status": PENDING, "stale": why}
                out.append(st_.id)
        return out

    def would_reset(self, stage_id: str) -> list:
        state = self._load()
        return [s.id for s in STAGES[index_of(stage_id):] if s.id == stage_id or state["stages"].get(s.id, {}).get("status") in (DONE, APPROVED, REJECTED)]

    def reopen(self, stage_id: str) -> list:
        """Send a stage back, and everything after it: later work was built on it. Returns the stages reset."""
        index_of(stage_id)
        state = self._load()
        out = self._reset_from(state, stage_id, f"{BY_ID[stage_id].name.split(':')[0]} was reopened")
        self._save(state)
        return out
