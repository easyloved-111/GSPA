import json
import os
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

from algorithms.ahp import calculate_ahp_weight, build_comparison_matrix
from algorithms.entropy_weight import calculate_sensitivity_weight
from algorithms.fuzzy_evaluation import build_membership_matrix, calculate_comprehensive_score

try:
    import numpy as np
except ImportError:
    logger.warning("numpy not available, using pure Python implementation")
    class FakeNumpy:
        @staticmethod
        def array(x):
            return x
        @staticmethod
        def mean(x):
            if isinstance(x, list):
                return sum(x) / len(x) if x else 0
            return x
        @staticmethod
        def dot(a, b):
            if len(a) == 0 or len(b) == 0:
                return 0
            if isinstance(a[0], list):
                return [sum(a[i][j] * b[j] for j in range(len(b))) for i in range(len(a))]
            return sum(a[i] * b[i] for i in range(len(a)))
    np = FakeNumpy()

class ScoringService:
    def __init__(self):
        self.indicators = self.load_indicators()
        self.scenarios = self.load_scenarios()
    
    def load_indicators(self):
        with open(os.path.join(os.path.dirname(__file__), '../data/indicators.json'), 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def load_scenarios(self):
        with open(os.path.join(os.path.dirname(__file__), '../data/scenarios.json'), 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_all_indicators(self):
        all_indicators = []
        for category in self.indicators['categories']:
            for indicator in category['indicators']:
                all_indicators.append({
                    'id': indicator['id'],
                    'name': indicator['name'],
                    'category': category['name'],
                    'category_id': category['id'],
                    'type': indicator['type'],
                    'min': indicator['min'],
                    'max': indicator['max'],
                    'unit': indicator.get('unit', '')
                })
        return all_indicators
    
    def get_scenarios(self):
        return self.scenarios['scenarios']
    
    def calculate_dynamic_weights(self, input_data, scenario_id, alpha=0.6):
        default_weights = self.scenarios['default_ahp_weights']
        scenario = next((s for s in self.scenarios['scenarios'] if s['id'] == scenario_id), None)
        adjustments = scenario['weight_adjustments'] if scenario else {}
        
        logger.debug(f"场景: {scenario_id}, 调整系数: {adjustments}")
        
        adjusted_ahp_weights = {}
        for category_id, weight in default_weights.items():
            adjustment = adjustments.get(category_id, 1.0)
            adjusted_ahp_weights[category_id] = weight * adjustment
        
        total = sum(adjusted_ahp_weights.values())
        normalized_ahp = {k: v / total for k, v in adjusted_ahp_weights.items()}
        
        logger.debug(f"调整后的AHP权重: {normalized_ahp}")
        
        entropy_weights = {}
        category_ids = list(default_weights.keys())
        
        # 使用敏感性分析计算客观权重（单样本支持）
        if input_data and len(input_data) >= 1:
            single_data = input_data[0]
            scoring_func = lambda data: self._calculate_single_score_for_sensitivity(data, scenario_id)
            entropy_weights = calculate_sensitivity_weight(single_data, category_ids, scoring_func)
            logger.debug(f"敏感性分析权重: {entropy_weights}")
        
        if not entropy_weights:
            entropy_weights = {k: 1/len(default_weights) for k in default_weights.keys()}
            logger.debug(f"使用均匀权重: {entropy_weights}")
        
        final_weights = {}
        for cat_id in default_weights.keys():
            final_weights[cat_id] = alpha * normalized_ahp[cat_id] + (1 - alpha) * entropy_weights[cat_id]
        
        total_final = sum(final_weights.values())
        final_weights = {k: v / total_final for k, v in final_weights.items()}
        
        logger.debug(f"最终权重: {final_weights}")
        
        return {
            'ahp_weights': normalized_ahp,
            'entropy_weights': entropy_weights,
            'final_weights': final_weights,
            'alpha': alpha
        }
    
    def _calculate_single_score_for_sensitivity(self, input_data, scenario_id):
        scenario = next((s for s in self.scenarios['scenarios'] if s['id'] == scenario_id), None)
        adjustments = scenario['weight_adjustments'] if scenario else {}
        
        all_indicators_list = self.get_all_indicators()
        total_score = 0
        total_weight = 0
        
        for category in self.indicators['categories']:
            cat_id = category['id']
            cat_data = input_data.get(cat_id, {})
            adjustment = adjustments.get(cat_id, 1.0)
            
            cat_indicators = [ind for ind in all_indicators_list if ind['category_id'] == cat_id]
            cat_flat_data = [cat_data.get(ind['id'], 0) for ind in cat_indicators]
            
            if cat_flat_data:
                cat_membership = build_membership_matrix([cat_flat_data], cat_indicators)
                raw_cat_score = sum(cat_membership[0]) / len(cat_membership[0])
                adjusted_cat_score = raw_cat_score * adjustment
                total_score += adjusted_cat_score
                total_weight += 1
        
        return total_score / total_weight if total_weight > 0 else 0
    
    def calculate_score(self, input_data, scenario_id, alpha=0.6):
        weights_result = self.calculate_dynamic_weights([input_data], scenario_id, alpha)
        final_weights = weights_result['final_weights']
        
        scenario = next((s for s in self.scenarios['scenarios'] if s['id'] == scenario_id), None)
        adjustments = scenario['weight_adjustments'] if scenario else {}
        
        logger.debug(f"计算评分 - 场景: {scenario_id}, 权重: {final_weights}, 调整系数: {adjustments}")
        
        all_indicators_list = self.get_all_indicators()
        
        sub_scores = {}
        total_weighted_score = 0
        total_weight = 0
        
        for category in self.indicators['categories']:
            cat_id = category['id']
            cat_data = input_data.get(cat_id, {})
            cat_weight = final_weights.get(cat_id, 0)
            adjustment = adjustments.get(cat_id, 1.0)
            
            cat_indicators = [ind for ind in all_indicators_list if ind['category_id'] == cat_id]
            cat_flat_data = [cat_data.get(ind['id'], 0) for ind in cat_indicators]
            
            if cat_flat_data:
                cat_membership = build_membership_matrix([cat_flat_data], cat_indicators)
                
                raw_cat_score = sum(cat_membership[0]) / len(cat_membership[0])
                
                adjusted_cat_score = raw_cat_score * adjustment
                
                sub_scores[cat_id] = min(adjusted_cat_score, 1.0) * 100
                
                total_weighted_score += adjusted_cat_score * cat_weight
                total_weight += cat_weight
                logger.debug(f"类别: {cat_id}, 原始得分: {raw_cat_score}, 调整后: {adjusted_cat_score}, 权重: {cat_weight}, 调整系数: {adjustment}")
        
        final_score = (total_weighted_score / total_weight) * 100 if total_weight > 0 else 0
        
        logger.debug(f"最终评分: {final_score}")
        
        return {
            'final_score': round(final_score, 2),
            'sub_scores': sub_scores,
            'weights': weights_result,
            'indicators': all_indicators_list
        }
    
    def calculate_all_scenarios(self, input_data, alpha=0.6):
        results = []
        scenarios = self.scenarios['scenarios']
        
        for scenario in scenarios:
            result = self.calculate_score(input_data, scenario['id'], alpha)
            results.append({
                'scenario_id': scenario['id'],
                'scenario_name': scenario['name'],
                'score': result['final_score']
            })
        
        return results
