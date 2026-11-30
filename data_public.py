import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import streamlit as st

SAMPLE_DATA_PATH = Path("data/public_matches.sample.json")
PUBLIC_DATA_PATH = Path("data/public_matches.json")


@st.cache_data(ttl=180)
def load_public_dataset() -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    target = PUBLIC_DATA_PATH if PUBLIC_DATA_PATH.exists() else SAMPLE_DATA_PATH
    if not target.exists():
        return (
            {
                "updated_at_wib": "-",
                "cutoff_hour_wib": 12,
                "vig_pct": 6.0,
                "min_reliable_sample": 30,
                "default_stake_idr": 50000,
                "reference_odds": 1.80,
            },
            [],
        )
    payload = json.loads(target.read_text(encoding="utf-8"))
    meta = payload.get("meta") or {}
    matches = payload.get("matches") or []
    return meta, matches
