from dataclasses import dataclass
from typing import Optional


# =========================================================
# TRACK
# =========================================================


@dataclass
class MusicTrack:
    query: str
    title: str
    webpage_url: Optional[str]
    thumbnail: Optional[str]
    duration: Optional[int]
    uploader: str
    requester_id: int

    # True uniquement si le morceau a été choisi
    # automatiquement par le DJ.
    is_dj_track: bool = False

    # Morceau ayant servi de base à la recommandation.
    dj_seed_title: Optional[str] = None
