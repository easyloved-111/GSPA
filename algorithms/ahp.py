def calculate_ahp_weight(comparison_matrix):
    n = len(comparison_matrix)
    col_sums = [sum(row[j] for row in comparison_matrix) for j in range(n)]
    normalized_matrix = [[comparison_matrix[i][j] / col_sums[j] for j in range(n)] for i in range(n)]
    
    weights = [sum(row[i] for row in normalized_matrix) / n for i in range(n)]
    
    weighted_sums = [sum(comparison_matrix[i][j] * weights[j] for j in range(n)) for i in range(n)]
    max_eigenvalue = sum(weighted_sums[i] / weights[i] for i in range(n)) / n
    
    ci = (max_eigenvalue - n) / (n - 1) if n > 1 else 0
    ri = [0, 0, 0.58, 0.9, 1.12, 1.24, 1.32, 1.41, 1.45]
    cr = ci / ri[n-1] if n > 2 else 0
    
    return weights, cr

def build_comparison_matrix(pairwise_comparisons):
    n = len(pairwise_comparisons)
    matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                matrix[i][j] = 1.0
            else:
                matrix[i][j] = pairwise_comparisons[i][j]
                matrix[j][i] = 1.0 / pairwise_comparisons[i][j]
    return matrix
