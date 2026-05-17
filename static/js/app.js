class IGAASApp {
    constructor() {
        this.indicators = [];
        this.scenarios = [];
        this.currentScenario = 'pharmaceutical';
        this.alpha = 0.6;
        this.inputData = {};
        this.charts = {};
        this.init();
    }

    async init() {
        await this.loadData();
        this.setupEventListeners();
        this.renderScenarioSelector();
        this.renderIndicatorAccordion();
        this.initCharts();
        this.calculate();
    }

    async loadData() {
        const [indicatorsRes, scenariosRes] = await Promise.all([
            fetch('/api/indicators'),
            fetch('/api/scenarios')
        ]);
        this.indicators = await indicatorsRes.json();
        this.scenarios = await scenariosRes.json();
    }

    setupEventListeners() {
        document.getElementById('alpha-slider').addEventListener('input', (e) => {
            this.alpha = parseFloat(e.target.value);
            document.getElementById('alpha-value').textContent = this.alpha;
            this.calculate();
        });

        document.getElementById('export-pdf').addEventListener('click', () => this.exportPDF());
        document.getElementById('export-excel').addEventListener('click', () => this.exportExcel());
        document.getElementById('generate-report').addEventListener('click', () => this.generateReport());
    }

    renderScenarioSelector() {
        const container = document.getElementById('scenario-selector');
        container.innerHTML = '';
        
        this.scenarios.forEach(scenario => {
            const button = document.createElement('button');
            button.className = `scenario-btn ${this.currentScenario === scenario.id ? 'active' : ''}`;
            button.textContent = scenario.name;
            button.dataset.id = scenario.id;
            button.addEventListener('click', () => this.selectScenario(scenario.id));
            container.appendChild(button);
        });
    }

    selectScenario(scenarioId) {
        this.currentScenario = scenarioId;
        document.querySelectorAll('.scenario-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.id === scenarioId);
        });
        this.calculate();
    }

    renderIndicatorAccordion() {
        const container = document.getElementById('indicators-accordion');
        container.innerHTML = '';

        const categories = {};
        this.indicators.forEach(ind => {
            if (!categories[ind.category_id]) {
                categories[ind.category_id] = {
                    name: ind.category,
                    indicators: []
                };
            }
            categories[ind.category_id].indicators.push(ind);
        });

        Object.entries(categories).forEach(([catId, category]) => {
            const accordionItem = document.createElement('div');
            accordionItem.className = 'accordion-item';
            
            const header = document.createElement('div');
            header.className = 'accordion-header';
            header.innerHTML = `<h3>${category.name}</h3><i class="fas fa-chevron-down"></i>`;
            header.addEventListener('click', () => this.toggleAccordion(header));
            
            const content = document.createElement('div');
            content.className = 'accordion-content';
            
            category.indicators.forEach(indicator => {
                const row = document.createElement('div');
                row.className = 'indicator-row';
                
                const info = document.createElement('div');
                info.className = 'indicator-info';
                info.innerHTML = `<label>${indicator.name}</label><span>${indicator.unit}</span>`;
                
                const value = document.createElement('div');
                value.className = 'indicator-value';
                
                const slider = document.createElement('input');
                slider.type = 'range';
                slider.min = indicator.min;
                slider.max = indicator.max;
                slider.step = (indicator.max - indicator.min) / 100;
                slider.value = (indicator.min + indicator.max) / 2;
                
                const input = document.createElement('input');
                input.type = 'number';
                input.min = indicator.min;
                input.max = indicator.max;
                input.value = slider.value;
                
                slider.addEventListener('input', (e) => {
                    input.value = e.target.value;
                    this.updateInputData(catId, indicator.id, parseFloat(e.target.value));
                });
                
                input.addEventListener('change', (e) => {
                    slider.value = e.target.value;
                    this.updateInputData(catId, indicator.id, parseFloat(e.target.value));
                });
                
                value.appendChild(slider);
                value.appendChild(input);
                
                row.appendChild(info);
                row.appendChild(value);
                content.appendChild(row);
                
                if (!this.inputData[catId]) this.inputData[catId] = {};
                this.inputData[catId][indicator.id] = parseFloat(slider.value);
            });
            
            accordionItem.appendChild(header);
            accordionItem.appendChild(content);
            container.appendChild(accordionItem);
            
            if (Object.keys(categories).indexOf(catId) === 0) {
                header.click();
            }
        });
    }

    toggleAccordion(header) {
        header.classList.toggle('active');
        const content = header.nextElementSibling;
        content.classList.toggle('active');
    }

    updateInputData(categoryId, indicatorId, value) {
        if (!this.inputData[categoryId]) {
            this.inputData[categoryId] = {};
        }
        this.inputData[categoryId][indicatorId] = value;
        this.calculate();
    }

    async calculate() {
        const response = await fetch('/api/calculate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                input_data: this.inputData,
                scenario_id: this.currentScenario,
                alpha: this.alpha
            })
        });
        
        const result = await response.json();
        this.updateUI(result);
    }

    updateUI(result) {
        this.updateScoreRing(result.final_score);
        this.updateScoreLevel(result.final_score);
        this.updateRadarChart(result.radar_data);
        this.updateWeightChart(result.weight_chart_data);
        this.updateHeatmapChart(result.heatmap_data);
        this.updateComparisonChart(result.comparison_data);
        this.updateSubScoresTable(result.sub_scores, result.weights.final_weights);
    }

    updateScoreRing(score) {
        const canvas = document.getElementById('score-ring');
        if (!canvas) return;
        
        const ctx = canvas.getContext('2d');
        const size = 160;
        const center = size / 2;
        const radius = 70;
        const lineWidth = 12;
        
        canvas.width = size;
        canvas.height = size;
        
        ctx.clearRect(0, 0, size, size);
        
        ctx.beginPath();
        ctx.arc(center, center, radius, 0, 2 * Math.PI);
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = lineWidth;
        ctx.stroke();
        
        const gradient = ctx.createLinearGradient(0, 0, size, size);
        gradient.addColorStop(0, '#00d4aa');
        gradient.addColorStop(1, '#667eea');
        
        ctx.beginPath();
        ctx.arc(center, center, radius, 0, (score / 100) * 2 * Math.PI);
        ctx.strokeStyle = gradient;
        ctx.lineWidth = lineWidth;
        ctx.lineCap = 'round';
        ctx.stroke();
        
        document.getElementById('final-score').textContent = score;
    }

    updateScoreLevel(score) {
        const levelEl = document.getElementById('score-level');
        let level, className;
        
        if (score >= 85) {
            level = '优秀';
            className = 'level-excellent';
        } else if (score >= 70) {
            level = '良好';
            className = 'level-good';
        } else if (score >= 50) {
            level = '中等';
            className = 'level-medium';
        } else {
            level = '较差';
            className = 'level-poor';
        }
        
        levelEl.textContent = level;
        levelEl.className = `score-level ${className}`;
    }

    initCharts() {
        this.charts.radar = echarts.init(document.getElementById('radar-chart'));
        this.charts.weight = echarts.init(document.getElementById('weight-chart'));
        this.charts.heatmap = echarts.init(document.getElementById('heatmap-chart'));
        this.charts.comparison = echarts.init(document.getElementById('comparison-chart'));

        window.addEventListener('resize', () => {
            Object.values(this.charts).forEach(chart => chart.resize());
        });
    }

    updateRadarChart(data) {
        const option = {
            backgroundColor: 'transparent',
            radar: {
                indicator: data.indicator,
                shape: 'polygon',
                splitNumber: 4,
                axisName: { color: '#94a3b8' },
                splitLine: { lineStyle: { color: '#334155' } },
                splitArea: { areaStyle: { color: ['rgba(0,212,170,0.02)', 'rgba(0,212,170,0.05)'] } },
                axisLine: { lineStyle: { color: '#334155' } }
            },
            series: [{
                type: 'radar',
                data: [{
                    value: data.series[0].value,
                    name: data.series[0].name,
                    areaStyle: { color: 'rgba(0,212,170,0.3)' },
                    lineStyle: { color: '#00d4aa', width: 2 },
                    itemStyle: { color: '#00d4aa' }
                }]
            }]
        };
        this.charts.radar.setOption(option);
    }

    updateWeightChart(data) {
        const option = {
            backgroundColor: 'transparent',
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            legend: {
                data: ['AHP权重', '敏感性权重', '综合权重'],
                textStyle: { color: '#94a3b8' },
                top: 0
            },
            grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
            xAxis: {
                type: 'category',
                data: data.categories,
                axisLabel: { color: '#94a3b8', rotate: 30 },
                axisLine: { lineStyle: { color: '#334155' } }
            },
            yAxis: {
                type: 'value',
                name: '权重(%)',
                nameTextStyle: { color: '#94a3b8' },
                axisLabel: { color: '#94a3b8' },
                axisLine: { lineStyle: { color: '#334155' } },
                splitLine: { lineStyle: { color: '#334155' } }
            },
            series: [
                { name: 'AHP权重', type: 'bar', data: data.ahp_weights, itemStyle: { color: '#667eea' } },
                { name: '敏感性权重', type: 'bar', data: data.entropy_weights, itemStyle: { color: '#f59e0b' } },
                { name: '综合权重', type: 'bar', data: data.final_weights, itemStyle: { color: '#00d4aa' } }
            ]
        };
        this.charts.weight.setOption(option);
    }

    updateHeatmapChart(data) {
        const categories = [...new Set(data.map(item => item.category))];
        const indicators = [...new Set(data.map(item => item.indicator))];
        
        const heatmapData = data.map(item => [
            indicators.indexOf(item.indicator),
            categories.indexOf(item.category),
            item.value
        ]);

        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                formatter: (params) => {
                    const item = data[params.dataIndex];
                    return `${item.category}<br/>${item.indicator}: ${item.value}`;
                }
            },
            grid: { left: '15%', right: '10%', top: '5%', bottom: '15%' },
            xAxis: {
                type: 'category',
                data: indicators,
                axisLabel: { color: '#94a3b8', rotate: 45 },
                axisLine: { lineStyle: { color: '#334155' } }
            },
            yAxis: {
                type: 'category',
                data: categories,
                axisLabel: { color: '#94a3b8' },
                axisLine: { lineStyle: { color: '#334155' } }
            },
            visualMap: {
                min: 0,
                max: 100,
                calculable: true,
                orient: 'horizontal',
                left: 'center',
                bottom: 0,
                textStyle: { color: '#94a3b8' },
                inRange: { color: ['#1e293b', '#00d4aa'] }
            },
            series: [{
                name: '指标值',
                type: 'heatmap',
                data: heatmapData,
                label: { show: false },
                emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0, 0, 0, 0.5)' } }
            }]
        };
        this.charts.heatmap.setOption(option);
    }

    updateComparisonChart(data) {
        const option = {
            backgroundColor: 'transparent',
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
            xAxis: {
                type: 'category',
                data: data.map(item => item.name),
                axisLabel: { color: '#94a3b8' },
                axisLine: { lineStyle: { color: '#334155' } }
            },
            yAxis: {
                type: 'value',
                name: '绿色评分',
                nameTextStyle: { color: '#94a3b8' },
                max: 100,
                axisLabel: { color: '#94a3b8' },
                axisLine: { lineStyle: { color: '#334155' } },
                splitLine: { lineStyle: { color: '#334155' } }
            },
            series: [{
                type: 'bar',
                data: data.map(item => ({
                    value: item.score,
                    itemStyle: {
                        color: item.is_current ? '#00d4aa' : '#334155',
                        borderRadius: [4, 4, 0, 0]
                    }
                }))
            }]
        };
        this.charts.comparison.setOption(option);
    }

    updateSubScoresTable(subScores, weights) {
        const tbody = document.querySelector('#sub-scores tbody');
        tbody.innerHTML = '';

        const categoryNames = {
            sample_collection: '样品采集与保存',
            reagents_solvents: '试剂与溶剂',
            energy_consumption: '能源消耗',
            waste_management: '废物管理',
            equipment: '仪器与设备',
            operation: '操作流程',
            data_analysis: '数据分析与验证',
            safety_benefit: '安全与效益'
        };

        Object.entries(subScores).forEach(([catId, score]) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${categoryNames[catId] || catId}</td>
                <td>${score.toFixed(2)}</td>
                <td>${(weights[catId] * 100).toFixed(1)}%</td>
                <td><span class="level-badge ${this.getLevelClass(score)}">${this.getLevelText(score)}</span></td>
            `;
            tbody.appendChild(row);
        });
    }

    getLevelClass(score) {
        if (score >= 85) return 'level-excellent';
        if (score >= 70) return 'level-good';
        if (score >= 50) return 'level-medium';
        return 'level-poor';
    }

    getLevelText(score) {
        if (score >= 85) return '优秀';
        if (score >= 70) return '良好';
        if (score >= 50) return '中等';
        return '较差';
    }

    exportExcel() {
        const table = document.getElementById('sub-scores');
        const wb = XLSX.utils.table_to_book(table, { sheet: '绿色度评分' });
        XLSX.writeFile(wb, '绿色度评价结果.xlsx');
    }

    exportPDF() {
        alert('PDF导出功能开发中...');
    }

    generateReport() {
        alert('报告生成功能开发中...');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    new IGAASApp();
});
