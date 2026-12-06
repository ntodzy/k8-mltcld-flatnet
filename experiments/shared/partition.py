"""Disjoint rebuild-block selections retain globally stable block identities."""
def select_blocks(plan, block_ids=None, exclude=()):
    available={s['block'] for s in plan}
    selected=available if block_ids is None else set(block_ids)
    if not selected or not selected<=available:
        raise ValueError('Select block IDs from the full study design')
    if block_ids is not None and len(selected)!=len(block_ids):
        raise ValueError('Duplicate block IDs')
    names={s['name'] for s in plan}
    if not set(exclude)<=names:raise ValueError('Unknown excluded case')
    return [s for s in plan if s['block'] in selected and s['name'] not in exclude]
