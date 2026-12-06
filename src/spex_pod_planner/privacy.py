from __future__ import annotations

from dataclasses import dataclass

from .catalog import PodModel

# Practical open-office screening bands used by workplace planners.
# These are planning heuristics, not laboratory certifications.
# Published enclosure sound-reduction figures are treated as a proxy input only.
PRIVACY_BANDS = (
    (15.0, "low", "Conversation is still easy to follow outside the pod."),
    (25.0, "moderate", "Speech is muffled; short phrases may still be intelligible nearby."),
    (30.0, "high", "Most speech content is hard to follow at a short distance."),
    (35.0, "very_high", "Suitable for confidential calls in a typical open office, subject to site noise."),
)


@dataclass(frozen=True)
class PrivacyScreen:
    model_id: str
    model_name: str
    published_reduction_db: float
    ambient_db: float
    estimated_outside_speech_db: float
    band: str
    guidance: str
    caveats: tuple[str, ...]


def classify_reduction(reduction_db: float) -> tuple[str, str]:
    band = "low"
    guidance = PRIVACY_BANDS[0][2]
    for threshold, name, text in PRIVACY_BANDS:
        if reduction_db >= threshold:
            band = name
            guidance = text
    return band, guidance


def screen_privacy(
    model: PodModel,
    *,
    ambient_db: float = 45.0,
    inside_speech_db: float = 60.0,
) -> PrivacyScreen:
    """Screen expected outside speech level using published reduction as a proxy.

    This is intentionally simple: outside ≈ inside_speech - published_reduction,
    then compared with ambient level for a qualitative band. It is not an ISO
    test report and must not be used as a certified DS,A claim.
    """
    if ambient_db < 20 or ambient_db > 80:
        raise ValueError("ambient_db should be a realistic open-office value, roughly 20–80 dB.")
    if inside_speech_db < 40 or inside_speech_db > 85:
        raise ValueError("inside_speech_db should be a realistic talker level, roughly 40–85 dB.")

    reduction = model.published_sound_reduction_db
    outside = inside_speech_db - reduction
    band, guidance = classify_reduction(reduction)

    # If residual speech is near or below ambient, bump qualitative confidence wording.
    margin = ambient_db - outside
    if margin >= 10 and band in {"moderate", "high"}:
        guidance = guidance + " Residual speech is likely masked by ambient noise."
    elif margin < 0:
        guidance = guidance + " Ambient is quieter than residual speech; privacy may feel weaker."

    caveats = (
        "Uses published product sound-reduction figures as a planning proxy only.",
        "Not a substitute for ISO 23351-1 laboratory speech level reduction (DS,A) testing.",
        "Confirm model, configuration, installation, and site conditions before procurement.",
    )
    return PrivacyScreen(
        model_id=model.id,
        model_name=model.name,
        published_reduction_db=reduction,
        ambient_db=ambient_db,
        estimated_outside_speech_db=round(outside, 1),
        band=band,
        guidance=guidance,
        caveats=caveats,
    )
