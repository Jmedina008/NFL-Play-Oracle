"""
Realistic Defensive Success Evaluator
Evaluates defensive performance against offensive personnel and situations using EPA

This model focuses on what we can actually measure:
- EPA allowed per play (best metric)
- Success rate allowed (40% rule)  
- Explosive plays allowed
- Negative plays generated
- Team-level defensive tendencies with sample sizes
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
import joblib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class DefensiveSuccessEvaluator:
    """
    Evaluates defensive success using EPA and measurable metrics
    
    Focus: Realistic evaluation with proper confidence intervals
    """
    
    def __init__(self, base_path: str = None):
        if base_path is None:
            self.base_path = Path(__file__).parent.parent
        else:
            self.base_path = Path(base_path)
            
        self.models_path = self.base_path / 'models'
        self.models_path.mkdir(exist_ok=True)
        
        # Models for different defensive metrics
        self.epa_model = None
        self.success_rate_model = None
        
        # Encoders
        self.encoders = {}
        
        # Defensive baselines and rankings
        self.defensive_baselines = {}
        self.team_defensive_stats = {}
        
        # Minimum samples for defensive evaluation
        self.min_samples = {
            'team_personnel': 50,
            'team_situation': 30,
            'matchup_analysis': 100
        }
    
    def prepare_defensive_data(self, pbp_data: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare data for defensive analysis focusing on measurable outcomes
        
        Key insight: We measure defense by what offenses achieve against them
        """
        print("🛡️ Preparing defensive evaluation data...")
        
        df = pbp_data.copy()
        
        # Flip perspective - evaluate defense by offensive results
        defensive_features = [
            'defteam',           # Defensive team
            'posteam',           # Offensive team (opponent)
            'personnel',         # Offensive personnel package
            'down_category',     # Situational context
            'field_zone',       # Field position
            'score_category',    # Game situation
            'time_situation',    # Time context
            
            # Measurable outcomes (what offense achieved)
            'epa',              # EPA allowed (primary metric)
            'epa_success',      # Success allowed
            'explosive_play',   # Big plays allowed
            'negative_play',    # Negative plays forced
            'turnover',         # Turnovers forced
            'yards_gained',     # Yards allowed
        ]
        
        # Filter to relevant columns
        available_features = [col for col in defensive_features if col in df.columns]
        defense_df = df[available_features].copy()
        
        # Remove plays without defensive team data
        defense_df = defense_df.dropna(subset=['defteam'])
        
        print(f"   Defensive data: {len(defense_df):,} plays")
        print(f"   Defensive teams: {defense_df['defteam'].nunique()}")
        
        return defense_df
    
    def calculate_defensive_baselines(self, defense_data: pd.DataFrame) -> None:
        """
        Calculate league-wide defensive baselines for comparison
        
        These are the benchmarks we compare individual defenses against
        """
        print("📊 Calculating defensive baselines...")
        
        # Overall league defensive performance
        self.defensive_baselines = {
            'league_epa_allowed': defense_data['epa'].mean(),
            'league_success_rate_allowed': defense_data['epa_success'].mean(),
            'league_explosive_rate_allowed': defense_data['explosive_play'].mean(),
            'league_negative_play_rate': defense_data['negative_play'].mean(),
            'league_turnover_rate': defense_data['turnover'].mean(),
            'league_yards_allowed': defense_data['yards_gained'].mean()
        }
        
        # Situational baselines
        situations = ['down_category', 'field_zone', 'personnel']
        
        for situation in situations:
            if situation in defense_data.columns:
                situation_baselines = {}
                
                for sit_value in defense_data[situation].unique():
                    if pd.isna(sit_value):
                        continue
                        
                    sit_data = defense_data[defense_data[situation] == sit_value]
                    
                    if len(sit_data) >= 100:  # Need minimum sample
                        situation_baselines[sit_value] = {
                            'epa_allowed': sit_data['epa'].mean(),
                            'success_allowed': sit_data['epa_success'].mean(),
                            'explosive_allowed': sit_data['explosive_play'].mean(),
                            'negative_rate': sit_data['negative_play'].mean(),
                            'sample_size': len(sit_data)
                        }
                
                self.defensive_baselines[f'{situation}_baselines'] = situation_baselines
        
        print(f"   League EPA allowed per play: {self.defensive_baselines['league_epa_allowed']:.3f}")
        print(f"   League success rate allowed: {self.defensive_baselines['league_success_rate_allowed']:.1%}")
        
    def evaluate_team_defenses(self, defense_data: pd.DataFrame) -> pd.DataFrame:
        """
        Evaluate each team's defensive performance with proper sample sizes
        
        This is the core analysis - who stops what effectively
        """
        print("🎯 Evaluating team defensive performance...")
        
        team_defense_stats = []
        
        for team in defense_data['defteam'].unique():
            if pd.isna(team):
                continue
                
            team_data = defense_data[defense_data['defteam'] == team]
            
            if len(team_data) < self.min_samples['team_personnel']:
                continue
            
            # Overall team defensive performance
            team_stats = {
                'defense_team': team,
                'total_plays_faced': len(team_data),
                'epa_allowed_per_play': team_data['epa'].mean(),
                'success_rate_allowed': team_data['epa_success'].mean(),
                'explosive_rate_allowed': team_data['explosive_play'].mean(),
                'negative_play_rate': team_data['negative_play'].mean(),
                'turnover_rate': team_data['turnover'].mean(),
                'avg_yards_allowed': team_data['yards_gained'].mean()
            }
            
            # Calculate relative performance vs league
            team_stats['epa_vs_league'] = (
                team_stats['epa_allowed_per_play'] - self.defensive_baselines['league_epa_allowed']
            )
            team_stats['success_vs_league'] = (
                team_stats['success_rate_allowed'] - self.defensive_baselines['league_success_rate_allowed']
            )
            
            # Personnel package performance (where we have data)
            personnel_performance = {}
            for personnel in ['10', '11', '12', '21']:
                personnel_data = team_data[team_data['personnel'] == personnel]
                
                if len(personnel_data) >= self.min_samples['team_personnel']:
                    personnel_performance[personnel] = {
                        'plays_faced': len(personnel_data),
                        'epa_allowed': personnel_data['epa'].mean(),
                        'success_allowed': personnel_data['epa_success'].mean(),
                        'explosive_allowed': personnel_data['explosive_play'].mean()
                    }
                    
                    # Compare to league average for this personnel
                    if personnel in self.defensive_baselines.get('personnel_baselines', {}):
                        league_baseline = self.defensive_baselines['personnel_baselines'][personnel]
                        personnel_performance[personnel]['vs_league_epa'] = (
                            personnel_data['epa'].mean() - league_baseline['epa_allowed']
                        )
            
            # Add personnel performance to team stats
            for personnel, stats in personnel_performance.items():
                team_stats[f'personnel_{personnel}_epa'] = stats['epa_allowed']
                team_stats[f'personnel_{personnel}_success'] = stats['success_allowed']
                team_stats[f'personnel_{personnel}_plays'] = stats['plays_faced']
                
                if 'vs_league_epa' in stats:
                    team_stats[f'personnel_{personnel}_vs_league'] = stats['vs_league_epa']
            
            # Situational performance
            situations = {
                'third_long': team_data[team_data['down_category'] == 'third_long'],
                'red_zone': team_data[team_data['field_zone'] == 'red_zone'],
                'two_minute': team_data[team_data['time_situation'] == 'two_minute_drill']
            }
            
            for situation_name, situation_data in situations.items():
                if len(situation_data) >= self.min_samples['team_situation']:
                    team_stats[f'{situation_name}_epa_allowed'] = situation_data['epa'].mean()
                    team_stats[f'{situation_name}_success_allowed'] = situation_data['epa_success'].mean()
                    team_stats[f'{situation_name}_plays'] = len(situation_data)
            
            # Add confidence level based on sample size
            if len(team_data) >= 1000:
                team_stats['confidence'] = 'high'
            elif len(team_data) >= 500:
                team_stats['confidence'] = 'medium'
            else:
                team_stats['confidence'] = 'low'
            
            team_defense_stats.append(team_stats)
        
        team_defense_df = pd.DataFrame(team_defense_stats)
        
        # Rank teams
        team_defense_df['epa_rank'] = team_defense_df['epa_allowed_per_play'].rank(ascending=True)  # Lower EPA = better
        team_defense_df['success_rank'] = team_defense_df['success_rate_allowed'].rank(ascending=True)  # Lower success allowed = better
        
        # Save team defensive stats
        output_file = self.models_path.parent / 'data' / 'processed' / 'team_defensive_stats.csv'
        team_defense_df.to_csv(output_file, index=False)
        
        print(f"   Evaluated {len(team_defense_df)} team defenses")
        print(f"   Average plays per team: {team_defense_df['total_plays_faced'].mean():.0f}")
        print(f"   Saved: {output_file}")
        
        self.team_defensive_stats = team_defense_df
        return team_defense_df
    
    def train_defensive_prediction_models(self, defense_data: pd.DataFrame) -> Dict:
        """
        Train models to predict defensive success in different situations
        
        This helps identify which defenses are likely to succeed in specific contexts
        """
        print("🤖 Training defensive prediction models...")
        
        # Prepare features for modeling
        model_features = ['defteam', 'personnel', 'down_category', 'field_zone', 'score_category']
        available_features = [f for f in model_features if f in defense_data.columns]
        
        # Prepare data
        X = defense_data[available_features].copy()
        
        # Encode categorical variables
        for col in X.columns:
            if X[col].dtype == 'object':
                if col not in self.encoders:
                    self.encoders[col] = LabelEncoder()
                    X[col] = self.encoders[col].fit_transform(X[col].astype(str))
                else:
                    X[col] = self.encoders[col].transform(X[col].astype(str))
        
        # Remove any rows with missing data
        complete_mask = ~X.isnull().any(axis=1) & ~defense_data['epa'].isnull()
        X_clean = X[complete_mask]
        
        results = {}
        
        # Train EPA prediction model (regression)
        if len(X_clean) >= 1000:  # Need sufficient data
            y_epa = defense_data.loc[complete_mask, 'epa']
            
            self.epa_model = RandomForestRegressor(
                n_estimators=100,
                max_depth=8,
                min_samples_split=50,
                random_state=42
            )
            self.epa_model.fit(X_clean, y_epa)
            
            # Evaluate model
            epa_pred = self.epa_model.predict(X_clean)
            epa_r2 = r2_score(y_epa, epa_pred)
            epa_rmse = np.sqrt(mean_squared_error(y_epa, epa_pred))
            
            results['epa_model'] = {
                'r2_score': epa_r2,
                'rmse': epa_rmse,
                'feature_importance': dict(zip(X_clean.columns, self.epa_model.feature_importances_))
            }
            
            print(f"   EPA model R²: {epa_r2:.3f}")
            print(f"   EPA model RMSE: {epa_rmse:.3f}")
        
        # Train success rate prediction model (regression)
        if len(X_clean) >= 1000:
            y_success = defense_data.loc[complete_mask, 'epa_success']
            
            self.success_rate_model = RandomForestRegressor(
                n_estimators=100,
                max_depth=8,
                min_samples_split=50,
                random_state=42
            )
            self.success_rate_model.fit(X_clean, y_success)
            
            # Evaluate model
            success_pred = self.success_rate_model.predict(X_clean)
            success_r2 = r2_score(y_success, success_pred)
            success_rmse = np.sqrt(mean_squared_error(y_success, success_pred))
            
            results['success_model'] = {
                'r2_score': success_r2,
                'rmse': success_rmse,
                'feature_importance': dict(zip(X_clean.columns, self.success_rate_model.feature_importances_))
            }
            
            print(f"   Success model R²: {success_r2:.3f}")
            print(f"   Success model RMSE: {success_rmse:.3f}")
        
        # Save models
        if self.epa_model is not None:
            joblib.dump(self.epa_model, self.models_path / 'defensive_epa_model.pkl')
        if self.success_rate_model is not None:
            joblib.dump(self.success_rate_model, self.models_path / 'defensive_success_model.pkl')
        
        joblib.dump(self.encoders, self.models_path / 'defensive_encoders.pkl')
        
        print(f"   Defensive models saved to {self.models_path}")
        
        return results
    
    def predict_defensive_success(self, matchup: Dict) -> Dict:
        """
        Predict defensive success for a given matchup
        
        Returns expected EPA allowed and success rate with confidence
        """
        if self.epa_model is None:
            return {'error': 'Models not trained yet'}
        
        # Convert matchup to model input
        matchup_df = pd.DataFrame([matchup])
        
        # Encode categorical variables
        for col in matchup_df.columns:
            if col in self.encoders:
                try:
                    matchup_df[col] = self.encoders[col].transform(matchup_df[col].astype(str))
                except ValueError:
                    # Handle unseen categories with league average
                    matchup_df[col] = 0
        
        predictions = {}
        
        # Predict EPA allowed
        if self.epa_model is not None:
            epa_pred = self.epa_model.predict(matchup_df)[0]
            predictions['expected_epa_allowed'] = epa_pred
            
            # Compare to league average
            predictions['epa_vs_league'] = epa_pred - self.defensive_baselines['league_epa_allowed']
            predictions['defensive_advantage'] = 'good' if epa_pred < self.defensive_baselines['league_epa_allowed'] else 'poor'
        
        # Predict success rate allowed
        if self.success_rate_model is not None:
            success_pred = self.success_rate_model.predict(matchup_df)[0]
            predictions['expected_success_allowed'] = success_pred
            
            # Compare to league average
            predictions['success_vs_league'] = success_pred - self.defensive_baselines['league_success_rate_allowed']
        
        return predictions
    
    def analyze_defensive_strengths(self, team: str) -> Dict:
        """
        Analyze a specific team's defensive strengths and weaknesses
        
        Returns actionable insights about what this defense does well
        """
        if self.team_defensive_stats.empty:
            return {'error': 'No team defensive stats available'}
        
        team_data = self.team_defensive_stats[self.team_defensive_stats['defense_team'] == team]
        
        if team_data.empty:
            return {'error': f'No data found for team {team}'}
        
        team_stats = team_data.iloc[0]
        
        analysis = {
            'team': team,
            'overall_rank': {
                'epa_rank': int(team_stats.get('epa_rank', 0)),
                'success_rank': int(team_stats.get('success_rank', 0))
            },
            'vs_league': {
                'epa_difference': team_stats.get('epa_vs_league', 0),
                'success_difference': team_stats.get('success_vs_league', 0)
            },
            'sample_size': int(team_stats.get('total_plays_faced', 0)),
            'confidence': team_stats.get('confidence', 'unknown')
        }
        
        # Personnel package strengths
        personnel_strengths = []
        for personnel in ['10', '11', '12', '21']:
            epa_col = f'personnel_{personnel}_epa'
            plays_col = f'personnel_{personnel}_plays'
            vs_league_col = f'personnel_{personnel}_vs_league'
            
            if epa_col in team_stats and not pd.isna(team_stats[epa_col]):
                personnel_info = {
                    'personnel': personnel,
                    'epa_allowed': team_stats[epa_col],
                    'plays_faced': int(team_stats.get(plays_col, 0)),
                    'vs_league': team_stats.get(vs_league_col, 0)
                }
                
                # Determine if this is a strength or weakness
                if personnel_info['vs_league'] < -0.05:  # More than 0.05 EPA better than league
                    personnel_info['category'] = 'strength'
                elif personnel_info['vs_league'] > 0.05:
                    personnel_info['category'] = 'weakness'
                else:
                    personnel_info['category'] = 'average'
                
                personnel_strengths.append(personnel_info)
        
        analysis['personnel_analysis'] = personnel_strengths
        
        # Situational analysis
        situations = ['third_long', 'red_zone', 'two_minute']
        situational_analysis = []
        
        for situation in situations:
            epa_col = f'{situation}_epa_allowed'
            plays_col = f'{situation}_plays'
            
            if epa_col in team_stats and not pd.isna(team_stats[epa_col]):
                situational_analysis.append({
                    'situation': situation,
                    'epa_allowed': team_stats[epa_col],
                    'plays': int(team_stats.get(plays_col, 0))
                })
        
        analysis['situational_performance'] = situational_analysis
        
        return analysis

def main():
    """Test the defensive success evaluator"""
    print("🛡️ NFL Defensive Success Evaluation Test")
    print("Focus: EPA-based defensive analysis with proper sample sizes")
    print("=" * 65)
    
    # Load data
    from pathlib import Path
    data_path = Path(__file__).parent.parent / 'data' / 'processed'
    
    # Look for processed data
    data_files = list(data_path.glob('realistic_pbp_*.csv'))
    if not data_files:
        print("❌ No processed data found. Run realistic_nfl_collector.py first.")
        return
    
    print(f"📊 Loading data from {data_files[0]}")
    pbp_data = pd.read_csv(data_files[0])
    
    # Initialize evaluator
    evaluator = DefensiveSuccessEvaluator()
    
    # Prepare defensive data
    defense_data = evaluator.prepare_defensive_data(pbp_data)
    
    # Calculate baselines
    evaluator.calculate_defensive_baselines(defense_data)
    
    # Evaluate team defenses
    team_defense_df = evaluator.evaluate_team_defenses(defense_data)
    
    print(f"\n🏆 Top 5 defenses by EPA allowed:")
    top_defenses = team_defense_df.nsmallest(5, 'epa_allowed_per_play')
    for _, defense in top_defenses.iterrows():
        print(f"   {defense['defense_team']}: {defense['epa_allowed_per_play']:.3f} EPA/play ({defense['total_plays_faced']:.0f} plays)")
    
    # Train models
    model_results = evaluator.train_defensive_prediction_models(defense_data)
    
    if model_results:
        print(f"\n🤖 Defensive prediction models trained:")
        if 'epa_model' in model_results:
            print(f"   EPA model R²: {model_results['epa_model']['r2_score']:.3f}")
        if 'success_model' in model_results:
            print(f"   Success model R²: {model_results['success_model']['r2_score']:.3f}")
    
    # Test specific team analysis
    if len(team_defense_df) > 0:
        test_team = team_defense_df.iloc[0]['defense_team']
        analysis = evaluator.analyze_defensive_strengths(test_team)
        
        print(f"\n🔍 Sample analysis for {test_team}:")
        print(f"   EPA rank: #{analysis['overall_rank']['epa_rank']}")
        print(f"   vs League: {analysis['vs_league']['epa_difference']:.3f} EPA/play")
        print(f"   Confidence: {analysis['confidence']} ({analysis['sample_size']} plays)")
    
    print(f"\n✅ Defensive evaluation complete!")

if __name__ == "__main__":
    main()
