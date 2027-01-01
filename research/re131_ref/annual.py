def annual(short, long, january, wallet):
    return (0.75 if short > long else 1.0, wallet if january else 0)
