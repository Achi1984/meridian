"""ECO168. Synthetic data contract, never starts a collector."""
def inspect(event,seen):
    fields=('bar_end','available','received','decided','recorded')
    if not isinstance(event,dict) or not all(type(event.get(k)) is int and 0<event[k]<1796083200000 for k in fields):
        return 'missing_or_cutoff'
    if not all(isinstance(event.get(k),str) and event[k].strip() for k in ('instrument','source','version','digest')):
        return 'identity'
    if not event.get('complete') is True or not event.get('synchronized') is True:return 'unverified'
    seq=[event[k] for k in fields]
    if seq!=sorted(seq):return 'clock'
    key=tuple(event[k] for k in ('instrument','source','version','bar_end'))
    if key in seen:return 'duplicate' if seen[key]==event['digest'] else 'revision'
    seen[key]=event['digest']
    return dict(delivery_ms=event['received']-event['available'],processing_ms=event['decided']-event['received'],
                recording_ms=event['recorded']-event['decided'],order_allowed=False)
