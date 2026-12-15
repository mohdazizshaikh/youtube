"""Exact prior recovery ledger recognition; no inferred numbered migrations."""


def plan(expected, old, r013_pin, r016_pin):
    r013 = {**expected, 'R013': r013_pin}
    r016 = {**r013, 'R016': r016_pin}
    if old == {k: v for k, v in expected.items() if k != 'R012'}:
        return 'R010', True, False, False
    if old == expected:
        return 'R012', False, False, False
    if old == r013:
        return 'R013', False, True, False
    if old == r016:
        return 'R016', False, True, True
    raise ValueError('Unknown migration history; only exact R010/R012/R013/R016 schemas supported')
