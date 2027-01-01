"""Reference calculation for streaks of already settled account returns."""


def streak(returns):
    max_count = count = 0
    max_loss = loss = 0.0
    for ret in returns:
        if ret < 0:
            count += 1
            loss += -ret * (1 - loss)
            max_count = max(max_count, count)
            max_loss = max(max_loss, loss)
        else:
            count = 0
            loss = 0.0
    return max_count, max_loss
