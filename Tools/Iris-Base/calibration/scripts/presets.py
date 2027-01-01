"""One isolated catalog change at a time, on the pilot's A09 front projection.

A variant has only one observation. Treat small deviations from the controls
as sampling noise, and bound larger ones to the range of the shared body rig.
No side profile, physical height or muscle relief is recovered from these PNGs.
"""
from math import isfinite, tanh


# Maximum fractional width changes. Keep independent chest edits modest
# because the upper arm roots and clothing straps must still clear the torso.
_LIMIT = dict(shoulders=.14, chest=.07, waist=.16, hips=.12, thigh=.08, arm=.14)
_WIDTHS = {
    'build': tuple(_LIMIT),
    'bustSize': ('chest',),
    'chestShape': ('chest',),
    'waistShape': ('waist',),
    'gluteSize': ('hips',),
    'hipWidth': ('hips',),
    'thighThickness': ('thigh',),
    'muscleDefinition': ('arm', 'thigh'),
    'shoulderWidth': ('shoulders',),
}
_VERTICAL = ('proportions', 'height', 'legProportion')


def variant(cohort, option):
    """Return a new full fit for a fieldId:optionId pair from this cohort."""
    if not isinstance(option, str) or option.count(':') != 1:
        raise ValueError('Expected fieldId:optionId')
    field, key = option.split(':')
    if (field not in _WIDTHS and field not in _VERTICAL
            or key not in cohort['variants'].get(field, {})):
        raise ValueError(f'Unknown body option for this pilot: {option!r}')
    fit = cohort['median'].copy()
    if key == 'notset':
        return fit
    sample = cohort['variants'][field][key]
    if sample['flags']:
        raise ValueError(f'Review flagged measurement {option} before fitting')
    delta, spread = sample['delta'], cohort['sigmaMAD']

    def shift(limit, *landmarks):
        # Pool linked landmarks first. Correlated errors do not cancel out
        # like independent samples, so retain the average control spread.
        d = sum(delta[k] for k in landmarks) / len(landmarks)
        noise = sum(spread[k] for k in landmarks) / len(landmarks)
        if not isfinite(d) or not isfinite(noise) or noise < 0:
            raise ValueError(f'Invalid measurement for {option}')
        strength = d*d / (d*d + max(noise, .01)**2)
        return limit * tanh(strength * d / limit)

    for name in _WIDTHS.get(field, ()):
        fit[name] += shift(fit[name] * _LIMIT[name], name)

    # Respect the shared pelvis fork in Trunk.lower. Never widen an unrelated
    # hip to accommodate a thigh-only selection, or shrink a fixed thigh.
    if 'thigh' in _WIDTHS.get(field, ()):
        fit['thigh'] = min(fit['thigh'], fit['hips'] * .497)
    elif 'hips' in _WIDTHS.get(field, ()):
        fit['hips'] = max(fit['hips'], fit['thigh'] / .497)

    # Keep the neck and upper spline intervals intact; the head scales about
    # the crown in compile.py. Soles and real-world height remain fixed.
    if field in ('height', 'proportions'):
        upper = shift(12, 'chinY', 'shoulderY')
        for name in ('chinY', 'shoulderY', 'chestY', 'waistY'):
            fit[name] += upper
    if field in ('height', 'legProportion'):
        pelvis = shift(17, 'hipY', 'crotchY')
        fit['hipY'] += pelvis
        fit['crotchY'] += pelvis
        # Bias the knee toward its fractional position on the leg, retaining
        # some of the measured shift without following a single noisy knee.
        fit['kneeY'] += .5 * (pelvis * .5 + shift(12, 'kneeY'))
    return {k: round(v, 3) for k, v in fit.items()}
