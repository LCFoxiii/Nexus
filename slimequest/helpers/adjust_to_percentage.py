def SQAdjustToPercentage(a, b, divider) -> float:
    diff = max(a - b, 0.0)
    return diff / divider