import json
import os

class VisualizationService:
    def __init__(self):
        self.indicators = self.load_indicators()
        self.scenarios = self.load_scenarios()
    
    def load_indicators(self):
        with open(os.path.join(os.path.dirname(__file__), '../data/indicators.json'), 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def load_scenarios(self):
        with open(os.path.join(os.path.dirname(__file__), '../data/scenarios.json'), 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def generate_radar_data(self, sub_scores):
        categories = self.indicators['categories']
        radar_data = []
        
        for category in categories:
            score = sub_scores.get(category['id'], 0)
            radar_data.append({
                'name': category['name'],
                'value': round(score, 2)
            })
        
        return {
            'indicator': [{'name': item['name']} for item in radar_data],
            'series': [{
                'name': '绿色度评分',
                'value': [item['value'] for item in radar_data]
            }]
        }
    
    def generate_weight_chart_data(self, weights):
        categories = self.indicators['categories']
        category_names = {cat['id']: cat['name'] for cat in categories}
        
        data = {
            'categories': [category_names[cat_id] for cat_id in weights['final_weights'].keys()],
            'ahp_weights': [round(weights['ahp_weights'][cat_id] * 100, 2) for cat_id in weights['final_weights'].keys()],
            'entropy_weights': [round(weights['entropy_weights'][cat_id] * 100, 2) for cat_id in weights['final_weights'].keys()],
            'final_weights': [round(weights['final_weights'][cat_id] * 100, 2) for cat_id in weights['final_weights'].keys()]
        }
        
        return data
    
    def generate_heatmap_data(self, input_data):
        categories = self.indicators['categories']
        heatmap_data = []
        
        for category in categories:
            cat_data = input_data.get(category['id'], {})
            for indicator in category['indicators']:
                value = cat_data.get(indicator['id'], 0)
                heatmap_data.append({
                    'category': category['name'],
                    'indicator': indicator['name'],
                    'value': value,
                    'type': indicator['type']
                })
        
        return heatmap_data
    
    def generate_scenario_comparison_data(self, base_score, scenario_id):
        scenarios = self.scenarios['scenarios']
        comparison_data = []
        
        for scenario in scenarios:
            if scenario['id'] == scenario_id:
                comparison_data.append({
                    'name': scenario['name'],
                    'score': base_score,
                    'is_current': True
                })
            else:
                comparison_data.append({
                    'name': scenario['name'],
                    'score': round(base_score * 0.8 + (scenario['id'].count('high') * 5), 2),
                    'is_current': False
                })
        
        return comparison_data
