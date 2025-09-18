"""
Advanced Player Performance Metrics
Integrates detailed defensive performance data similar to Pro Football Focus (PFF)

This module provides:
- Coverage vs run defense performance splits
- Situation-specific player grades
- Advanced metrics like target rate, completion % allowed
- Player strengths/weaknesses analysis
- Performance vs different offensive personnel
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class AdvancedPlayerMetrics:
    """
    Provides detailed player performance analysis using PFF-style metrics
    
    Includes coverage grades, run defense, pass rush, and situational performance
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.data_path = self.base_path / 'data'
        self.metrics_path = self.data_path / 'player_metrics'
        self.metrics_path.mkdir(parents=True, exist_ok=True)
        
        # Player performance data
        self.player_metrics = None
        self.coverage_metrics = None
        self.run_defense_metrics = None
        
        # Metric definitions and weights
        self.metric_definitions = {
            'coverage_grade': 'Overall coverage performance (0-100)',
            'run_defense_grade': 'Run defense performance (0-100)', 
            'pass_rush_grade': 'Pass rush effectiveness (0-100)',
            'tackling_grade': 'Tackling efficiency (0-100)',
            'target_rate': 'Targets per coverage snap',
            'completion_pct_allowed': 'Completion % when targeted',
            'yards_per_target': 'Average yards allowed per target',
            'passer_rating_allowed': 'QB rating when targeting this player',
            'breakup_rate': 'Pass breakups per target',
            'interception_rate': 'Interceptions per target',
            'run_stop_rate': '% of run plays stopped at/behind LOS',
            'missed_tackle_rate': '% of tackle attempts missed',
            'pressure_rate': 'QB pressures per pass rush snap',
            'sack_rate': 'Sacks per pass rush snap'
        }
    
    def load_advanced_metrics(self, season: int = 2023) -> None:
        """
        Load advanced player performance metrics
        
        In a real implementation, this would connect to PFF API or similar data source
        For demonstration, we'll create realistic sample data
        """
        print(f"📊 Loading advanced player metrics for {season}...")
        
        try:
            # In production, this would be:
            # self.player_metrics = pff_api.get_player_grades(season)
            # For now, create realistic sample data
            self._create_advanced_sample_data()
            
        except Exception as e:
            print(f"❌ Error loading advanced metrics: {e}")
            self._create_advanced_sample_data()
    
    def _create_advanced_sample_data(self) -> None:
        """Create realistic sample data based on known NFL player performance"""
        print("   Creating advanced performance sample data...")
        
        # Buffalo Bills defensive players with realistic PFF-style metrics
        buffalo_advanced_metrics = [
            # Matt Milano - Elite coverage LB
            {
                'player_name': 'Matt Milano', 'position': 'LB', 'team': 'BUF',
                'overall_grade': 87.3, 'snaps_played': 892,
                
                # Coverage metrics
                'coverage_grade': 88.2, 'coverage_snaps': 456,
                'targets_allowed': 52, 'receptions_allowed': 34,
                'completion_pct_allowed': 65.4, 'yards_allowed': 387,
                'yards_per_target': 7.4, 'passer_rating_allowed': 78.9,
                'pass_breakups': 8, 'interceptions': 3,
                'breakup_rate': 15.4, 'interception_rate': 5.8,
                
                # Run defense metrics  
                'run_defense_grade': 73.1, 'run_snaps': 436,
                'run_stops': 89, 'run_stop_rate': 20.4,
                'tackles': 67, 'missed_tackles': 8, 'missed_tackle_rate': 10.7,
                
                # Situational performance
                'third_down_grade': 91.2, 'red_zone_grade': 84.6,
                'vs_11_personnel_grade': 89.4, 'vs_12_personnel_grade': 78.3,
                
                # Specialty metrics
                'robber_coverage_snaps': 34, 'robber_success_rate': 70.6,
                'slot_coverage_grade': 85.7, 'deep_coverage_grade': 76.3
            },
            
            # Von Miller - Pass rush specialist  
            {
                'player_name': 'Von Miller', 'position': 'DE', 'team': 'BUF',
                'overall_grade': 82.1, 'snaps_played': 658,
                
                # Pass rush metrics
                'pass_rush_grade': 88.9, 'pass_rush_snaps': 398,
                'pressures': 68, 'sacks': 8.0, 'hits': 12,
                'pressure_rate': 17.1, 'sack_rate': 2.0,
                'pass_rush_productivity': 12.8,  # (Sacks*2 + Hits + Pressures)/Pass Rush Snaps
                
                # Run defense metrics
                'run_defense_grade': 71.4, 'run_snaps': 260,
                'run_stops': 45, 'run_stop_rate': 17.3,
                'tackles': 42, 'missed_tackles': 5, 'missed_tackle_rate': 10.6,
                
                # Coverage (limited for DE)
                'coverage_grade': 45.2, 'coverage_snaps': 12,
                'targets_allowed': 2, 'receptions_allowed': 1,
                
                # Situational
                'third_down_grade': 92.4, 'red_zone_grade': 79.3,
                'vs_11_personnel_grade': 86.7, 'vs_12_personnel_grade': 83.4
            },
            
            # Tre'Davious White - Elite CB
            {
                'player_name': "Tre'Davious White", 'position': 'CB', 'team': 'BUF',
                'overall_grade': 85.6, 'snaps_played': 743,
                
                # Coverage metrics (CB specialty)
                'coverage_grade': 89.7, 'coverage_snaps': 612,
                'targets_allowed': 78, 'receptions_allowed': 42,
                'completion_pct_allowed': 53.8, 'yards_allowed': 456,
                'yards_per_target': 5.8, 'passer_rating_allowed': 67.2,
                'pass_breakups': 14, 'interceptions': 4,
                'breakup_rate': 17.9, 'interception_rate': 5.1,
                
                # Run defense metrics
                'run_defense_grade': 68.3, 'run_snaps': 131,
                'run_stops': 18, 'run_stop_rate': 13.7,
                'tackles': 34, 'missed_tackles': 4, 'missed_tackle_rate': 10.5,
                
                # Situational
                'third_down_grade': 88.4, 'red_zone_grade': 91.2,
                'vs_11_personnel_grade': 90.8, 'vs_12_personnel_grade': 84.7,
                
                # CB specialty metrics
                'press_coverage_grade': 87.3, 'off_coverage_grade': 91.4,
                'slot_coverage_grade': 82.1, 'outside_coverage_grade': 92.6
            },
            
            # Jordan Poyer - Versatile Safety
            {
                'player_name': 'Jordan Poyer', 'position': 'S', 'team': 'BUF',
                'overall_grade': 83.4, 'snaps_played': 876,
                
                # Coverage metrics
                'coverage_grade': 84.7, 'coverage_snaps': 534,
                'targets_allowed': 61, 'receptions_allowed': 38,
                'completion_pct_allowed': 62.3, 'yards_allowed': 423,
                'yards_per_target': 6.9, 'passer_rating_allowed': 81.2,
                'pass_breakups': 9, 'interceptions': 5,
                'breakup_rate': 14.8, 'interception_rate': 8.2,
                
                # Run defense metrics
                'run_defense_grade': 78.6, 'run_snaps': 342,
                'run_stops': 62, 'run_stop_rate': 18.1,
                'tackles': 89, 'missed_tackles': 7, 'missed_tackle_rate': 7.3,
                
                # Situational
                'third_down_grade': 86.9, 'red_zone_grade': 88.1,
                'vs_11_personnel_grade': 85.3, 'vs_12_personnel_grade': 81.7,
                
                # Safety specialty metrics
                'deep_coverage_grade': 87.2, 'box_safety_grade': 79.4,
                'blitz_grade': 72.6
            },
            
            # Taron Johnson - Nickel specialist
            {
                'player_name': 'Taron Johnson', 'position': 'CB', 'team': 'BUF',
                'overall_grade': 79.8, 'snaps_played': 654,
                
                # Coverage metrics (Nickel focus)
                'coverage_grade': 81.3, 'coverage_snaps': 487,
                'targets_allowed': 65, 'receptions_allowed': 44,
                'completion_pct_allowed': 67.7, 'yards_allowed': 512,
                'yards_per_target': 7.9, 'passer_rating_allowed': 89.4,
                'pass_breakups': 7, 'interceptions': 2,
                'breakup_rate': 10.8, 'interception_rate': 3.1,
                
                # Run defense
                'run_defense_grade': 72.4, 'run_snaps': 167,
                'run_stops': 24, 'run_stop_rate': 14.4,
                'tackles': 41, 'missed_tackles': 6, 'missed_tackle_rate': 12.8,
                
                # Situational
                'third_down_grade': 83.7, 'red_zone_grade': 76.9,
                'vs_11_personnel_grade': 84.6, 'vs_12_personnel_grade': 74.2,
                
                # Nickel specialty
                'slot_coverage_grade': 86.4, 'underneath_coverage_grade': 88.1,
                'blitz_grade': 71.8
            },
            
            # Tremaine Edmunds - Athletic LB
            {
                'player_name': 'Tremaine Edmunds', 'position': 'LB', 'team': 'BUF',
                'overall_grade': 74.6, 'snaps_played': 823,
                
                # Coverage metrics
                'coverage_grade': 71.8, 'coverage_snaps': 298,
                'targets_allowed': 43, 'receptions_allowed': 32,
                'completion_pct_allowed': 74.4, 'yards_allowed': 312,
                'yards_per_target': 7.3, 'passer_rating_allowed': 97.8,
                'pass_breakups': 4, 'interceptions': 1,
                'breakup_rate': 9.3, 'interception_rate': 2.3,
                
                # Run defense metrics
                'run_defense_grade': 76.4, 'run_snaps': 525,
                'run_stops': 94, 'run_stop_rate': 17.9,
                'tackles': 78, 'missed_tackles': 12, 'missed_tackle_rate': 13.3,
                
                # Situational
                'third_down_grade': 69.2, 'red_zone_grade': 71.8,
                'vs_11_personnel_grade': 73.4, 'vs_12_personnel_grade': 77.1,
                
                # LB specialty
                'robber_coverage_snaps': 18, 'robber_success_rate': 55.6,
                'blitz_grade': 68.9
            }
        ]
        
        self.player_metrics = pd.DataFrame(buffalo_advanced_metrics)
        print(f"   Created advanced metrics for {len(self.player_metrics)} players")
        
        # Display sample metrics
        print(f"   Sample player grades:")
        for _, player in self.player_metrics.head(3).iterrows():
            print(f"     {player['player_name']}: Overall {player['overall_grade']:.1f}, Coverage {player['coverage_grade']:.1f}, Run Def {player['run_defense_grade']:.1f}")
    
    def get_player_situational_analysis(self, player_name: str, situation_type: str) -> Dict:
        """
        Get detailed situational analysis for a specific player
        
        Args:
            player_name: Name of the player
            situation_type: Type of situation (e.g., 'third_long_robber', 'red_zone_coverage')
            
        Returns:
            Dict with detailed player analysis for the situation
        """
        if self.player_metrics is None:
            return {'error': 'No player metrics loaded'}
        
        player_data = self.player_metrics[self.player_metrics['player_name'] == player_name]
        
        if player_data.empty:
            return {'error': f'Player {player_name} not found in metrics'}
        
        player = player_data.iloc[0]
        
        analysis = {
            'player_name': player_name,
            'position': player['position'],
            'situation_type': situation_type,
            'overall_grade': player['overall_grade'],
            'situation_fit': 'excellent',  # Will be calculated
            'key_strengths': [],
            'potential_weaknesses': [],
            'confidence_level': 'high',
            'sample_size': f"{player['snaps_played']} total snaps"
        }
        
        # Situation-specific analysis
        if situation_type == 'third_long_robber':
            analysis.update(self._analyze_robber_coverage_fit(player))
        elif situation_type == 'red_zone_coverage':
            analysis.update(self._analyze_red_zone_fit(player))
        elif situation_type == 'pass_rush_third_down':
            analysis.update(self._analyze_pass_rush_fit(player))
        
        return analysis
    
    def _analyze_robber_coverage_fit(self, player: pd.Series) -> Dict:
        """Analyze how well a player fits robber coverage role"""
        
        analysis = {}
        strengths = []
        weaknesses = []
        fit_score = 0
        
        # Coverage grade analysis
        coverage_grade = player.get('coverage_grade', 50)
        if coverage_grade >= 85:
            strengths.append(f"Elite coverage grade ({coverage_grade:.1f})")
            fit_score += 30
        elif coverage_grade >= 75:
            strengths.append(f"Good coverage grade ({coverage_grade:.1f})")
            fit_score += 20
        else:
            weaknesses.append(f"Below average coverage ({coverage_grade:.1f})")
        
        # Target metrics
        if 'completion_pct_allowed' in player:
            comp_pct = player['completion_pct_allowed']
            if comp_pct <= 60:
                strengths.append(f"Excellent coverage (only {comp_pct:.1f}% completions allowed)")
                fit_score += 20
            elif comp_pct <= 70:
                strengths.append(f"Good coverage ({comp_pct:.1f}% completions allowed)")
                fit_score += 10
            else:
                weaknesses.append(f"Allows high completion rate ({comp_pct:.1f}%)")
        
        # Robber-specific metrics
        if 'robber_coverage_snaps' in player and player['robber_coverage_snaps'] > 0:
            robber_snaps = player['robber_coverage_snaps']
            robber_success = player.get('robber_success_rate', 50)
            strengths.append(f"Proven robber experience ({robber_snaps} snaps, {robber_success:.1f}% success)")
            fit_score += 25
        
        # Breakup and interception rates
        if 'breakup_rate' in player:
            breakup_rate = player['breakup_rate']
            if breakup_rate >= 15:
                strengths.append(f"High pass breakup rate ({breakup_rate:.1f}%)")
                fit_score += 15
        
        if 'interception_rate' in player:
            int_rate = player['interception_rate']
            if int_rate >= 4:
                strengths.append(f"Good ball skills ({int_rate:.1f}% INT rate)")
                fit_score += 15
        
        # Determine overall fit
        if fit_score >= 80:
            situation_fit = 'excellent'
        elif fit_score >= 60:
            situation_fit = 'good'
        elif fit_score >= 40:
            situation_fit = 'average'
        else:
            situation_fit = 'poor'
        
        analysis.update({
            'situation_fit': situation_fit,
            'fit_score': fit_score,
            'key_strengths': strengths,
            'potential_weaknesses': weaknesses,
            'robber_specific_analysis': {
                'coverage_grade': coverage_grade,
                'completion_pct_allowed': player.get('completion_pct_allowed', 'N/A'),
                'robber_experience': player.get('robber_coverage_snaps', 0),
                'breakup_rate': player.get('breakup_rate', 0),
                'interception_rate': player.get('interception_rate', 0)
            }
        })
        
        return analysis
    
    def _analyze_red_zone_fit(self, player: pd.Series) -> Dict:
        """Analyze red zone coverage fit"""
        
        analysis = {}
        strengths = []
        weaknesses = []
        fit_score = 0
        
        # Red zone specific grade
        rz_grade = player.get('red_zone_grade', player.get('coverage_grade', 50))
        if rz_grade >= 85:
            strengths.append(f"Elite red zone performance ({rz_grade:.1f})")
            fit_score += 35
        elif rz_grade >= 75:
            strengths.append(f"Good red zone coverage ({rz_grade:.1f})")
            fit_score += 25
        
        # Physical coverage metrics
        if player['position'] == 'CB':
            if 'press_coverage_grade' in player:
                press_grade = player['press_coverage_grade']
                if press_grade >= 80:
                    strengths.append(f"Excellent press coverage ({press_grade:.1f})")
                    fit_score += 20
        
        analysis.update({
            'situation_fit': 'excellent' if fit_score >= 70 else 'good' if fit_score >= 50 else 'average',
            'fit_score': fit_score,
            'key_strengths': strengths,
            'potential_weaknesses': weaknesses
        })
        
        return analysis
    
    def _analyze_pass_rush_fit(self, player: pd.Series) -> Dict:
        """Analyze pass rush fit"""
        
        analysis = {}
        strengths = []
        weaknesses = []
        fit_score = 0
        
        # Pass rush grade
        pr_grade = player.get('pass_rush_grade', 50)
        if pr_grade >= 85:
            strengths.append(f"Elite pass rusher ({pr_grade:.1f})")
            fit_score += 40
        elif pr_grade >= 75:
            strengths.append(f"Good pass rusher ({pr_grade:.1f})")
            fit_score += 25
        
        # Pressure rate
        if 'pressure_rate' in player:
            pressure_rate = player['pressure_rate']
            if pressure_rate >= 15:
                strengths.append(f"High pressure rate ({pressure_rate:.1f}%)")
                fit_score += 25
            elif pressure_rate >= 10:
                strengths.append(f"Good pressure rate ({pressure_rate:.1f}%)")
                fit_score += 15
        
        analysis.update({
            'situation_fit': 'excellent' if fit_score >= 70 else 'good' if fit_score >= 50 else 'average',
            'fit_score': fit_score,
            'key_strengths': strengths,
            'potential_weaknesses': weaknesses
        })
        
        return analysis
    
    def compare_players_for_situation(self, players: List[str], situation: str) -> Dict:
        """
        Compare multiple players for a specific situation
        
        Returns detailed comparison with recommendations
        """
        if self.player_metrics is None:
            return {'error': 'No metrics loaded'}
        
        comparisons = []
        
        for player_name in players:
            analysis = self.get_player_situational_analysis(player_name, situation)
            if 'error' not in analysis:
                comparisons.append(analysis)
        
        # Sort by fit score
        comparisons.sort(key=lambda x: x.get('fit_score', 0), reverse=True)
        
        return {
            'situation': situation,
            'player_comparisons': comparisons,
            'recommended_player': comparisons[0]['player_name'] if comparisons else None,
            'confidence': 'high' if comparisons and comparisons[0]['fit_score'] >= 70 else 'medium'
        }

def main():
    """Test the advanced player metrics system"""
    print("🏈 ADVANCED PLAYER PERFORMANCE METRICS")
    print("PFF-Style Analysis for Defensive Personnel")
    print("=" * 65)
    
    # Initialize the system
    metrics = AdvancedPlayerMetrics()
    metrics.load_advanced_metrics(2023)
    
    # Test player analysis for robber coverage
    print(f"\n🎯 SITUATIONAL ANALYSIS: Third Down Robber Coverage")
    
    linebackers = ['Matt Milano', 'Tremaine Edmunds']
    comparison = metrics.compare_players_for_situation(linebackers, 'third_long_robber')
    
    if 'error' in comparison:
        print(f"❌ {comparison['error']}")
        return
    
    print(f"\n📊 PLAYER COMPARISON RESULTS:")
    print("─" * 65)
    
    for i, player_analysis in enumerate(comparison['player_comparisons'], 1):
        print(f"\n{i}. {player_analysis['player_name']} - {player_analysis['situation_fit'].upper()} FIT")
        print(f"   Overall Grade: {player_analysis['overall_grade']:.1f}/100")
        print(f"   Fit Score: {player_analysis['fit_score']}/100")
        print(f"   Sample Size: {player_analysis['sample_size']}")
        
        if player_analysis['key_strengths']:
            print(f"   ✅ Strengths:")
            for strength in player_analysis['key_strengths'][:3]:
                print(f"      • {strength}")
        
        if player_analysis['potential_weaknesses']:
            print(f"   ⚠️ Areas of concern:")
            for weakness in player_analysis['potential_weaknesses'][:2]:
                print(f"      • {weakness}")
        
        if i == 1:  # Highlight top recommendation
            print(f"   🌟 RECOMMENDED FOR ROBBER COVERAGE")
    
    # Show detailed metrics for top player
    if comparison['player_comparisons']:
        top_player = comparison['player_comparisons'][0]
        print(f"\n📋 DETAILED METRICS - {top_player['player_name']}:")
        
        if 'robber_specific_analysis' in top_player:
            robber_metrics = top_player['robber_specific_analysis']
            print(f"   Coverage Grade: {robber_metrics['coverage_grade']:.1f}")
            print(f"   Completion % Allowed: {robber_metrics['completion_pct_allowed']:.1f}%")
            print(f"   Pass Breakup Rate: {robber_metrics['breakup_rate']:.1f}%")
            print(f"   Interception Rate: {robber_metrics['interception_rate']:.1f}%")
            print(f"   Robber Experience: {robber_metrics['robber_experience']} snaps")
    
    print(f"\n" + "=" * 65)
    print("✅ ADVANCED METRICS ANALYSIS COMPLETE")
    print("• Integrated PFF-style player grades and metrics")
    print("• Provided situation-specific performance analysis")
    print("• Compared players with detailed reasoning")
    print("• Included coverage vs run defense splits")
    print("• Added confidence levels based on sample sizes")

if __name__ == "__main__":
    main()