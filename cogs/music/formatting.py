from typing import Optional


# =========================================================
# FORMAT DURÉE
# =========================================================


def format_duration(
    duration: Optional[int],
) -> str:

    if not duration:
        return "Inconnue"

    hours, remainder = divmod(
        int(duration),
        3600,
    )

    minutes, seconds = divmod(
        remainder,
        60,
    )

    if hours > 0:
        return f"{hours}:" f"{minutes:02d}:" f"{seconds:02d}"

    return f"{minutes}:{seconds:02d}"
