"""The production profile: what the brand can actually film, record, and show.

Asked before the concept matrix. Concepts and scripts may only use formats the
profile allows. `limits_text` turns the profile into plain rules for the AI.

production.json:
{
  "maker": "videoclaw",            # who makes the video: "videoclaw" (AI, no filming), "film", or "both"
  "on_camera": {"available": true, "who": ["founder"]},
  "human_voiceover": {"available": true, "who": "founder"},
  "ai_voice_allowed": false,
  "screen_recordings": true,
  "screenshots": true,
  "existing_footage": ["product shots"],
  "client_testimonials": {"available": false, "permission": false},
  "ai_visuals": "none",            # "none", "b-roll only", or "yes"
  "statics_ok": true,
  "filming_days": 1,
  "notes": ""
}
"""

import json
from pathlib import Path

MAKER_QUESTION = ("maker", "Which tool will build the video: VideoClaw, VideoMaven, or another tool (name it)? Or will you film it yourself, or both? "
                            "Whichever it is, WMA gives you the same script and plan.")
TOOLS = ("VideoClaw", "VideoMaven")


def tool_name(profile: dict) -> str:
    """The tool that builds the video, as the person named it. VideoClaw unless they picked another."""
    t = str(profile.get("tool") or "").strip()
    return t or "VideoClaw"


FILM = "film"  # tool_of's answer when the brand films it: no tool to name


def tool_of(run_folder) -> str:
    p = Path(run_folder) / "production.json"
    try:
        prof = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        return "VideoClaw"
    if str(prof.get("maker", "")).lower() == "film":
        return FILM
    return tool_name(prof)


def name_tool(text: str, tool: str) -> str:
    """Show the person's own tool wherever the process names VideoClaw. When they film it, name no tool at all."""
    if tool == FILM:
        for a, b in (("Write the VideoClaw brief", "Write the shot-for-shot brief"), ("the VideoClaw brief", "the shot-for-shot brief"),
                     ("The VideoClaw brief", "The shot-for-shot brief"), ("# VideoClaw brief", "# Shot-for-shot brief"),
                     ("VideoClaw brief", "shot-for-shot brief"), ("VideoClaw makes the video", "A video tool makes the video"),
                     ("for VideoClaw", "for the video"), ("VideoClaw", "the video tool")):
            text = text.replace(a, b)
        return text
    return text if not tool or tool == "VideoClaw" else text.replace("VideoClaw", tool)

# Asked only if you film (maker "film" or "both").
QUESTIONS = [
    ("on_camera", "Will anyone appear on camera? Who (founder, team, customers, hired creators)?"),
    ("human_voiceover", "Can someone record voiceovers in their own voice? Who?"),
    ("ai_voice_allowed", "Is an AI voice ever acceptable? (Default: no.)"),
    ("screen_recordings", "Can you screen-record the product or real work?"),
    ("screenshots", "Can you share screenshots (results, reviews, messages), with details blurred?"),
    ("existing_footage", "What footage already exists (product shots, UGC, past ads, events)?"),
    ("client_testimonials", "Do you have client clips or quotes you have permission to use?"),
    ("ai_visuals", "Are AI-generated visuals allowed: none, B-roll only, or yes?"),
    ("statics_ok", "Are static image ads and carousels OK?"),
    ("filming_days", "How much filming time is realistic per batch (days)?"),
]


# Asked if VideoClaw makes the video: only what goes into it. No filming questions.
VIDEOCLAW_QUESTIONS = [
    ("existing_footage", "What brand assets can the video tool use: logo, product images, packaging, existing clips?"),
    ("screenshots", "Can you share screenshots (results, reviews, messages), with details blurred?"),
    ("client_testimonials", "Do you have client clips or quotes you have permission to use?"),
    ("ai_voice_allowed", "Is an AI voice OK, or do you want to send a voiceover in your own voice?"),
    ("statics_ok", "Are static image ads and carousels OK too?"),
]


def maker(profile: dict) -> str:
    m = str(profile.get("maker", "both")).lower()
    return m if m in ("videoclaw", "film", "both") else "both"


def questions_for(profile: dict) -> list:
    """The production questions to ask, given who makes the video."""
    m = maker(profile)
    if m == "videoclaw":
        return [MAKER_QUESTION] + VIDEOCLAW_QUESTIONS
    return [MAKER_QUESTION] + QUESTIONS


def _has(profile: dict, key: str) -> bool:
    v = profile.get(key)
    if isinstance(v, dict):
        return bool(v.get("available")) and v.get("permission", True) is not False
    if isinstance(v, list):
        return len(v) > 0
    if isinstance(v, str):
        return v.strip().lower() not in ("", "none", "no", "false")
    return bool(v)


def capabilities(profile: dict) -> dict:
    if maker(profile) == "videoclaw":
        # VideoClaw generates the people, voice, and footage. Real proof still has to be real.
        return {"on_camera": True, "voice": True, "human_voice": _has(profile, "human_voiceover"), "screen": True,
                "screenshots": _has(profile, "screenshots"), "footage": True,
                "testimonials": _has(profile, "client_testimonials"), "statics": _has(profile, "statics_ok")}
    return {
        "on_camera": _has(profile, "on_camera"),
        "voice": _has(profile, "human_voiceover") or bool(profile.get("ai_voice_allowed")),
        "human_voice": _has(profile, "human_voiceover"),
        "screen": _has(profile, "screen_recordings"),
        "screenshots": _has(profile, "screenshots"),
        "footage": _has(profile, "existing_footage") or str(profile.get("ai_visuals", "none")).lower() != "none",
        "testimonials": _has(profile, "client_testimonials"),
        "statics": _has(profile, "statics_ok"),
    }


# Keywords found in a concept's format, and what each needs. Any one option in a list is enough.
FORMAT_NEEDS = [
    (("talking head", "founder", "ugc", "green screen", "reply", "podcast", "interview", "selfie"), [["on_camera"]]),
    (("testimonial", "customer story", "case study"), [["testimonials"]]),
    (("demo", "walkthrough", "screen"), [["screen"], ["on_camera"]]),
    (("vsl", "voiceover", "explainer", "documentary"), [["voice", "footage"], ["voice", "screen"], ["on_camera"]]),
    (("b-roll", "montage", "lifestyle"), [["footage"]]),
    (("static", "carousel", "image", "text-heavy"), [["statics"]]),
]


def needs_for(fmt: str) -> list:
    f = (fmt or "").lower()
    for words, options in FORMAT_NEEDS:
        if any(w in f for w in words):
            return options
    return []


def feasible(concepts: list, profile: dict) -> list:
    caps = capabilities(profile)
    out = []
    for c in concepts:
        options = needs_for(c.get("format", ""))
        ok = not options or any(all(caps[n] for n in opt) for opt in options)
        missing = [] if ok else sorted({n for opt in options for n in opt if not caps[n]})
        out.append({"id": c.get("id"), "format": c.get("format", ""), "ok": ok, "missing": missing})
    return out


def limits_text(profile: dict) -> str:
    caps = capabilities(profile)
    yes = lambda b: "Yes" if b else "No"
    if maker(profile) == "videoclaw":
        lines = [
            "VideoClaw makes the video. Nothing is filmed or recorded by the brand. Never ask them to shoot or record.",
            "- VideoClaw remakes one source video shot by shot, with AI visuals and voice.",
            f"- Brand assets to use: {', '.join(profile.get('existing_footage') or []) or 'logo and product images only'}",
            f"- Screenshots: {yes(caps['screenshots'])}",
            f"- Client testimonials with permission: {yes(caps['testimonials'])}. Never present an AI person as a real customer.",
            f"- Static ads and carousels: {yes(caps['statics'])}",
        ]
        if profile.get("notes"):
            lines.append(f"- Notes: {profile['notes']}")
        return "\n".join(lines)
    who = profile.get("on_camera", {}).get("who", []) if isinstance(profile.get("on_camera"), dict) else []
    vo = profile.get("human_voiceover", {}).get("who", "") if isinstance(profile.get("human_voiceover"), dict) else ""
    lines = [
        "Production limits. Plan and write only what these allow. Never invent footage, people, voices, results, or quotes.",
        f"- People on camera: {yes(caps['on_camera'])}" + (f" ({', '.join(who)})" if who else ""),
        f"- Human voiceover: {yes(caps['human_voice'])}" + (f" ({vo})" if vo else ""),
        f"- AI voice allowed: {yes(bool(profile.get('ai_voice_allowed')))}",
        f"- Screen recordings: {yes(caps['screen'])}",
        f"- Screenshots: {yes(caps['screenshots'])}",
        f"- Existing footage: {', '.join(profile.get('existing_footage') or []) or 'none'}",
        f"- Client testimonials with permission: {yes(caps['testimonials'])}",
        f"- AI visuals: {profile.get('ai_visuals', 'none')}",
        f"- Static ads and carousels: {yes(caps['statics'])}",
        f"- Filming time per batch: {profile.get('filming_days', 'not set')} day(s)",
    ]
    if not caps["on_camera"]:
        lines.append("- No one on camera: use screen recordings, screenshots, existing footage, text-led video, and statics.")
    if not caps["voice"]:
        lines.append("- No voice: use on-screen text and captions carrying the script, with music only.")
    if profile.get("notes"):
        lines.append(f"- Notes: {profile['notes']}")
    return "\n".join(lines)


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
