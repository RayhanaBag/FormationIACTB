"""CTB: use only explicitly supplied French department codes.

The pedagogical extract reduces locations to '31' or 'inconnue_ou_hors31'.
Never turn the latter into a specific department, address, or distance.
"""
from __future__ import annotations

# Recognizes conventional department codes in a future, less-minimized extract.
# 20 is historically used for Corsica in some older data; do not silently relabel it.
_CODES = {f'{i:02d}' for i in range(1, 96) if i != 20} | {'2A', '2B'} | {f'97{i}' for i in range(1,7)}

def department_from_zone(zone: str | None) -> str | None:
    """Return an explicit department code, or None when ambiguous/unknown."""
    code = str(zone or '').strip().upper()
    return code if code in _CODES else None

def department_comparison(volunteer_zone: str | None, association_zone: str | None) -> tuple[str | None,str | None,str, int | None]:
    """Compare known departments. Unknown is not treated as a mismatch."""
    v = department_from_zone(volunteer_zone)
    a = department_from_zone(association_zone)
    if v is None or a is None:
        return (v,a,'NON_DETERMINABLE',None)
    return (v,a,'MEME_DEPARTEMENT' if v==a else 'DEPARTEMENTS_DIFFERENTS',int(v==a))
