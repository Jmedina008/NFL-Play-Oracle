"""
NFL Analytics Dashboard API
Madden-style interface for defensive play calling with realistic analytics

Provides:
- Offensive play predictions with confidence levels
- 3 defensive counter-options with detailed analysis
- Player-specific recommendations with PFF-style metrics
- Real-time scenario updates
"""

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import sys
from pathlib import Path
import json
import random

# Add src directory to path
sys.path.append(str(Path(__file__).parent / 'src'))

try:
    from roster_based_player_recommendations import RosterBasedDefensiveRecommendations
    from advanced_player_metrics import AdvancedPlayerMetrics
    from nflfastr_analytics import NFLFastRAnalytics
except ImportError:
    print("Note: Full analytics modules not available, using mock data for demo")

app = Flask(__name__)
CORS(app)

class NFLDashboardAPI:
    def __init__(self):
        self.setup_analytics_systems()
        self.setup_nfl_teams()
        self.setup_mock_scenarios()
    
    def setup_analytics_systems(self):
        """Initialize our analytics systems including nflfastR"""
        try:
            # Initialize nflfastR analytics (primary data source)
            self.nflfastr = NFLFastRAnalytics()
            self.nflfastr.load_data([2022, 2023])  # Load recent seasons
            
            # Initialize other systems
            self.roster_system = RosterBasedDefensiveRecommendations()
            self.roster_system.load_roster_data(2023)
            self.metrics_system = AdvancedPlayerMetrics()
            self.metrics_system.load_advanced_metrics(2023)
            
            self.systems_loaded = True
            
            # Print data summary
            summary = self.nflfastr.get_data_summary()
            print(f"🏈 nflfastR Integration: {summary['data_source']}")
            if summary['total_plays'] > 0:
                print(f"   📊 {summary['total_plays']:,} plays loaded from {summary['seasons']}")
            
        except Exception as e:
            print(f"⚠️ Error initializing analytics: {str(e)}")
            print("   Using mock analytics for dashboard demo")
            self.nflfastr = None
            self.systems_loaded = False
    
    def setup_nfl_teams(self):
        """Setup NFL teams with colors and tendencies"""
        self.nfl_teams = {
            'KC': {'name': 'Kansas City Chiefs', 'primary': '#E31837', 'secondary': '#FFB81C', 
                   'offensive_style': 'pass_heavy', 'key_players': ['Patrick Mahomes', 'Travis Kelce', 'Tyreek Hill']},
            'BUF': {'name': 'Buffalo Bills', 'primary': '#00338D', 'secondary': '#C60C30',
                    'defensive_style': 'aggressive', 'key_players': ['Josh Allen', 'Stefon Diggs', 'Von Miller']},
            'BAL': {'name': 'Baltimore Ravens', 'primary': '#241773', 'secondary': '#000000',
                    'offensive_style': 'run_heavy', 'key_players': ['Lamar Jackson', 'Mark Andrews', 'Roquan Smith']},
            'MIA': {'name': 'Miami Dolphins', 'primary': '#008E97', 'secondary': '#FC4C02',
                    'offensive_style': 'speed', 'key_players': ['Tua Tagovailoa', 'Tyreek Hill', 'Jaylen Waddle']},
            'CIN': {'name': 'Cincinnati Bengals', 'primary': '#FB4F14', 'secondary': '#000000',
                    'offensive_style': 'vertical', 'key_players': ['Joe Burrow', 'Ja\'Marr Chase', 'Tee Higgins']},
            'GB': {'name': 'Green Bay Packers', 'primary': '#203731', 'secondary': '#FFB612',
                   'offensive_style': 'balanced', 'key_players': ['Aaron Rodgers', 'Davante Adams', 'Aaron Jones']},
            'TB': {'name': 'Tampa Bay Buccaneers', 'primary': '#D50A0A', 'secondary': '#FF7900',
                   'offensive_style': 'vertical', 'key_players': ['Tom Brady', 'Mike Evans', 'Chris Godwin']},
            'LAR': {'name': 'Los Angeles Rams', 'primary': '#003594', 'secondary': '#FFA300',
                    'offensive_style': 'spread', 'key_players': ['Matthew Stafford', 'Cooper Kupp', 'Aaron Donald']},
            'SF': {'name': 'San Francisco 49ers', 'primary': '#AA0000', 'secondary': '#B3995D',
                   'offensive_style': 'run_first', 'key_players': ['Jimmy Garoppolo', 'Deebo Samuel', 'Christian McCaffrey']},
            'DAL': {'name': 'Dallas Cowboys', 'primary': '#041E42', 'secondary': '#869397',
                    'offensive_style': 'balanced', 'key_players': ['Dak Prescott', 'CeeDee Lamb', 'Ezekiel Elliott']},
            'PHI': {'name': 'Philadelphia Eagles', 'primary': '#004C54', 'secondary': '#A5ACAF',
                    'offensive_style': 'run_heavy', 'key_players': ['Jalen Hurts', 'A.J. Brown', 'Miles Sanders']},
            'MIN': {'name': 'Minnesota Vikings', 'primary': '#4F2683', 'secondary': '#FFC62F',
                    'offensive_style': 'pass_heavy', 'key_players': ['Kirk Cousins', 'Justin Jefferson', 'Adam Thielen']},
            'LAC': {'name': 'Los Angeles Chargers', 'primary': '#0080C6', 'secondary': '#FFC20E',
                    'offensive_style': 'vertical', 'key_players': ['Justin Herbert', 'Keenan Allen', 'Derwin James']},
            'LV': {'name': 'Las Vegas Raiders', 'primary': '#000000', 'secondary': '#A5ACAF',
                   'offensive_style': 'vertical', 'key_players': ['Derek Carr', 'Davante Adams', 'Josh Jacobs']},
            'DEN': {'name': 'Denver Broncos', 'primary': '#FB4F14', 'secondary': '#002244',
                    'offensive_style': 'balanced', 'key_players': ['Russell Wilson', 'Courtland Sutton', 'Javonte Williams']},
            'TEN': {'name': 'Tennessee Titans', 'primary': '#0C2340', 'secondary': '#4B92DB',
                    'offensive_style': 'run_heavy', 'key_players': ['Ryan Tannehill', 'Derrick Henry', 'A.J. Brown']},
            'IND': {'name': 'Indianapolis Colts', 'primary': '#002C5F', 'secondary': '#A2AAAD',
                    'offensive_style': 'balanced', 'key_players': ['Anthony Richardson', 'Jonathan Taylor', 'Michael Pittman Jr.']},
            'HOU': {'name': 'Houston Texans', 'primary': '#03202F', 'secondary': '#A71930',
                    'offensive_style': 'balanced', 'key_players': ['C.J. Stroud', 'Tank Dell', 'Nico Collins']},
            'JAX': {'name': 'Jacksonville Jaguars', 'primary': '#101820', 'secondary': '#D7A22A',
                    'offensive_style': 'balanced', 'key_players': ['Trevor Lawrence', 'Christian Kirk', 'Travis Etienne']},
            'PIT': {'name': 'Pittsburgh Steelers', 'primary': '#FFB612', 'secondary': '#101820',
                    'defensive_style': 'physical', 'key_players': ['Kenny Pickett', 'Najee Harris', 'T.J. Watt']},
            'CLE': {'name': 'Cleveland Browns', 'primary': '#311D00', 'secondary': '#FF3C00',
                    'defensive_style': 'aggressive', 'key_players': ['Deshaun Watson', 'Nick Chubb', 'Myles Garrett']},
            'NYJ': {'name': 'New York Jets', 'primary': '#125740', 'secondary': '#000000',
                    'defensive_style': 'aggressive', 'key_players': ['Aaron Rodgers', 'Garrett Wilson', 'Quinnen Williams']},
            'NE': {'name': 'New England Patriots', 'primary': '#002244', 'secondary': '#C60C30',
                   'offensive_style': 'situational', 'key_players': ['Mac Jones', 'Hunter Henry', 'Matthew Judon']},
            'ATL': {'name': 'Atlanta Falcons', 'primary': '#A71930', 'secondary': '#000000',
                    'offensive_style': 'balanced', 'key_players': ['Desmond Ridder', 'Drake London', 'Kyle Pitts']},
            'NO': {'name': 'New Orleans Saints', 'primary': '#D3BC8D', 'secondary': '#101820',
                   'offensive_style': 'balanced', 'key_players': ['Derek Carr', 'Alvin Kamara', 'Michael Thomas']},
            'CAR': {'name': 'Carolina Panthers', 'primary': '#0085CA', 'secondary': '#101820',
                    'offensive_style': 'run_heavy', 'key_players': ['Bryce Young', 'DJ Moore', 'Christian McCaffrey']},
            'TB': {'name': 'Tampa Bay Buccaneers', 'primary': '#D50A0A', 'secondary': '#FF7900',
                   'offensive_style': 'vertical', 'key_players': ['Baker Mayfield', 'Mike Evans', 'Chris Godwin']},
            'SEA': {'name': 'Seattle Seahawks', 'primary': '#002244', 'secondary': '#69BE28',
                    'offensive_style': 'balanced', 'key_players': ['Geno Smith', 'DK Metcalf', 'Tyler Lockett']},
            'ARI': {'name': 'Arizona Cardinals', 'primary': '#97233F', 'secondary': '#000000',
                    'offensive_style': 'spread', 'key_players': ['Kyler Murray', 'DeAndre Hopkins', 'James Conner']},
            'CHI': {'name': 'Chicago Bears', 'primary': '#0B162A', 'secondary': '#C83803',
                    'defensive_style': 'physical', 'key_players': ['Justin Fields', 'DJ Moore', 'Khalil Mack']},
            'DET': {'name': 'Detroit Lions', 'primary': '#0076B6', 'secondary': '#B0B7BC',
                    'offensive_style': 'balanced', 'key_players': ['Jared Goff', 'Amon-Ra St. Brown', 'D\'Andre Swift']},
            'WAS': {'name': 'Washington Commanders', 'primary': '#5A1414', 'secondary': '#FFB612',
                    'offensive_style': 'balanced', 'key_players': ['Sam Howell', 'Terry McLaurin', 'Brian Robinson Jr.']},
            'NYG': {'name': 'New York Giants', 'primary': '#0B2265', 'secondary': '#A71930',
                    'offensive_style': 'balanced', 'key_players': ['Daniel Jones', 'Saquon Barkley', 'Darius Slayton']}
        }
    
    def setup_mock_scenarios(self):
        """Setup realistic NFL scenarios for demo"""
        self.scenarios = [
            {
                "id": 1,
                "situation": {
                    "quarter": 4,
                    "time_remaining": "2:47",
                    "down": 3,
                    "distance": 8,
                    "field_position": "KC 45",
                    "score": "BUF 24 - KC 21",
                    "weather": "Clear, 72°F"
                },
                "offensive_prediction": {
                    "primary_play": "Slant to Kelce",
                    "confidence": 82.4,
                    "formation": "11 Personnel (Spread)",
                    "target": "Travis Kelce",
                    "route": "5-yard slant",
                    "success_rate": 67.3,
                    "avg_yards": 8.4,
                    "reasoning": "3rd & medium, Kelce's hot route vs pressure, 73% success rate in this situation"
                }
            },
            {
                "id": 2,
                "situation": {
                    "quarter": 2,
                    "time_remaining": "5:42",
                    "down": 1,
                    "distance": 10,
                    "field_position": "BAL 22",
                    "score": "MIA 14 - BAL 10",
                    "weather": "Light rain, 45°F"
                },
                "offensive_prediction": {
                    "primary_play": "Power Run - Lamar Jackson",
                    "confidence": 78.9,
                    "formation": "21 Personnel (I-Formation)",
                    "target": "Lamar Jackson",
                    "route": "QB Power left",
                    "success_rate": 71.2,
                    "avg_yards": 5.8,
                    "reasoning": "Red zone, Lamar's 82% success rate on power runs inside 25, weather favors run"
                }
            }
        ]
    
    def get_defensive_options(self, scenario_id):
        """Generate 3 Madden-style defensive options"""
        if scenario_id == 1:  # KC vs BUF scenario
            return [
                {
                    "id": "robber_coverage",
                    "name": "🎯 ROBBER COVERAGE",
                    "formation": "Nickel (5-1-5)",
                    "key_player": "Matt Milano",
                    "description": "Milano jumps the slant route",
                    "success_rate": 65.2,
                    "risk_level": "Medium",
                    "personnel": {
                        "robber_lb": {"name": "Matt Milano", "grade": 88.2, "role": "Jump slant route"},
                        "nickel_cb": {"name": "Taron Johnson", "grade": 81.3, "role": "Press Kelce"},
                        "edge_rush": {"name": "Von Miller", "grade": 88.9, "role": "Contain rush"},
                        "cb1": {"name": "Tre'Davious White", "grade": 89.7, "role": "Eliminate Hill"}
                    },
                    "outcomes": {
                        "interception": 8.7,
                        "incompletion": 36.5,
                        "short_gain": 20.1,
                        "conversion": 34.7
                    },
                    "strengths": ["Milano elite vs slants", "High INT potential", "Proven in situation"],
                    "weaknesses": ["Leaves other receivers single", "Requires perfect timing"]
                },
                {
                    "id": "cover_2_man",
                    "name": "🛡️ COVER-2 MAN",
                    "formation": "Base Defense (4-3)",
                    "key_player": "Jordan Poyer",
                    "description": "Bracket Kelce, force other targets",
                    "success_rate": 58.9,
                    "risk_level": "Low",
                    "personnel": {
                        "safety": {"name": "Jordan Poyer", "grade": 83.4, "role": "Bracket Kelce high"},
                        "linebacker": {"name": "Tremaine Edmunds", "grade": 74.6, "role": "Bracket Kelce low"},
                        "cb1": {"name": "Tre'Davious White", "grade": 89.7, "role": "Man on Hill"},
                        "cb2": {"name": "Christian Benford", "grade": 72.1, "role": "Man coverage"}
                    },
                    "outcomes": {
                        "interception": 4.2,
                        "incompletion": 41.8,
                        "short_gain": 12.9,
                        "conversion": 41.1
                    },
                    "strengths": ["Safe coverage", "Kelce well covered", "No blown assignments"],
                    "weaknesses": ["Other receivers more open", "Less aggressive"]
                },
                {
                    "id": "all_out_blitz",
                    "name": "⚡ 6-MAN BLITZ",
                    "formation": "Blitz Package (6-1-4)",
                    "key_player": "Von Miller + Matt Milano",
                    "description": "Pressure Mahomes, force quick throw",
                    "success_rate": 49.3,
                    "risk_level": "High",
                    "personnel": {
                        "edge1": {"name": "Von Miller", "grade": 88.9, "role": "Speed rush"},
                        "edge2": {"name": "Leonard Floyd", "grade": 79.4, "role": "Power rush"},
                        "blitz_lb": {"name": "Matt Milano", "grade": 88.2, "role": "A-gap blitz"},
                        "cb1": {"name": "Tre'Davious White", "grade": 89.7, "role": "Press man on Hill"}
                    },
                    "outcomes": {
                        "sack": 18.7,
                        "pressure_incompletion": 15.4,
                        "quick_completion": 30.6,
                        "big_play_allowed": 35.3
                    },
                    "strengths": ["High sack potential", "Forces quick decision", "Disruptive"],
                    "weaknesses": ["High risk of big play", "Receivers in single coverage"]
                }
            ]
        
        elif scenario_id == 2:  # MIA vs BAL scenario
            return [
                {
                    "id": "goal_line_stand",
                    "name": "🛡️ GOAL LINE STAND",
                    "formation": "6-1-4 Heavy",
                    "key_player": "Roquan Smith",
                    "description": "Stack the box, stop Lamar",
                    "success_rate": 58.7,
                    "risk_level": "Medium",
                    "personnel": {
                        "lb1": {"name": "Roquan Smith", "grade": 89.4, "role": "A-gap spy"},
                        "lb2": {"name": "Patrick Queen", "grade": 76.8, "role": "B-gap fill"},
                        "dt": {"name": "Calais Campbell", "grade": 82.1, "role": "2-gap control"},
                        "ss": {"name": "Marcus Maye", "grade": 79.3, "role": "Robber coverage"}
                    },
                    "outcomes": {
                        "stuff": 24.7,
                        "short_gain": 34.0,
                        "conversion": 28.6,
                        "big_play": 12.7
                    },
                    "strengths": ["Stops inside runs", "Forces outside", "Lamar spy coverage"],
                    "weaknesses": ["Vulnerable to play action", "Light on pass coverage"]
                },
                {
                    "id": "cover_3_match",
                    "name": "🎯 COVER-3 MATCH",
                    "formation": "Nickel (4-2-5)",
                    "key_player": "Marcus Peters",
                    "description": "Bracket Andrews, force short throws",
                    "success_rate": 52.3,
                    "risk_level": "Low",
                    "personnel": {
                        "cb1": {"name": "Marcus Peters", "grade": 84.2, "role": "Deep third"},
                        "cb2": {"name": "Marlon Humphrey", "grade": 87.9, "role": "Man on Andrews"},
                        "fs": {"name": "Kyle Hamilton", "grade": 81.5, "role": "Deep center field"},
                        "ss": {"name": "Marcus Maye", "grade": 79.3, "role": "Underneath zone"}
                    },
                    "outcomes": {
                        "incompletion": 31.4,
                        "short_completion": 47.7,
                        "conversion": 14.2,
                        "interception": 6.7
                    },
                    "strengths": ["Safe coverage", "Forces checkdowns", "Good deep protection"],
                    "weaknesses": ["Allows short gains", "Less pass rush"]
                },
                {
                    "id": "all_out_pressure",
                    "name": "⚡ ALL-OUT PRESSURE",
                    "formation": "7-Man Rush",
                    "key_player": "Justin Houston + Odafe Oweh",
                    "description": "Maximum pressure on Lamar",
                    "success_rate": 44.8,
                    "risk_level": "High",
                    "personnel": {
                        "edge1": {"name": "Odafe Oweh", "grade": 78.6, "role": "Speed rush"},
                        "edge2": {"name": "Justin Houston", "grade": 75.2, "role": "Power rush"},
                        "lb_blitz": {"name": "Roquan Smith", "grade": 89.4, "role": "A-gap blitz"},
                        "db_blitz": {"name": "Kyle Hamilton", "grade": 81.5, "role": "Safety blitz"}
                    },
                    "outcomes": {
                        "sack": 22.1,
                        "pressure_scramble": 18.4,
                        "quick_throw": 22.7,
                        "big_play": 36.8
                    },
                    "strengths": ["High sack potential", "Forces quick decision", "Disrupts timing"],
                    "weaknesses": ["High risk of big play", "Man coverage everywhere"]
                }
            ]
        
        # Add more scenarios as needed
        return []
    
    def generate_dynamic_scenario(self, off_team, def_team, down, distance, field_pos, quarter, time, score_off, score_def):
        """Generate a realistic scenario based on input parameters"""
        off_info = self.nfl_teams.get(off_team, {})
        def_info = self.nfl_teams.get(def_team, {})
        
        # Generate realistic offensive prediction based on team style and situation
        prediction = self.generate_offensive_prediction(off_team, down, distance, field_pos)
        
        scenario = {
            "id": 999,  # Dynamic scenario ID
            "situation": {
                "quarter": quarter,
                "time_remaining": time,
                "down": down,
                "distance": distance,
                "field_position": field_pos,
                "score": f"{def_info.get('name', def_team)} {score_def} - {off_info.get('name', off_team)} {score_off}",
                "weather": "Clear, 72°F"
            },
            "offensive_prediction": prediction
        }
        
        return scenario
    
    def generate_offensive_prediction(self, team, down, distance, field_pos):
        """Generate realistic offensive play prediction using nflfastR data"""
        
        # Try to use real nflfastR data first
        if hasattr(self, 'nflfastr') and self.nflfastr is not None:
            prediction = self.nflfastr.predict_offensive_play(team, down, distance, field_pos)
            return prediction
        
        # Fallback to team tendency-based prediction
        team_info = self.nfl_teams.get(team, {})
        style = team_info.get('offensive_style', 'balanced')
        key_players = team_info.get('key_players', [])
        
        # Situational play calling logic
        if down == 1:
            if distance <= 3:
                plays = ["Power Run", "Inside Zone", "QB Sneak"]
                target = key_players[2] if len(key_players) > 2 else "RB"
                confidence = random.uniform(72, 85)
            else:
                if style == 'pass_heavy':
                    plays = ["Slant", "Quick Out", "Bubble Screen"]
                    target = key_players[1] if len(key_players) > 1 else "WR1"
                    confidence = random.uniform(68, 78)
                else:
                    plays = ["Outside Zone", "Draw", "Power Run"]
                    target = key_players[2] if len(key_players) > 2 else "RB"
                    confidence = random.uniform(65, 75)
        
        elif down == 2:
            if distance <= 5:
                plays = ["Inside Run", "Play Action", "Quick Slant"]
                target = key_players[1] if len(key_players) > 1 else "TE"
                confidence = random.uniform(70, 82)
            else:
                plays = ["Deep Comeback", "Dig Route", "Crossing Route"]
                target = key_players[1] if len(key_players) > 1 else "WR1"
                confidence = random.uniform(62, 74)
        
        elif down == 3:
            if distance <= 3:
                plays = ["QB Sneak", "Quick Slant", "Fade"]
                target = key_players[1] if len(key_players) > 1 else "WR1"
                confidence = random.uniform(75, 88)
            elif distance <= 7:
                plays = ["Out Route", "Comeback", "Slant"]
                target = key_players[1] if len(key_players) > 1 else "WR1"
                confidence = random.uniform(72, 85)
            else:
                plays = ["Deep Cross", "Go Route", "Comeback"]
                target = key_players[1] if len(key_players) > 1 else "WR1"
                confidence = random.uniform(65, 78)
        
        else:  # 4th down
            if distance <= 2:
                plays = ["QB Sneak", "Power Run"]
                target = key_players[0] if len(key_players) > 0 else "QB"
                confidence = random.uniform(68, 82)
            else:
                plays = ["Hail Mary", "Deep Cross", "Fade"]
                target = key_players[1] if len(key_players) > 1 else "WR1"
                confidence = random.uniform(35, 55)
        
        selected_play = random.choice(plays)
        
        return {
            "primary_play": f"{selected_play} to {target}",
            "confidence": round(confidence, 1),
            "formation": "11 Personnel (Spread)" if style == 'spread' else "12 Personnel (Pro)",
            "target": target,
            "route": selected_play,
            "success_rate": round(random.uniform(45, 85), 1),
            "avg_yards": round(random.uniform(4, 12), 1),
            "reasoning": f"{team} tendency: {style}, down/distance favors this call"
        }
    
    def get_defensive_options_for_teams(self, off_team, def_team, down, distance):
        """Generate team-specific defensive options enhanced with nflfastR data"""
        def_info = self.nfl_teams.get(def_team, {})
        def_style = def_info.get('defensive_style', 'balanced')
        key_players = def_info.get('key_players', [])
        
        # Get nflfastR defensive matchup analysis if available
        matchup_analysis = None
        win_prob_impact = None
        if hasattr(self, 'nflfastr') and self.nflfastr is not None:
            matchup_analysis = self.nflfastr.analyze_defensive_matchup(off_team, def_team, down, distance)
            # Calculate field position (simplified)
            field_pos = 50  # Assume midfield for now
            score_diff = 3   # Assume close game
            win_prob_impact = self.nflfastr.calculate_win_probability_impact(score_diff, down, distance, field_pos)
        
        # Generate 3 defensive options based on situation and team style
        options = []
        
        # Option 1: Conservative/Safe (enhanced with real data)
        safe_option = self.generate_safe_defense(def_team, down, distance, matchup_analysis)
        if win_prob_impact:
            safe_option['win_prob_impact'] = {
                'success': f"+{win_prob_impact['success_wp_delta']:.1%}",
                'failure': f"{win_prob_impact['failure_wp_delta']:.1%}"
            }
        options.append(safe_option)
        
        # Option 2: Balanced/Standard (enhanced with real data)
        balanced_option = self.generate_balanced_defense(def_team, down, distance, matchup_analysis)
        if win_prob_impact:
            balanced_option['win_prob_impact'] = {
                'success': f"+{win_prob_impact['success_wp_delta'] * 1.1:.1%}",  # Slightly higher impact
                'failure': f"{win_prob_impact['failure_wp_delta'] * 0.9:.1%}"     # Slightly less negative
            }
        options.append(balanced_option)
        
        # Option 3: Aggressive/Risky (enhanced with real data)
        aggressive_option = self.generate_aggressive_defense(def_team, down, distance, matchup_analysis)
        if win_prob_impact:
            aggressive_option['win_prob_impact'] = {
                'success': f"+{win_prob_impact['success_wp_delta'] * 1.5:.1%}",  # Higher reward
                'failure': f"{win_prob_impact['failure_wp_delta'] * 1.3:.1%}"     # Higher risk
            }
        options.append(aggressive_option)
        
        return options
    
    def generate_safe_defense(self, team, down, distance, matchup_analysis=None):
        """Generate safe defensive option enhanced with nflfastR data"""
        team_info = self.nfl_teams.get(team, {})
        key_players = team_info.get('key_players', [])
        
        # Use real defensive performance data if available
        if matchup_analysis and matchup_analysis['sample_size'] > 0:
            base_success_rate = matchup_analysis['defensive_success_rate'] + 5  # Conservative boost
            sack_rate = max(3, matchup_analysis['sack_rate'] * 0.7)  # Lower sack rate for safe defense
            turnover_rate = matchup_analysis['turnover_rate'] + 1    # Slightly higher turnover chance
        else:
            base_success_rate = round(random.uniform(55, 68), 1)
            sack_rate = round(random.uniform(3, 8), 1)
            turnover_rate = round(random.uniform(2, 6), 1)
        
        return {
            "id": "safe_coverage",
            "name": "🛡️ SAFE COVERAGE",
            "formation": "Base 4-3" if distance < 7 else "Nickel 4-2-5",
            "key_player": key_players[2] if len(key_players) > 2 else "LB1",
            "description": "Conservative coverage, limit big plays",
            "success_rate": min(75, base_success_rate),  # Cap at reasonable level
            "risk_level": "Low",
            "nflfastr_data": {
                "sample_size": matchup_analysis['sample_size'] if matchup_analysis else 0,
                "historical_performance": f"Based on {matchup_analysis['sample_size'] if matchup_analysis else 0} similar plays"
            },
            "personnel": {
                "lb": {"name": key_players[2] if len(key_players) > 2 else "LB1", "grade": round(random.uniform(75, 85), 1), "role": "Zone coverage"},
                "cb1": {"name": "CB1", "grade": round(random.uniform(70, 85), 1), "role": "Man coverage"},
                "s": {"name": "S1", "grade": round(random.uniform(72, 82), 1), "role": "Deep help"},
                "de": {"name": "DE1", "grade": round(random.uniform(68, 78), 1), "role": "Contain rush"}
            },
            "outcomes": {
                "incompletion": round(base_success_rate * 0.6, 1),
                "sack": sack_rate,
                "interception": turnover_rate,
                "short_completion": round((100 - base_success_rate) * 0.8, 1),
                "conversion": round((100 - base_success_rate) * 0.2, 1)
            },
            "strengths": ["Limits big plays", "Sound fundamentals", "Good deep coverage"],
            "weaknesses": ["Allows short gains", "Less pass rush", "Predictable"]
        }
    
    def generate_balanced_defense(self, team, down, distance, matchup_analysis=None):
        """Generate balanced defensive option enhanced with nflfastR data"""
        team_info = self.nfl_teams.get(team, {})
        key_players = team_info.get('key_players', [])
        
        # Use real defensive performance data if available
        if matchup_analysis and matchup_analysis['sample_size'] > 0:
            base_success_rate = matchup_analysis['defensive_success_rate']
            sack_rate = matchup_analysis['sack_rate'] * 1.2  # Moderate boost for balanced approach
            turnover_rate = matchup_analysis['turnover_rate']
        else:
            base_success_rate = round(random.uniform(58, 72), 1)
            sack_rate = round(random.uniform(8, 18), 1)
            turnover_rate = round(random.uniform(3, 8), 1)
        
        return {
            "id": "balanced_defense",
            "name": "⚖️ BALANCED PRESSURE",
            "formation": "Nickel 4-2-5" if distance > 5 else "Base 4-3",
            "key_player": key_players[1] if len(key_players) > 1 else "LB1",
            "description": "Good coverage with moderate pass rush",
            "success_rate": round(random.uniform(58, 72), 1),
            "risk_level": "Medium",
            "personnel": {
                "lb": {"name": key_players[1] if len(key_players) > 1 else "LB1", "grade": round(random.uniform(78, 88), 1), "role": "Coverage/Rush"},
                "cb1": {"name": "CB1", "grade": round(random.uniform(75, 88), 1), "role": "Press coverage"},
                "s": {"name": "S1", "grade": round(random.uniform(75, 85), 1), "role": "Robber coverage"},
                "de": {"name": "DE1", "grade": round(random.uniform(72, 85), 1), "role": "Speed rush"}
            },
            "outcomes": {
                "incompletion": round(random.uniform(28, 42), 1),
                "sack": round(random.uniform(8, 18), 1),
                "conversion": round(random.uniform(25, 38), 1),
                "big_play": round(random.uniform(8, 20), 1)
            },
            "strengths": ["Versatile coverage", "Good pass rush", "Solid fundamentals"],
            "weaknesses": ["Not elite in any area", "Moderate risk"]
        }
    
    def generate_aggressive_defense(self, team, down, distance, matchup_analysis=None):
        """Generate aggressive defensive option enhanced with nflfastR data"""
        team_info = self.nfl_teams.get(team, {})
        key_players = team_info.get('key_players', [])
        
        # Use real defensive performance data if available
        if matchup_analysis and matchup_analysis['sample_size'] > 0:
            # Aggressive defense: higher variance in outcomes
            base_success_rate = matchup_analysis['defensive_success_rate'] - 8  # Lower overall success
            sack_rate = matchup_analysis['sack_rate'] * 2.5  # Much higher sack rate
            turnover_rate = matchup_analysis['turnover_rate'] * 1.8  # Higher turnover chance
        else:
            base_success_rate = round(random.uniform(45, 62), 1)
            sack_rate = round(random.uniform(15, 28), 1)
            turnover_rate = round(random.uniform(4, 12), 1)
        
        return {
            "id": "aggressive_blitz",
            "name": "⚡ AGGRESSIVE BLITZ",
            "formation": "6-1-4 Blitz" if distance < 10 else "5-2-4 Pressure",
            "key_player": key_players[0] if len(key_players) > 0 else "EDGE1",
            "description": "Maximum pressure, high risk/reward",
            "success_rate": round(random.uniform(45, 62), 1),
            "risk_level": "High",
            "personnel": {
                "edge": {"name": key_players[0] if len(key_players) > 0 else "EDGE1", "grade": round(random.uniform(80, 92), 1), "role": "Speed rush"},
                "lb_blitz": {"name": "LB1", "grade": round(random.uniform(72, 85), 1), "role": "A-gap blitz"},
                "cb1": {"name": "CB1", "grade": round(random.uniform(70, 85), 1), "role": "Man coverage"},
                "s_blitz": {"name": "S1", "grade": round(random.uniform(68, 80), 1), "role": "Safety blitz"}
            },
            "outcomes": {
                "sack": round(random.uniform(15, 28), 1),
                "pressure_incompletion": round(random.uniform(12, 22), 1),
                "quick_throw": round(random.uniform(20, 35), 1),
                "big_play": round(random.uniform(25, 45), 1)
            },
            "strengths": ["High sack potential", "Forces quick decisions", "Game-changing"],
            "weaknesses": ["High risk of big plays", "Vulnerable in coverage", "All-or-nothing"]
        }

dashboard_api = NFLDashboardAPI()

@app.route('/')
def dashboard():
    """Serve the main dashboard page"""
    return render_template('nfl_dashboard.html')

@app.route('/api/scenario/<int:scenario_id>')
def get_scenario(scenario_id):
    """Get current NFL scenario data"""
    scenario = next((s for s in dashboard_api.scenarios if s['id'] == scenario_id), None)
    if not scenario:
        return jsonify({"error": "Scenario not found"}), 404
    
    defensive_options = dashboard_api.get_defensive_options(scenario_id)
    
    return jsonify({
        "scenario": scenario,
        "defensive_options": defensive_options,
        "timestamp": "2023-12-17T20:15:30Z"
    })

@app.route('/api/scenarios')
def get_all_scenarios():
    """Get all available scenarios"""
    return jsonify({
        "scenarios": [
            {
                "id": s["id"],
                "name": f"Q{s['situation']['quarter']} - {s['situation']['down']} & {s['situation']['distance']}",
                "teams": s["situation"]["score"],
                "situation": s["situation"]["down"],
                "distance": s["situation"]["distance"]
            }
            for s in dashboard_api.scenarios
        ]
    })

@app.route('/api/teams')
def get_teams():
    """Get all NFL teams"""
    return jsonify({
        "teams": dashboard_api.nfl_teams
    })

@app.route('/api/generate_scenario', methods=['POST'])
def generate_scenario():
    """Generate a custom scenario based on user input"""
    data = request.json
    
    offensive_team = data.get('offensive_team', 'KC')
    defensive_team = data.get('defensive_team', 'BUF')
    down = data.get('down', 3)
    distance = data.get('distance', 8)
    field_position = data.get('field_position', 'KC 45')
    quarter = data.get('quarter', 4)
    time_remaining = data.get('time_remaining', '2:47')
    score_offense = data.get('score_offense', 21)
    score_defense = data.get('score_defense', 24)
    
    # Generate dynamic scenario
    scenario = dashboard_api.generate_dynamic_scenario(
        offensive_team, defensive_team, down, distance, 
        field_position, quarter, time_remaining, score_offense, score_defense
    )
    
    defensive_options = dashboard_api.get_defensive_options_for_teams(
        offensive_team, defensive_team, down, distance
    )
    
    return jsonify({
        "scenario": scenario,
        "defensive_options": defensive_options,
        "timestamp": "2023-12-17T20:15:30Z"
    })

@app.route('/api/select_defense', methods=['POST'])
def select_defense():
    """Process defensive selection and return detailed analysis"""
    data = request.json
    scenario_id = data.get('scenario_id')
    defense_id = data.get('defense_id')
    
    scenario = next((s for s in dashboard_api.scenarios if s['id'] == scenario_id), None)
    defensive_options = dashboard_api.get_defensive_options(scenario_id)
    selected_defense = next((d for d in defensive_options if d['id'] == defense_id), None)
    
    if not scenario or not selected_defense:
        return jsonify({"error": "Invalid selection"}), 400
    
    # Simulate play result based on probabilities
    outcomes = selected_defense['outcomes']
    total_prob = sum(outcomes.values())
    
    # Normalize probabilities and select outcome
    rand_val = random.uniform(0, total_prob)
    cumulative = 0
    result_type = None
    
    for outcome, prob in outcomes.items():
        cumulative += prob
        if rand_val <= cumulative:
            result_type = outcome
            break
    
    result_descriptions = {
        "interception": "🎯 INTERCEPTION! Milano jumps the route perfectly!",
        "sack": "⚡ SACK! Miller gets to Mahomes in 2.8 seconds!",
        "incompletion": "🛡️ Incompletion - Great coverage forces bad throw",
        "pressure_incompletion": "⚡ Pressure forces errant throw - incomplete!",
        "short_gain": "Limited to 4 yards - 4th down coming up",
        "conversion": "😬 First down - Mahomes finds the open receiver",
        "quick_completion": "Quick throw beats the blitz - 6 yard gain",
        "big_play_allowed": "💥 Big play! 22-yard completion over the blitz"
    }
    
    return jsonify({
        "selection": selected_defense,
        "result": {
            "type": result_type,
            "description": result_descriptions.get(result_type, "Play completed"),
            "success": result_type in ["interception", "sack", "incompletion", "pressure_incompletion"]
        },
        "analysis": {
            "decision_quality": "Excellent" if selected_defense['success_rate'] > 60 else "Good" if selected_defense['success_rate'] > 50 else "Risky",
            "key_factors": selected_defense['strengths'][:2],
            "outcome_probability": outcomes.get(result_type, 0)
        }
    })

if __name__ == '__main__':
    print("🏈 Starting NFL Analytics Dashboard...")
    print("📊 Dashboard will be available at: http://localhost:5000")
    print("🎮 Madden-style interface with 3 defensive options per scenario")
    app.run(debug=True, host='0.0.0.0', port=5000)