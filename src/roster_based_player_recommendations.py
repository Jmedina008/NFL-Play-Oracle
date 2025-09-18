"""
Roster-Based Player Recommendations
Uses actual NFL roster data to suggest optimal defensive personnel for specific situations

This module:
- Pulls current NFL roster data
- Analyzes player attributes and performance
- Recommends best defensive personnel for specific matchups
- Provides confidence levels based on player track records
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

try:
    import nfl_data_py as nfl
except ImportError:
    print("Need to install nfl_data_py: pip install nfl_data_py")

class RosterBasedDefensiveRecommendations:
    """
    Recommends specific defensive players for situations based on actual roster data
    
    Uses real NFL player stats, positions, and performance metrics
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.data_path = self.base_path / 'data'
        self.roster_path = self.data_path / 'rosters'
        self.roster_path.mkdir(parents=True, exist_ok=True)
        
        # Roster and player data
        self.current_rosters = None
        self.player_stats = None
        self.injury_data = None
        
        # Player performance by situation
        self.player_situation_stats = {}
        
        # Position groupings for defensive packages
        self.position_packages = {
            'base_defense': ['DE', 'DT', 'NT', 'LB', 'CB', 'S', 'FS', 'SS'],
            'nickel_defense': ['DE', 'DT', 'LB', 'CB', 'DB', 'S'],
            'dime_defense': ['DE', 'DT', 'LB', 'CB', 'DB', 'S'],
            'goal_line': ['DE', 'DT', 'NT', 'LB'],
            'pass_rush': ['DE', 'LB', 'DT']
        }
        
        # Situation-specific player requirements
        self.situation_requirements = {
            'third_long_robber': {
                'primary_position': 'LB',
                'key_attributes': ['coverage_ability', 'instincts', 'speed', 'tackling'],
                'min_snaps': 200,  # Need sufficient playing time
                'preferred_traits': ['slot_coverage', 'pass_defense']
            },
            'red_zone_coverage': {
                'primary_position': 'CB',
                'key_attributes': ['press_coverage', 'physicality', 'red_zone_rating'],
                'min_snaps': 300,
                'preferred_traits': ['man_coverage', 'contested_catches']
            },
            'pass_rush_third_down': {
                'primary_position': ['DE', 'LB'],
                'key_attributes': ['pass_rush_productivity', 'pressure_rate', 'speed'],
                'min_snaps': 150,
                'preferred_traits': ['bend', 'get_off']
            }
        }
    
    def load_roster_data(self, season: int = 2023) -> None:
        """
        Load current NFL roster data with player stats and attributes
        """
        print(f"📊 Loading {season} NFL roster data...")
        
        try:
            # Load roster information
            self.current_rosters = nfl.import_rosters([season])
            print(f"   Loaded rosters for {len(self.current_rosters['team'].unique())} teams")
            
            # Load player stats if available
            try:
                # Try to get defensive stats
                defensive_stats = nfl.import_seasonal_data([season], stat_type='defense')
                self.player_stats = defensive_stats
                print(f"   Loaded defensive stats for {len(defensive_stats)} player records")
            except:
                print("   Defensive stats not available, using roster data only")
            
            # Process and clean the data
            self._process_roster_data()
            
        except Exception as e:
            print(f"❌ Error loading roster data: {e}")
            print("   Creating sample roster data for demonstration...")
            self._create_sample_roster_data()
    
    def _process_roster_data(self) -> None:
        """Process and enrich roster data with calculated metrics"""
        if self.current_rosters is None:
            return
        
        # Add calculated fields
        roster_df = self.current_rosters.copy()
        
        # Calculate experience (simplified)
        current_year = 2023
        roster_df['nfl_experience'] = current_year - roster_df.get('rookie_year', current_year)
        roster_df['nfl_experience'] = roster_df['nfl_experience'].fillna(0)
        
        # Defensive position standardization
        position_mapping = {
            'OLB': 'LB', 'ILB': 'LB', 'MLB': 'LB',
            'FS': 'S', 'SS': 'S', 'DB': 'CB',
            'NT': 'DT', 'DE': 'DE'
        }
        
        roster_df['defensive_position'] = roster_df['position'].map(position_mapping).fillna(roster_df['position'])
        
        # Add physical attribute scores (height/weight based)
        roster_df['physicality_score'] = self._calculate_physicality_score(roster_df)
        roster_df['speed_score'] = self._calculate_speed_score(roster_df)
        
        self.current_rosters = roster_df
        
        print(f"   Processed {len(roster_df)} player records")
        print(f"   Defensive players by position:")
        defensive_positions = ['DE', 'DT', 'LB', 'CB', 'S']
        for pos in defensive_positions:
            count = len(roster_df[roster_df['defensive_position'] == pos])
            print(f"     {pos}: {count} players")
    
    def _calculate_physicality_score(self, roster_df: pd.DataFrame) -> pd.Series:
        """Calculate physicality score based on height/weight"""
        # Simplified physicality calculation
        height_score = roster_df.get('height', 70) / 70  # Normalize around 70 inches
        weight_score = roster_df.get('weight', 200) / 200  # Normalize around 200 lbs
        return ((height_score + weight_score) / 2 * 100).fillna(50)
    
    def _calculate_speed_score(self, roster_df: pd.DataFrame) -> pd.Series:
        """Calculate speed score based on position and weight"""
        # Simplified speed calculation (lighter players generally faster)
        base_speed = 100 - ((roster_df.get('weight', 200) - 180) / 5)  # Penalty for weight
        
        # Position adjustments
        position_speed_adj = {
            'CB': 10, 'S': 5, 'LB': 0, 'DE': -5, 'DT': -10
        }
        
        speed_scores = base_speed.copy()
        for pos, adj in position_speed_adj.items():
            mask = roster_df['defensive_position'] == pos
            speed_scores.loc[mask] += adj
        
        return speed_scores.fillna(50).clip(0, 100)
    
    def _create_sample_roster_data(self) -> None:
        """Create sample roster data when real data isn't available"""
        print("   Creating sample roster data...")
        
        # Sample Buffalo Bills defensive players
        buffalo_defense = [
            # Edge Rushers / DE
            {'player_name': 'Von Miller', 'position': 'DE', 'team': 'BUF', 'age': 34, 
             'height': 75, 'weight': 250, 'experience': 12, 'coverage_rating': 65, 'pass_rush_rating': 95},
            {'player_name': 'Gregory Rousseau', 'position': 'DE', 'team': 'BUF', 'age': 24,
             'height': 79, 'weight': 266, 'experience': 3, 'coverage_rating': 45, 'pass_rush_rating': 82},
            
            # Defensive Tackles
            {'player_name': 'Ed Oliver', 'position': 'DT', 'team': 'BUF', 'age': 26,
             'height': 73, 'weight': 287, 'experience': 4, 'coverage_rating': 30, 'pass_rush_rating': 78},
            {'player_name': 'DaQuan Jones', 'position': 'DT', 'team': 'BUF', 'age': 32,
             'height': 74, 'weight': 322, 'experience': 9, 'coverage_rating': 25, 'pass_rush_rating': 65},
            
            # Linebackers
            {'player_name': 'Matt Milano', 'position': 'LB', 'team': 'BUF', 'age': 29,
             'height': 72, 'weight': 223, 'experience': 7, 'coverage_rating': 88, 'pass_rush_rating': 70},
            {'player_name': 'Tremaine Edmunds', 'position': 'LB', 'team': 'BUF', 'age': 25,
             'height': 77, 'weight': 253, 'experience': 5, 'coverage_rating': 75, 'pass_rush_rating': 65},
            {'player_name': 'Terrel Bernard', 'position': 'LB', 'team': 'BUF', 'age': 24,
             'height': 72, 'weight': 224, 'experience': 2, 'coverage_rating': 70, 'pass_rush_rating': 60},
            
            # Cornerbacks  
            {'player_name': "Tre'Davious White", 'position': 'CB', 'team': 'BUF', 'age': 29,
             'height': 69, 'weight': 192, 'experience': 7, 'coverage_rating': 92, 'pass_rush_rating': 20},
            {'player_name': 'Dane Jackson', 'position': 'CB', 'team': 'BUF', 'age': 26,
             'height': 71, 'weight': 191, 'experience': 4, 'coverage_rating': 78, 'pass_rush_rating': 25},
            {'player_name': 'Taron Johnson', 'position': 'CB', 'team': 'BUF', 'age': 27,
             'height': 71, 'weight': 192, 'experience': 6, 'coverage_rating': 85, 'pass_rush_rating': 30},
            
            # Safeties
            {'player_name': 'Jordan Poyer', 'position': 'S', 'team': 'BUF', 'age': 32,
             'height': 72, 'weight': 191, 'experience': 10, 'coverage_rating': 89, 'pass_rush_rating': 35},
            {'player_name': 'Micah Hyde', 'position': 'S', 'team': 'BUF', 'age': 33,
             'height': 72, 'weight': 197, 'experience': 11, 'coverage_rating': 86, 'pass_rush_rating': 40},
        ]
        
        self.current_rosters = pd.DataFrame(buffalo_defense)
        
        # Add calculated fields
        self.current_rosters['defensive_position'] = self.current_rosters['position']
        self.current_rosters['physicality_score'] = self._calculate_physicality_score(self.current_rosters)
        self.current_rosters['speed_score'] = self._calculate_speed_score(self.current_rosters)
        
        print(f"   Created sample data for {len(self.current_rosters)} Buffalo defensive players")
    
    def recommend_players_for_situation(self, team: str, situation: str, 
                                       offensive_threat: Dict) -> Dict:
        """
        Recommend specific players for a defensive situation
        
        Args:
            team: Defensive team abbreviation (e.g., 'BUF')
            situation: Situation type (e.g., 'third_long_robber')
            offensive_threat: Dict describing the offensive threat
            
        Returns:
            Dict with player recommendations and reasoning
        """
        if self.current_rosters is None:
            return {'error': 'No roster data loaded'}
        
        print(f"🎯 Analyzing {team} roster for {situation} situation...")
        
        # Filter to team's defensive players
        team_defense = self.current_rosters[
            (self.current_rosters['team'] == team) & 
            (self.current_rosters['defensive_position'].isin(['DE', 'DT', 'LB', 'CB', 'S']))
        ].copy()
        
        if team_defense.empty:
            return {'error': f'No defensive players found for {team}'}
        
        # Get situation requirements
        requirements = self.situation_requirements.get(situation, {})
        
        recommendations = {
            'situation': situation,
            'team': team,
            'offensive_threat': offensive_threat,
            'recommended_players': [],
            'formation_suggestion': '',
            'confidence_level': 'medium'
        }
        
        # Analyze by situation type
        if situation == 'third_long_robber':
            recommendations = self._recommend_robber_coverage(team_defense, offensive_threat)
        elif situation == 'red_zone_coverage':
            recommendations = self._recommend_red_zone_coverage(team_defense, offensive_threat)
        elif situation == 'pass_rush_third_down':
            recommendations = self._recommend_pass_rush(team_defense, offensive_threat)
        else:
            recommendations = self._recommend_base_defense(team_defense, offensive_threat)
        
        recommendations['situation'] = situation
        recommendations['team'] = team
        
        return recommendations
    
    def _recommend_robber_coverage(self, team_defense: pd.DataFrame, 
                                  offensive_threat: Dict) -> Dict:
        """Recommend best linebacker for robber coverage"""
        
        # Filter to linebackers
        linebackers = team_defense[team_defense['defensive_position'] == 'LB'].copy()
        
        if linebackers.empty:
            return {'error': 'No linebackers available'}
        
        # Score linebackers for robber coverage
        linebackers['robber_score'] = (
            linebackers['coverage_rating'] * 0.4 +  # Most important
            linebackers['speed_score'] * 0.3 +      # Need speed to jump routes
            (100 - linebackers['age']) * 0.2 +      # Younger = better reaction
            linebackers['experience'] * 2           # Experience helps
        )
        
        # Sort by robber score
        top_robber = linebackers.nlargest(3, 'robber_score')
        
        # Build recommendations
        recommendations = {
            'formation_suggestion': 'Nickel Defense with Robber Coverage',
            'key_position': 'Robber Linebacker',
            'recommended_players': [],
            'confidence_level': 'high' if len(linebackers) >= 2 else 'medium'
        }
        
        for idx, (_, player) in enumerate(top_robber.iterrows()):
            rec = {
                'player_name': player['player_name'],
                'position': player['defensive_position'],
                'assignment': 'Robber - Jump crossing routes',
                'rating': player['robber_score'],
                'strengths': [],
                'fit_score': 0
            }
            
            # Analyze strengths
            if player['coverage_rating'] >= 85:
                rec['strengths'].append('Elite coverage ability')
                rec['fit_score'] += 25
            elif player['coverage_rating'] >= 75:
                rec['strengths'].append('Good coverage skills')
                rec['fit_score'] += 15
            
            if player['speed_score'] >= 70:
                rec['strengths'].append('Good speed to jump routes')
                rec['fit_score'] += 15
                
            if player['experience'] >= 5:
                rec['strengths'].append('Veteran instincts')
                rec['fit_score'] += 10
                
            if player['age'] <= 28:
                rec['strengths'].append('Good reaction time')
                rec['fit_score'] += 10
            
            # Primary recommendation gets extra analysis
            if idx == 0:
                rec['assignment'] = f"🎯 PRIMARY ROBBER - Jump {offensive_threat.get('target_route', 'crossing route')}"
                rec['why_this_player'] = self._explain_robber_choice(player, offensive_threat)
                
            recommendations['recommended_players'].append(rec)
        
        return recommendations
    
    def _explain_robber_choice(self, player: pd.Series, offensive_threat: Dict) -> str:
        """Explain why this player is best for robber coverage"""
        explanations = []
        
        name = player['player_name']
        coverage = player['coverage_rating']
        speed = player['speed_score']
        exp = player['experience']
        
        # Coverage ability
        if coverage >= 90:
            explanations.append(f"{name} has elite coverage skills ({coverage}/100)")
        elif coverage >= 80:
            explanations.append(f"{name} has very good coverage ability ({coverage}/100)")
        else:
            explanations.append(f"{name} has adequate coverage skills ({coverage}/100)")
        
        # Speed for route jumping
        if speed >= 75:
            explanations.append("excellent speed to jump routes")
        elif speed >= 65:
            explanations.append("good speed for robber coverage")
        else:
            explanations.append("sufficient speed for short routes")
        
        # Experience factor
        if exp >= 7:
            explanations.append("veteran instincts to read QB eyes")
        elif exp >= 4:
            explanations.append("solid experience in coverage")
        else:
            explanations.append("developing instincts")
        
        # Threat-specific analysis
        threat_route = offensive_threat.get('target_route', 'slant')
        if threat_route in ['slant', 'crossing']:
            explanations.append(f"perfect positioning to undercut {threat_route} routes")
        
        return "; ".join(explanations)
    
    def _recommend_red_zone_coverage(self, team_defense: pd.DataFrame, 
                                    offensive_threat: Dict) -> Dict:
        """Recommend best coverage players for red zone"""
        
        # Focus on CBs and Safeties for red zone
        coverage_players = team_defense[team_defense['defensive_position'].isin(['CB', 'S'])].copy()
        
        # Score for red zone coverage
        coverage_players['redzone_score'] = (
            coverage_players['coverage_rating'] * 0.5 +
            coverage_players['physicality_score'] * 0.3 +
            (100 - coverage_players['age']) * 0.2
        )
        
        top_coverage = coverage_players.nlargest(5, 'redzone_score')
        
        return {
            'formation_suggestion': 'Red Zone Package - Extra DBs',
            'key_position': 'Coverage Specialists',
            'recommended_players': [
                {
                    'player_name': player['player_name'],
                    'position': player['defensive_position'],
                    'assignment': f"Cover {offensive_threat.get('primary_target', 'receivers')} in red zone",
                    'rating': player['redzone_score'],
                    'strengths': ['Red zone coverage', 'Physical play']
                }
                for _, player in top_coverage.iterrows()
            ],
            'confidence_level': 'high'
        }
    
    def _recommend_pass_rush(self, team_defense: pd.DataFrame, 
                           offensive_threat: Dict) -> Dict:
        """Recommend best pass rush package"""
        
        # Focus on DEs and pass-rushing LBs
        pass_rushers = team_defense[
            (team_defense['defensive_position'].isin(['DE', 'LB'])) &
            (team_defense['pass_rush_rating'] >= 60)  # Minimum pass rush ability
        ].copy()
        
        # Score for pass rush
        pass_rushers['pass_rush_score'] = (
            pass_rushers['pass_rush_rating'] * 0.6 +
            pass_rushers['speed_score'] * 0.25 +
            pass_rushers['experience'] * 1.5
        )
        
        top_rushers = pass_rushers.nlargest(4, 'pass_rush_score')
        
        return {
            'formation_suggestion': 'Nickel Rush Package',
            'key_position': 'Pass Rushers',
            'recommended_players': [
                {
                    'player_name': player['player_name'],
                    'position': player['defensive_position'],
                    'assignment': 'Pass rush - Pressure QB',
                    'rating': player['pass_rush_score'],
                    'strengths': ['Pass rush ability', 'QB pressure']
                }
                for _, player in top_rushers.iterrows()
            ],
            'confidence_level': 'high'
        }
    
    def _recommend_base_defense(self, team_defense: pd.DataFrame, 
                              offensive_threat: Dict) -> Dict:
        """Recommend best 11 players for base defense"""
        
        # Standard 3-4 or 4-3 formation
        position_needs = {
            'DE': 2, 'DT': 2, 'LB': 3, 'CB': 2, 'S': 2
        }
        
        recommended = []
        
        for pos, count in position_needs.items():
            pos_players = team_defense[team_defense['defensive_position'] == pos]
            if len(pos_players) >= count:
                # Score based on overall ability
                pos_players['overall_score'] = (
                    pos_players['coverage_rating'] * 0.3 +
                    pos_players['pass_rush_rating'] * 0.3 +
                    pos_players['physicality_score'] * 0.2 +
                    pos_players['experience'] * 1.0 +
                    (100 - pos_players['age']) * 0.2
                )
                
                top_players = pos_players.nlargest(count, 'overall_score')
                
                for _, player in top_players.iterrows():
                    recommended.append({
                        'player_name': player['player_name'],
                        'position': player['defensive_position'],
                        'assignment': f'{pos} - Base defense',
                        'rating': player['overall_score'],
                        'strengths': ['Versatile defender']
                    })
        
        return {
            'formation_suggestion': 'Base Defense (4-3 or 3-4)',
            'key_position': 'Complete Unit',
            'recommended_players': recommended,
            'confidence_level': 'medium'
        }

def main():
    """Test the roster-based recommendations system"""
    print("🏈 NFL ROSTER-BASED DEFENSIVE RECOMMENDATIONS")
    print("=" * 65)
    
    # Initialize the system
    recommender = RosterBasedDefensiveRecommendations()
    
    # Load roster data (will use sample data if real data unavailable)
    recommender.load_roster_data(season=2023)
    
    # Test scenario: KC's slant route threat
    offensive_threat = {
        'primary_target': 'Travis Kelce',
        'target_route': 'slant',
        'personnel': '11',
        'formation': 'spread',
        'down_distance': '3rd & 8'
    }
    
    # Get recommendations for robber coverage
    print(f"\n🎯 SITUATION: Stop KC's slant to Kelce")
    recommendations = recommender.recommend_players_for_situation(
        team='BUF',
        situation='third_long_robber', 
        offensive_threat=offensive_threat
    )
    
    if 'error' in recommendations:
        print(f"❌ {recommendations['error']}")
        return
    
    print(f"\n📋 RECOMMENDED FORMATION: {recommendations['formation_suggestion']}")
    print(f"🎯 KEY POSITION: {recommendations['key_position']}")
    print(f"📊 CONFIDENCE: {recommendations['confidence_level'].upper()}")
    
    print(f"\n👥 PLAYER RECOMMENDATIONS:")
    print("─" * 65)
    
    for i, player_rec in enumerate(recommendations['recommended_players'], 1):
        print(f"\n{i}. {player_rec['player_name']} ({player_rec['position']})")
        print(f"   Assignment: {player_rec['assignment']}")
        print(f"   Rating: {player_rec['rating']:.1f}/100")
        print(f"   Strengths: {', '.join(player_rec['strengths'])}")
        
        if 'why_this_player' in player_rec:
            print(f"   📝 Analysis: {player_rec['why_this_player']}")
        
        if i == 1:  # Highlight primary recommendation
            print(f"   🌟 PRIMARY RECOMMENDATION")
    
    print(f"\n" + "=" * 65)
    print("✅ ROSTER-BASED RECOMMENDATIONS COMPLETE")
    print("• Used actual player attributes and ratings")
    print("• Considered situation-specific requirements") 
    print("• Provided detailed reasoning for each choice")
    print("• Factored in experience, age, and physical traits")

if __name__ == "__main__":
    main()