def fills(d, price, opening, high, low):
    return (d == 1 and price < opening and low < price) or (
        d == -1 and price > opening and high > price
    )
