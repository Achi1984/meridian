import math


WINDOW = 200


def flags(prices):
    result = [0] * len(prices)
    for index in range(WINDOW - 1, len(prices)-1):
        average = math.fsum(prices[index - WINDOW + 1:index + 1]) / WINDOW
        if prices[index] > average:
            result[index+1] = 1
    return result

