from flask import Flask, request, jsonify, render_template
from services.scoring_service import ScoringService
from services.visualization_service import VisualizationService

app = Flask(__name__)
scoring_service = ScoringService()
visualization_service = VisualizationService()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/indicators', methods=['GET'])
def get_indicators():
    indicators = scoring_service.get_all_indicators()
    return jsonify(indicators)

@app.route('/api/scenarios', methods=['GET'])
def get_scenarios():
    scenarios = scoring_service.get_scenarios()
    return jsonify(scenarios)

@app.route('/api/calculate', methods=['POST'])
def calculate_score():
    data = request.json
    input_data = data.get('input_data', {})
    scenario_id = data.get('scenario_id', 'pharmaceutical')
    alpha = data.get('alpha', 0.6)
    
    result = scoring_service.calculate_score(input_data, scenario_id, alpha)
    
    radar_data = visualization_service.generate_radar_data(result['sub_scores'])
    weight_chart_data = visualization_service.generate_weight_chart_data(result['weights'])
    heatmap_data = visualization_service.generate_heatmap_data(input_data)
    
    all_scenario_scores = scoring_service.calculate_all_scenarios(input_data, alpha)
    comparison_data = [{
        'name': item['scenario_name'],
        'score': item['score'],
        'is_current': item['scenario_id'] == scenario_id
    } for item in all_scenario_scores]
    
    return jsonify({
        'final_score': result['final_score'],
        'sub_scores': result['sub_scores'],
        'weights': result['weights'],
        'radar_data': radar_data,
        'weight_chart_data': weight_chart_data,
        'heatmap_data': heatmap_data,
        'comparison_data': comparison_data
    })

@app.route('/api/weights', methods=['POST'])
def get_weights():
    data = request.json
    input_data = data.get('input_data', [])
    scenario_id = data.get('scenario_id', 'pharmaceutical')
    alpha = data.get('alpha', 0.6)
    
    weights = scoring_service.calculate_dynamic_weights(input_data, scenario_id, alpha)
    return jsonify(weights)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
