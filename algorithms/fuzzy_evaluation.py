import numpy as np

def build_membership_matrix(data, indicators):
    membership_matrix = []
    for row in data:
        row_membership = []
        for i, val in enumerate(row):
            indicator = indicators[i]
            if indicator['type'] == 'lower_better':
                row_membership.append(calculate_lower_better_membership(val, indicator))
            elif indicator['type'] == 'higher_better':
                row_membership.append(calculate_higher_better_membership(val, indicator))
            elif indicator['type'] == 'range_better':
                row_membership.append(calculate_range_membership(val, indicator))
            else:
                row_membership.append(0.5)
        membership_matrix.append(row_membership)
    return np.array(membership_matrix)

def calculate_lower_better_membership(value, indicator):
    max_val = indicator.get('max', 100)
    min_val = indicator.get('min', 0)
    if value <= min_val:
        return 1.0
    elif value >= max_val:
        return 0.0
    else:
        return (max_val - value) / (max_val - min_val)

def calculate_higher_better_membership(value, indicator):
    max_val = indicator.get('max', 100)
    min_val = indicator.get('min', 0)
    if value >= max_val:
        return 1.0
    elif value <= min_val:
        return 0.0
    else:
        return (value - min_val) / (max_val - min_val)

def calculate_range_membership(value, indicator):
    optimal_low = indicator.get('optimal_low', 30)
    optimal_high = indicator.get('optimal_high', 70)
    max_val = indicator.get('max', 100)
    min_val = indicator.get('min', 0)
    
    if optimal_low <= value <= optimal_high:
        return 1.0
    elif value < optimal_low:
        return (value - min_val) / (optimal_low - min_val) if optimal_low > min_val else 0.0
    else:
        return (max_val - value) / (max_val - optimal_high) if max_val > optimal_high else 0.0

def fuzzy_comprehensive_evaluation(membership_matrix, weights):
    weights = np.array(weights)
    result = membership_matrix @ weights
    return result.tolist()

def calculate_comprehensive_score(membership_matrix, weights):
    weights = np.array(weights)
    scores = membership_matrix @ weights
    final_score = np.mean(scores) * 100
    return final_score
