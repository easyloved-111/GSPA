def calculate_sensitivity_weight(input_data, category_ids, scoring_func, delta=0.05):
    if not input_data or not category_ids:
        return {cat_id: 1.0/len(category_ids) if category_ids else 0.0 for cat_id in category_ids}
    
    base_score = scoring_func(input_data)
    
    sensitivities = {}
    for cat_id in category_ids:
        perturbed_data_plus = perturb_data(input_data, cat_id, delta)
        perturbed_data_minus = perturb_data(input_data, cat_id, -delta)
        
        score_plus = scoring_func(perturbed_data_plus)
        score_minus = scoring_func(perturbed_data_minus)
        
        sensitivity = abs(score_plus - score_minus) / (2 * delta)
        sensitivities[cat_id] = max(sensitivity, 1e-10)
    
    total_sensitivity = sum(sensitivities.values())
    if total_sensitivity == 0:
        return {cat_id: 1.0/len(category_ids) for cat_id in category_ids}
    
    weights = {cat_id: sens / total_sensitivity for cat_id, sens in sensitivities.items()}
    
    return weights


def perturb_data(input_data, category_id, delta):
    perturbed = {}
    for cat_id, cat_data in input_data.items():
        if cat_id == category_id and isinstance(cat_data, dict):
            perturbed_cat = {}
            for key, value in cat_data.items():
                if isinstance(value, (int, float)):
                    perturbed_cat[key] = value * (1 + delta)
                else:
                    perturbed_cat[key] = value
            perturbed[cat_id] = perturbed_cat
        else:
            perturbed[cat_id] = cat_data
    return perturbed
