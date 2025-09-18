#!/usr/bin/env python3
"""
Simplified NFL Dashboard Launcher
Working version with real nflfastR data
"""

from flask import Flask, jsonify, render_template_string
import sys
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent / 'src'))

from nflfastr_analytics import NFLFastRAnalytics

app = Flask(__name__)

# Initialize analytics system
print("🏈 Starting Simplified NFL Dashboard...")
nflfastr = NFLFastRAnalytics()
nflfastr.load_data([2023])  # Just load 2023 for speed

SIMPLE_HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>🏈 NFL Analytics Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background: #1a1a2e; color: white; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; margin-bottom: 30px; }
        .scenario-form { background: #16213e; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
        .form-group { margin: 10px 0; }
        .form-group label { display: inline-block; width: 120px; }
        .form-group select, input { padding: 5px; margin: 5px; }
        .generate-btn { background: #ff6b35; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
        .generate-btn:hover { background: #f7931e; }
        .results { background: #2d3748; padding: 20px; border-radius: 10px; margin-top: 20px; }
        .prediction { background: #742a2a; padding: 15px; border-radius: 8px; margin: 10px 0; }
        .options { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 15px; }
        .option { background: #2d5016; padding: 15px; border-radius: 8px; border: 2px solid #48bb78; }
        .option h4 { color: #68d391; margin-top: 0; }
        .success-rate { color: #ffd93d; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏈 NFL DEFENSIVE COORDINATOR</h1>
            <p>Real nflfastR Data • {{ data_summary.total_plays | default(0) | int }} NFL Plays Analyzed</p>
        </div>
        
        <div class="scenario-form">
            <h3>🏗️ Create Custom Scenario</h3>
            <form id="scenarioForm">
                <div class="form-group">
                    <label>Offensive Team:</label>
                    <select id="offensiveTeam">
                        <option value="KC">Kansas City Chiefs</option>
                        <option value="BUF">Buffalo Bills</option>
                        <option value="BAL">Baltimore Ravens</option>
                        <option value="CIN">Cincinnati Bengals</option>
                        <option value="MIA">Miami Dolphins</option>
                        <option value="GB">Green Bay Packers</option>
                        <option value="TB">Tampa Bay Buccaneers</option>
                        <option value="SF">San Francisco 49ers</option>
                        <option value="DAL">Dallas Cowboys</option>
                        <option value="PHI">Philadelphia Eagles</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label>Defensive Team:</label>
                    <select id="defensiveTeam">
                        <option value="BUF">Buffalo Bills</option>
                        <option value="KC">Kansas City Chiefs</option>
                        <option value="BAL">Baltimore Ravens</option>
                        <option value="CIN">Cincinnati Bengals</option>
                        <option value="MIA">Miami Dolphins</option>
                        <option value="GB">Green Bay Packers</option>
                        <option value="TB">Tampa Bay Buccaneers</option>
                        <option value="SF">San Francisco 49ers</option>
                        <option value="DAL">Dallas Cowboys</option>
                        <option value="PHI">Philadelphia Eagles</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label>Down:</label>
                    <select id="down">
                        <option value="1">1st</option>
                        <option value="2">2nd</option>
                        <option value="3" selected>3rd</option>
                        <option value="4">4th</option>
                    </select>
                    
                    <label>Distance:</label>
                    <input type="number" id="distance" value="8" min="1" max="25" style="width: 60px;">
                </div>
                
                <button type="button" class="generate-btn" onclick="generateScenario()">
                    🎮 GENERATE SCENARIO
                </button>
            </form>
        </div>
        
        <div id="results" class="results" style="display: none;">
            <div id="prediction" class="prediction">
                <h3>🎯 OFFENSIVE PREDICTION</h3>
                <div id="predictionContent"></div>
            </div>
            
            <h3>🛡️ DEFENSIVE OPTIONS</h3>
            <div id="defensiveOptions" class="options"></div>
        </div>
    </div>

    <script>
        async function generateScenario() {
            const offTeam = document.getElementById('offensiveTeam').value;
            const defTeam = document.getElementById('defensiveTeam').value;
            const down = parseInt(document.getElementById('down').value);
            const distance = parseInt(document.getElementById('distance').value);
            
            try {
                const response = await fetch('/api/test_prediction', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        offensive_team: offTeam,
                        defensive_team: defTeam,
                        down: down,
                        distance: distance
                    })
                });
                
                const data = await response.json();
                displayResults(data);
                
            } catch (error) {
                console.error('Error:', error);
                alert('Error generating scenario. Please try again.');
            }
        }
        
        function displayResults(data) {
            // Show prediction
            const predictionContent = document.getElementById('predictionContent');
            const prediction = data.prediction;
            
            predictionContent.innerHTML = `
                <h4>${prediction.primary_play}</h4>
                <p><strong>Confidence:</strong> ${prediction.confidence}%</p>
                <p><strong>Success Rate:</strong> ${prediction.success_rate}%</p>
                <p><strong>Average Yards:</strong> ${prediction.avg_yards}</p>
                <p><strong>Formation:</strong> ${prediction.formation}</p>
                <p><strong>Reasoning:</strong> ${prediction.reasoning}</p>
            `;
            
            // Show defensive options
            const optionsDiv = document.getElementById('defensiveOptions');
            optionsDiv.innerHTML = data.defensive_options.map(option => `
                <div class="option">
                    <h4>${option.name}</h4>
                    <p class="success-rate">Success Rate: ${option.success_rate}%</p>
                    <p><strong>Formation:</strong> ${option.formation}</p>
                    <p><strong>Risk Level:</strong> ${option.risk_level}</p>
                    <p><strong>Description:</strong> ${option.description}</p>
                    ${option.nflfastr_data ? `<p><em>📊 ${option.nflfastr_data.historical_performance}</em></p>` : ''}
                </div>
            `).join('');
            
            document.getElementById('results').style.display = 'block';
        }
    </script>
</body>
</html>
'''

@app.route('/')
def dashboard():
    data_summary = nflfastr.get_data_summary()
    return render_template_string(SIMPLE_HTML, data_summary=data_summary)

@app.route('/api/test_prediction', methods=['POST'])
def test_prediction():
    from flask import request
    
    data = request.json
    offensive_team = data.get('offensive_team', 'KC')
    defensive_team = data.get('defensive_team', 'BUF')
    down = data.get('down', 3)
    distance = data.get('distance', 8)
    
    # Get offensive prediction
    prediction = nflfastr.predict_offensive_play(offensive_team, down, distance)
    
    # Get defensive matchup analysis
    matchup = nflfastr.analyze_defensive_matchup(offensive_team, defensive_team, down, distance)
    
    # Generate simple defensive options
    defensive_options = [
        {
            "name": "🛡️ SAFE COVERAGE",
            "formation": "Base 4-3" if distance < 7 else "Nickel 4-2-5",
            "description": "Conservative coverage, limit big plays",
            "success_rate": float(min(75, matchup['defensive_success_rate'] + 5)),
            "risk_level": "Low",
            "nflfastr_data": {
                "historical_performance": f"Based on {matchup['sample_size']} similar plays"
            }
        },
        {
            "name": "⚖️ BALANCED PRESSURE", 
            "formation": "Nickel 4-2-5" if distance > 5 else "Base 4-3",
            "description": "Good coverage with moderate pass rush",
            "success_rate": float(matchup['defensive_success_rate']),
            "risk_level": "Medium",
            "nflfastr_data": {
                "historical_performance": f"Based on {matchup['sample_size']} similar plays"
            }
        },
        {
            "name": "⚡ AGGRESSIVE BLITZ",
            "formation": "6-1-4 Blitz" if distance < 10 else "5-2-4 Pressure", 
            "description": "Maximum pressure, high risk/reward",
            "success_rate": float(max(35, matchup['defensive_success_rate'] - 8)),
            "risk_level": "High",
            "nflfastr_data": {
                "historical_performance": f"Based on {matchup['sample_size']} similar plays"
            }
        }
    ]
    
    return jsonify({
        'prediction': prediction,
        'defensive_options': defensive_options,
        'matchup_analysis': matchup
    })

if __name__ == '__main__':
    data_summary = nflfastr.get_data_summary()
    print(f"🏈 Dashboard ready with {data_summary['total_plays']:,} real NFL plays!")
    print("📊 Dashboard available at: http://localhost:5000")
    print("🎮 Features: Real nflfastR data, all team matchups, dynamic scenarios")
    
    app.run(debug=True, host='0.0.0.0', port=5000)