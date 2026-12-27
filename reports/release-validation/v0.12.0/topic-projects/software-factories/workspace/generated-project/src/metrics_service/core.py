def summarize(values):
    if not values:
        raise ValueError('values must not be empty')
    nums = [float(value) for value in values]
    return {'count': len(nums), 'total': sum(nums), 'mean': sum(nums) / len(nums)}
