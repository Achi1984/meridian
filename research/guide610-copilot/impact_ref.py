def impact(removed, added):
    """Return avoided losses, forgone gains, replacement net R and total delta."""
    avoided_losses = -sum(value for value in removed if value < 0)
    forgone_gains = sum(value for value in removed if value > 0)
    replacement_net = sum(added)
    return (
        avoided_losses,
        forgone_gains,
        replacement_net,
        avoided_losses - forgone_gains + replacement_net,
    )
