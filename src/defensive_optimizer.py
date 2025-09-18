"""
Defensive Play Counter-Optimizer
Suggests optimal defensive calls based on predicted offensive plays

This is where it gets really interesting - the chess match between coordinators.
Takes offensive play predictions and finds the best defensive counters.
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import joblib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')

class DefensivePlayOptimizer:
    """
    Optimizes defensive play calls to counter predicted offensive plays
    
    This got complex quick because defense has so many variables:
    - Personnel packages (3-4, 4-3, nickel, dime)
    - Coverage schemes (man, zone, cover-2, cover-3)
    - Blitz packages (timing, personnel)
    - Individual matchups
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.models_path = self.base_path / 'models'
        self.models_path.mkdir(exist_ok=True)
        
        # Defensive play classifications
        self.defensive_packages = {
            'base_43': {'personnel': '4-3', 'type': 'base'},
            'base_34': {'personnel': '3-4', 'type': 'base'},
            'nickel': {'personnel': '4-2-5', 'type': 'pass_defense'},
            'dime': {'personnel': '4-1-6', 'type': 'pass_defense'},
            'goal_line': {'personnel': '6-2-3', 'type': 'run_defense'},
            'prevent': {'personnel': '2-3-6', 'type': 'prevent'}
        }
        
        self.coverage_schemes = [
            'cover_1', 'cover_2', 'cover_3', 'cover_4', 'cover_6',
            'man_coverage', 'zone_coverage', 'press_coverage'
        ]
        
        self.blitz_packages = [
            'none', 'lb_blitz', 'safety_blitz', 'corner_blitz', 
            'all_out_blitz', 'delayed_blitz'
        ]
        
        # Success rates for different matchups (this would be learned from data)
        self.matchup_matrix = self._initialize_matchup_matrix()
        
        # Stored models
        self.success_models = {}
    
    def _initialize_matchup_matrix(self) -> Dict:
        """
        Initialize expected success rates for offensive vs defensive play matchups
        
        In real implementation, this would be calculated from historical data
        For now, using football logic and some made-up but reasonable numbers
        """
        matrix = {}
        
        # Run defense matchups
        matrix['run_left'] = {
            'base_43': 0.45,      # Standard defense, decent against runs
            'nickel': 0.62,       # Vulnerable to runs (fewer LBs)
            'dime': 0.71,         # Very vulnerable to runs
            'goal_line': 0.28     # Great run defense
        }
        
        matrix['run_right'] = matrix['run_left'].copy()  # Similar for now
        
        matrix['run_middle'] = {
            'base_43': 0.42,
            'nickel': 0.58,
            'dime': 0.68,
            'goal_line': 0.25
        }
        
        # Pass defense matchups
        matrix['short_pass'] = {
            'base_43': 0.58,      # OK against short passes
            'nickel': 0.45,       # Better pass defense
            'dime': 0.38,         # Excellent pass defense
            'prevent': 0.49       # Gives up short stuff
        }
        
        matrix['medium_pass'] = {
            'base_43': 0.62,
            'nickel': 0.48,
            'dime': 0.41,
            'prevent': 0.52
        }
        
        matrix['deep_pass'] = {
            'base_43': 0.71,      # Vulnerable to deep passes
            'nickel': 0.58,
            'dime': 0.45,
            'prevent': 0.32       # Built to stop deep passes
        }
        
        matrix['screen'] = {
            'base_43': 0.55,
            'nickel': 0.48,       # Better pursuit
            'dime': 0.44,
            'goal_line': 0.65     # Slow to react
        }
        
        return matrix
    
    def optimize_defensive_call(self, offensive_probabilities: Dict, game_situation: Dict) -> Dict:
        """
        Find the optimal defensive call given predicted offensive play probabilities
        
        This is the main function - takes O predictions and returns D recommendations
        """
        print("🛡️ Optimizing defensive play call...")
        
        # Calculate expected value for each defensive option
        defensive_options = {}
        
        for def_package in self.defensive_packages:
            expected_success = 0.0
            
            # Calculate weighted expected success against all possible offensive plays
            for off_play, off_prob in offensive_probabilities.items():
                if off_play in self.matchup_matrix:
                    matchup_success = self.matchup_matrix[off_play].get(def_package, 0.5)
                    expected_success += off_prob * (1.0 - matchup_success)  # Defense wants low offensive success
            
            # Adjust for situational factors
            situational_modifier = self._get_situational_modifier(def_package, game_situation)
            adjusted_success = expected_success * situational_modifier
            
            defensive_options[def_package] = {
                'expected_success_rate': adjusted_success,
                'package_type': self.defensive_packages[def_package]['type'],
                'personnel': self.defensive_packages[def_package]['personnel'],
                'recommended_coverage': self._get_recommended_coverage(def_package, offensive_probabilities),
                'blitz_recommendation': self._get_blitz_recommendation(game_situation, offensive_probabilities)
            }
        
        # Sort by expected success
        sorted_options = dict(sorted(defensive_options.items(), 
                                   key=lambda x: x[1]['expected_success_rate'], 
                                   reverse=True))
        
        return sorted_options
    
    def _get_situational_modifier(self, def_package: str, situation: Dict) -> float:
        """
        Adjust defensive package effectiveness based on game situation
        
        Certain packages work better in certain situations
        """
        modifier = 1.0
        
        # Red zone adjustments
        if situation.get('is_red_zone', 0):
            if def_package == 'goal_line':
                modifier *= 1.2  # Goal line defense is better in red zone
            elif def_package in ['nickel', 'dime']:
                modifier *= 0.9  # Pass defenses less effective in tight space
        
        # Two-minute drill adjustments
        if situation.get('is_two_minute_drill', 0):
            if def_package in ['nickel', 'dime']:
                modifier *= 1.1  # Pass rush packages better in passing situations
            elif def_package == 'goal_line':
                modifier *= 0.8  # Run defenses less useful in hurry-up
        
        # Down and distance
        down_distance = situation.get('down_distance_cat', '')
        if 'third_long' in down_distance:
            if def_package in ['nickel', 'dime']:
                modifier *= 1.15  # Pass rush packages excel on obvious passing downs
        elif 'short' in down_distance:
            if def_package in ['base_43', 'goal_line']:
                modifier *= 1.1   # Run stopping packages better on short yardage
        
        # Score situation
        score_diff = situation.get('score_differential', 0)
        if score_diff < -7:  # Defense is losing
            if def_package in ['nickel', 'dime']:
                modifier *= 1.05  # More aggressive when behind
        elif score_diff > 7:  # Defense is winning
            if def_package == 'prevent':
                modifier *= 1.1   # Prevent defense when protecting lead
        
        return modifier
    
    def _get_recommended_coverage(self, def_package: str, off_probabilities: Dict) -> str:
        """Recommend coverage scheme based on package and offensive tendencies"""
        
        # Calculate pass vs run likelihood
        pass_plays = ['short_pass', 'medium_pass', 'deep_pass', 'screen']
        pass_probability = sum(off_probabilities.get(play, 0) for play in pass_plays)
        
        if def_package in ['nickel', 'dime']:
            if pass_probability > 0.7:
                return 'cover_2'  # Good against medium passes
            else:
                return 'man_coverage'  # More aggressive
        elif def_package in ['base_43', 'base_34']:
            if pass_probability > 0.6:
                return 'cover_3'  # Conservative pass coverage
            else:
                return 'cover_1'  # Balanced
        else:
            return 'zone_coverage'  # Safe default
    
    def _get_blitz_recommendation(self, situation: Dict, off_probabilities: Dict) -> str:
        """Recommend blitz package based on situation"""
        
        # Basic blitz logic
        down_distance = situation.get('down_distance_cat', '')
        score_diff = situation.get('score_differential', 0)
        
        # Third and long - good blitz situation
        if 'third_long' in down_distance:
            return 'lb_blitz'
        
        # Two-minute drill - pressure the QB
        if situation.get('is_two_minute_drill', 0) and score_diff <= 0:
            return 'safety_blitz'
        
        # Red zone - bring pressure
        if situation.get('is_red_zone', 0):
            pass_prob = sum(off_probabilities.get(play, 0) for play in ['short_pass', 'medium_pass'])
            if pass_prob > 0.6:
                return 'corner_blitz'
        
        return 'none'  # Conservative default
    
    def analyze_coordinator_tendencies(self, historical_data: pd.DataFrame) -> Dict:
        """
        Analyze defensive coordinator tendencies and preferences
        
        This would be really valuable but needs coordinator tracking data
        """
        print("🎯 Analyzing defensive coordinator tendencies...")
        
        # Placeholder analysis
        tendencies = {
            'blitz_frequency': {
                'third_long': 0.45,
                'red_zone': 0.32,
                'two_minute': 0.58
            },
            'coverage_preferences': {
                'cover_2': 0.28,
                'cover_3': 0.35,
                'man_coverage': 0.22,
                'cover_1': 0.15
            },
            'package_usage': {
                'base_43': 0.45,
                'nickel': 0.35,
                'dime': 0.15,
                'goal_line': 0.05
            }
        }
        
        print("   TODO: Connect to actual coordinator tracking data")
        return tendencies
    
    def get_matchup_analysis(self, off_play: str, def_play: str, situation: Dict) -> Dict:
        """
        Detailed analysis of specific offensive vs defensive matchup
        
        This is useful for understanding WHY certain plays work better
        """
        base_success = self.matchup_matrix.get(off_play, {}).get(def_play, 0.5)
        situational_modifier = self._get_situational_modifier(def_play, situation)
        adjusted_success = base_success * situational_modifier
        
        analysis = {
            'offensive_play': off_play,
            'defensive_play': def_play,
            'base_success_rate': base_success,
            'situational_modifier': situational_modifier,
            'adjusted_success_rate': adjusted_success,
            'advantage': 'offense' if adjusted_success > 0.55 else 'defense' if adjusted_success < 0.45 else 'neutral',
            'confidence': abs(adjusted_success - 0.5) * 2,  # How confident are we in this matchup
            'key_factors': self._identify_key_factors(off_play, def_play, situation)
        }
        
        return analysis
    
    def _identify_key_factors(self, off_play: str, def_play: str, situation: Dict) -> List[str]:
        """Identify key factors that affect this specific matchup"""
        factors = []
        
        if situation.get('is_red_zone', 0):
            factors.append("Red zone - limited field space")
        
        if situation.get('is_two_minute_drill', 0):
            factors.append("Two-minute drill - urgency factor")
        
        if 'run' in off_play and def_play in ['nickel', 'dime']:
            factors.append("Run vs pass defense - mismatch opportunity")
        
        if 'deep_pass' in off_play and def_play == 'prevent':
            factors.append("Prevent defense designed to stop deep passes")
        
        if situation.get('down_distance_cat') == 'third_long' and def_play in ['nickel', 'dime']:
            factors.append("Pass rush package on obvious passing down")
        
        return factors

def main():
    """Test the defensive optimizer"""
    print("🛡️ NFL Defensive Play Optimizer")
    print("=" * 50)
    
    optimizer = DefensivePlayOptimizer()
    
    # Example offensive play probabilities (from play predictor)
    off_probabilities = {
        'medium_pass': 0.452,
        'short_pass': 0.287,
        'screen': 0.153,
        'run_middle': 0.108
    }
    
    # Example game situation
    situation = {
        'down': 3,
        'ydstogo': 7,
        'is_red_zone': 0,
        'is_two_minute_drill': 0,
        'down_distance_cat': 'third_medium',
        'score_differential': -3
    }
    
    print("🎯 Example scenario:")
    print("   Situation: 3rd & 7, trailing by 3")
    print("   Predicted offensive plays:")
    for play, prob in off_probabilities.items():
        print(f"     {play}: {prob:.1%}")
    
    # Get defensive recommendations
    recommendations = optimizer.optimize_defensive_call(off_probabilities, situation)
    
    print("\n🛡️ Defensive recommendations:")
    for i, (def_play, details) in enumerate(list(recommendations.items())[:3], 1):
        print(f"   {i}. {def_play.replace('_', ' ').title()}")
        print(f"      Success Rate: {details['expected_success_rate']:.1%}")
        print(f"      Personnel: {details['personnel']}")
        print(f"      Coverage: {details['recommended_coverage']}")
        print(f"      Blitz: {details['blitz_recommendation']}")
        print()
    
    # Detailed matchup analysis
    print("📊 Detailed matchup analysis:")
    analysis = optimizer.get_matchup_analysis('medium_pass', 'nickel', situation)
    print(f"   Medium pass vs Nickel defense:")
    print(f"   Offensive success rate: {analysis['adjusted_success_rate']:.1%}")
    print(f"   Advantage: {analysis['advantage']}")
    print(f"   Key factors: {', '.join(analysis['key_factors'])}")
    
    print("\n✅ Defensive optimizer ready!")

if __name__ == "__main__":
    main()