"""
Realistic NFL Data Collector
Uses actual available data sources with proper sample sizes and success metrics

This version focuses on what we can actually get and measure:
- EPA-based success metrics
- Personnel package analysis (not formation-specific)
- Team-level tendencies with proper sample sizes
- Situational success rates we can validate
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# NFL API packages
try:
    import nfl_data_py as nfl
except ImportError:
    print("Need to install nfl_data_py: pip install nfl_data_py")

class RealisticNFLCollector:
    """
    Collects NFL data that we can actually use for meaningful analysis
    
    Focus: Personnel packages, situational EPA, team tendencies
    Avoid: Formation-specific data we can't reliably get
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.data_path = self.base_path / 'data'
        self.raw_path = self.data_path / 'raw'
        self.processed_path = self.data_path / 'processed'
        
        # Create directories
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        # Current season
        self.current_season = datetime.now().year if datetime.now().month >= 9 else datetime.now().year - 1
        
        # Personnel packages we can actually identify
        self.personnel_packages = {
            '10': '1 RB, 0 TE, 4 WR',  # Spread/Empty
            '11': '1 RB, 1 TE, 3 WR',  # Most common
            '12': '1 RB, 2 TE, 2 WR',  # Heavy/Power
            '13': '1 RB, 3 TE, 1 WR',  # Goal line
            '20': '2 RB, 0 TE, 3 WR',  # I-Formation
            '21': '2 RB, 1 TE, 2 WR',  # Power running
            '22': '2 RB, 2 TE, 1 WR',  # Full house
        }
        
        # Success metrics we can actually calculate
        self.success_metrics = [
            'epa',           # Expected Points Added (gold standard)
            'success',       # Binary success rate (40% rule)
            'explosive',     # 20+ yard plays
            'turnover',      # Fumbles/interceptions
            'sack',         # QB sacks (defensive success)
            'tfl',          # Tackles for loss
        ]
    
    def collect_play_by_play_data(self, seasons: List[int] = None) -> pd.DataFrame:
        """
        Collect play-by-play data with focus on measurable metrics
        
        This gets us the foundation: EPA, personnel, situations
        """
        if seasons is None:
            seasons = [self.current_season - i for i in range(3)]
        
        print(f"📊 Collecting realistic play-by-play data for {seasons}")
        
        try:
            # Get main play-by-play data
            pbp_data = nfl.import_pbp_data(seasons)
            print(f"   Raw data: {len(pbp_data):,} total plays")
            
            # Filter to meaningful plays with complete data
            clean_data = pbp_data[
                (pbp_data['play_type'].isin(['run', 'pass'])) &  # Only run/pass plays
                (pbp_data['penalty'] == 0) &                     # No penalties
                (~pbp_data['desc'].isna()) &                     # Has description
                (~pbp_data['epa'].isna()) &                      # Has EPA data
                (~pbp_data['posteam'].isna())                    # Has team data
            ].copy()
            
            print(f"   Clean data: {len(clean_data):,} analyzable plays")
            
            # Add our calculated metrics
            clean_data = self._add_personnel_analysis(clean_data)
            clean_data = self._add_success_metrics(clean_data)
            clean_data = self._add_situational_context(clean_data)
            
            # Save processed data
            output_file = self.processed_path / f'realistic_pbp_{"-".join(map(str, seasons))}.csv'
            clean_data.to_csv(output_file, index=False)
            print(f"   Saved: {output_file}")
            
            return clean_data
            
        except Exception as e:
            print(f"❌ Error collecting data: {e}")
            return pd.DataFrame()
    
    def _add_personnel_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add personnel package analysis where possible
        
        Focus on what we can actually identify from NFL data
        """
        df = df.copy()
        
        # Try to identify personnel from available data
        # This is imperfect but better than nothing
        df['personnel'] = '11'  # Default to most common
        
        # Use formation data if available (limited but sometimes there)
        if 'formation' in df.columns:
            # Map formations to likely personnel
            formation_to_personnel = {
                'SHOTGUN': '11',    # Most likely 11 personnel
                'SINGLEBACK': '21', # More likely 21 personnel  
                'I_FORM': '21',     # Definitely 21 personnel
                'PISTOL': '11',     # Usually 11 personnel
                'WILDCAT': '21',    # Power formation
                'EMPTY': '10'       # Empty backfield
            }
            
            for formation, personnel in formation_to_personnel.items():
                df.loc[df['formation'] == formation, 'personnel'] = personnel
        
        # Infer personnel from play characteristics (rough heuristic)
        # This is educated guessing but based on NFL tendencies
        
        # Goal line situations often use heavy personnel
        goal_line_mask = (df['yardline_100'] <= 3) & (df['play_type'] == 'run')
        df.loc[goal_line_mask, 'personnel'] = '13'
        
        # Long yardage often uses spread personnel
        long_yardage_mask = (df['ydstogo'] >= 10) & (df['play_type'] == 'pass')
        df.loc[long_yardage_mask, 'personnel'] = '10'
        
        # Running situations likely use power personnel
        running_downs = ((df['down'] == 1) | (df['down'] == 2)) & (df['ydstogo'] <= 3)
        df.loc[running_downs & (df['play_type'] == 'run'), 'personnel'] = '21'
        
        print(f"   Personnel distribution:")
        personnel_counts = df['personnel'].value_counts()
        for personnel, count in personnel_counts.items():
            percentage = count / len(df) * 100
            description = self.personnel_packages.get(personnel, 'Unknown')
            print(f"     {personnel} personnel: {count:,} plays ({percentage:.1f}%) - {description}")
        
        return df
    
    def _add_success_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add measurable success metrics that we can validate
        
        These are the real metrics that matter for analysis
        """
        df = df.copy()
        
        # EPA is already in the data - this is our best success metric
        df['epa_success'] = (df['epa'] > 0).astype(int)  # Positive EPA = success
        
        # Standard success rate (40% rule)
        df['yards_success'] = 0
        
        # First down: need 40% of yards
        first_down = (df['down'] == 1)
        df.loc[first_down, 'yards_success'] = (df.loc[first_down, 'yards_gained'] >= df.loc[first_down, 'ydstogo'] * 0.4).astype(int)
        
        # Second down: need 40% of remaining yards  
        second_down = (df['down'] == 2)
        df.loc[second_down, 'yards_success'] = (df.loc[second_down, 'yards_gained'] >= df.loc[second_down, 'ydstogo'] * 0.4).astype(int)
        
        # Third/Fourth down: need 100% of yards (first down)
        third_fourth = (df['down'] >= 3)
        df.loc[third_fourth, 'yards_success'] = (df.loc[third_fourth, 'first_down'] == 1).astype(int)
        
        # Explosive play indicator
        df['explosive_play'] = (df['yards_gained'] >= 20).astype(int)
        
        # Negative plays (defensive success)
        df['negative_play'] = (df['yards_gained'] < 0).astype(int)
        
        # Turnover plays
        df['turnover'] = ((df['interception'] == 1) | (df['fumble_lost'] == 1)).astype(int)
        
        print(f"   Success metrics added:")
        print(f"     EPA success rate: {df['epa_success'].mean():.1%}")
        print(f"     Yards success rate: {df['yards_success'].mean():.1%}")
        print(f"     Explosive play rate: {df['explosive_play'].mean():.1%}")
        print(f"     Negative play rate: {df['negative_play'].mean():.1%}")
        print(f"     Turnover rate: {df['turnover'].mean():.1%}")
        
        return df
    
    def _add_situational_context(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add situational context that affects play success
        
        Focus on situations with large sample sizes
        """
        df = df.copy()
        
        # High-level down categories
        df['down_category'] = 'other'
        df.loc[df['down'] == 1, 'down_category'] = 'first_down'
        df.loc[(df['down'] == 2) & (df['ydstogo'] <= 3), 'down_category'] = 'second_short'
        df.loc[(df['down'] == 2) & (df['ydstogo'] > 7), 'down_category'] = 'second_long'
        df.loc[(df['down'] == 3) & (df['ydstogo'] <= 3), 'down_category'] = 'third_short'
        df.loc[(df['down'] == 3) & (df['ydstogo'] > 7), 'down_category'] = 'third_long'
        df.loc[df['down'] >= 4, 'down_category'] = 'fourth_down'
        
        # Field position categories
        df['field_zone'] = 'midfield'
        df.loc[df['yardline_100'] >= 80, 'field_zone'] = 'own_territory'
        df.loc[df['yardline_100'] <= 20, 'field_zone'] = 'red_zone'
        df.loc[df['yardline_100'] <= 5, 'field_zone'] = 'goal_line'
        
        # Score situation
        df['score_category'] = 'close'
        df.loc[df['score_differential'] > 7, 'score_category'] = 'winning'
        df.loc[df['score_differential'] < -7, 'score_category'] = 'losing'
        df.loc[abs(df['score_differential']) <= 3, 'score_category'] = 'very_close'
        
        # Time situation
        df['time_situation'] = 'normal'
        df.loc[df['half_seconds_remaining'] <= 120, 'time_situation'] = 'two_minute_drill'
        df.loc[df['game_seconds_remaining'] <= 300, 'time_situation'] = 'end_game'
        
        print(f"   Situational breakdowns:")
        for category in ['down_category', 'field_zone', 'score_category']:
            print(f"     {category}:")
            counts = df[category].value_counts()
            for situation, count in counts.head(4).items():
                print(f"       {situation}: {count:,} plays")
        
        return df
    
    def calculate_team_tendencies(self, pbp_data: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate team-level tendencies with proper sample sizes
        
        This is where we get actionable insights with statistical confidence
        """
        print(f"🎯 Calculating team tendencies...")
        
        team_stats = []
        
        for team in pbp_data['posteam'].unique():
            if pd.isna(team):
                continue
                
            team_data = pbp_data[pbp_data['posteam'] == team]
            
            if len(team_data) < 500:  # Need minimum sample size
                continue
            
            # Overall team tendencies
            team_summary = {
                'team': team,
                'total_plays': len(team_data),
                'pass_rate': (team_data['play_type'] == 'pass').mean(),
                'run_rate': (team_data['play_type'] == 'run').mean(),
                'epa_per_play': team_data['epa'].mean(),
                'success_rate': team_data['epa_success'].mean(),
                'explosive_rate': team_data['explosive_play'].mean(),
                'turnover_rate': team_data['turnover'].mean()
            }
            
            # Situational tendencies (where we have enough data)
            situations = ['third_long', 'red_zone', 'two_minute_drill']
            
            for situation in situations:
                if situation == 'third_long':
                    sit_data = team_data[team_data['down_category'] == 'third_long']
                elif situation == 'red_zone':
                    sit_data = team_data[team_data['field_zone'] == 'red_zone']
                elif situation == 'two_minute_drill':
                    sit_data = team_data[team_data['time_situation'] == 'two_minute_drill']
                
                if len(sit_data) >= 50:  # Minimum for situational analysis
                    team_summary[f'{situation}_plays'] = len(sit_data)
                    team_summary[f'{situation}_pass_rate'] = (sit_data['play_type'] == 'pass').mean()
                    team_summary[f'{situation}_success_rate'] = sit_data['epa_success'].mean()
                    team_summary[f'{situation}_epa'] = sit_data['epa'].mean()
            
            # Personnel package usage (where identifiable)
            personnel_usage = team_data['personnel'].value_counts(normalize=True)
            for personnel in ['10', '11', '12', '21']:
                if personnel in personnel_usage.index:
                    team_summary[f'personnel_{personnel}_rate'] = personnel_usage[personnel]
                    
                    # Success rate by personnel
                    personnel_data = team_data[team_data['personnel'] == personnel]
                    if len(personnel_data) >= 30:
                        team_summary[f'personnel_{personnel}_success'] = personnel_data['epa_success'].mean()
                        team_summary[f'personnel_{personnel}_epa'] = personnel_data['epa'].mean()
            
            team_stats.append(team_summary)
        
        tendencies_df = pd.DataFrame(team_stats)
        
        # Save team tendencies
        output_file = self.processed_path / 'team_tendencies.csv'
        tendencies_df.to_csv(output_file, index=False)
        
        print(f"   Team tendencies calculated for {len(tendencies_df)} teams")
        print(f"   Average plays per team: {tendencies_df['total_plays'].mean():.0f}")
        print(f"   Saved: {output_file}")
        
        return tendencies_df
    
    def analyze_matchup_success_rates(self, pbp_data: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate realistic matchup success rates with proper sample sizes
        
        Focus on matchups we can actually measure and validate
        """
        print(f"📊 Analyzing measurable matchup success rates...")
        
        matchups = []
        
        # Define matchups with sufficient sample sizes
        matchup_definitions = [
            # Personnel vs Down/Distance
            {'off_personnel': '11', 'situation': 'third_long', 'min_plays': 100},
            {'off_personnel': '11', 'situation': 'red_zone', 'min_plays': 100},
            {'off_personnel': '12', 'situation': 'short_yardage', 'min_plays': 50},
            {'off_personnel': '21', 'situation': 'goal_line', 'min_plays': 30},
            
            # Team vs Situation
            {'situation': 'third_down', 'min_plays': 200},
            {'situation': 'red_zone', 'min_plays': 150},
            {'situation': 'two_minute_drill', 'min_plays': 100},
        ]
        
        for matchup_def in matchup_definitions:
            # Filter data based on matchup definition
            mask = pd.Series([True] * len(pbp_data))
            
            if 'off_personnel' in matchup_def:
                mask &= (pbp_data['personnel'] == matchup_def['off_personnel'])
            
            if 'situation' in matchup_def:
                situation = matchup_def['situation']
                if situation == 'third_long':
                    mask &= (pbp_data['down_category'] == 'third_long')
                elif situation == 'red_zone':
                    mask &= (pbp_data['field_zone'] == 'red_zone')
                elif situation == 'short_yardage':
                    mask &= (pbp_data['ydstogo'] <= 2)
                elif situation == 'goal_line':
                    mask &= (pbp_data['field_zone'] == 'goal_line')
                elif situation == 'third_down':
                    mask &= (pbp_data['down'] == 3)
                elif situation == 'two_minute_drill':
                    mask &= (pbp_data['time_situation'] == 'two_minute_drill')
            
            matchup_data = pbp_data[mask]
            
            if len(matchup_data) >= matchup_def['min_plays']:
                # Calculate success metrics for this matchup
                matchup_summary = {
                    'matchup_type': f"{matchup_def.get('off_personnel', 'all')}_{matchup_def['situation']}",
                    'total_plays': len(matchup_data),
                    'offensive_success_rate': matchup_data['epa_success'].mean(),
                    'yards_success_rate': matchup_data['yards_success'].mean(),
                    'explosive_rate': matchup_data['explosive_play'].mean(),
                    'negative_play_rate': matchup_data['negative_play'].mean(),
                    'turnover_rate': matchup_data['turnover'].mean(),
                    'avg_epa': matchup_data['epa'].mean(),
                    'avg_yards': matchup_data['yards_gained'].mean(),
                    'pass_rate': (matchup_data['play_type'] == 'pass').mean()
                }
                
                # Add confidence intervals based on sample size
                n = len(matchup_data)
                success_rate = matchup_data['epa_success'].mean()
                se = np.sqrt(success_rate * (1 - success_rate) / n)  # Standard error
                matchup_summary['success_rate_ci'] = 1.96 * se  # 95% confidence interval
                matchup_summary['confidence_level'] = 'high' if n >= 500 else 'medium' if n >= 200 else 'low'
                
                matchups.append(matchup_summary)
        
        matchups_df = pd.DataFrame(matchups)
        
        # Save matchup analysis
        output_file = self.processed_path / 'realistic_matchups.csv'
        matchups_df.to_csv(output_file, index=False)
        
        print(f"   Analyzed {len(matchups_df)} measurable matchups")
        print(f"   Sample sizes range: {matchups_df['total_plays'].min():.0f} to {matchups_df['total_plays'].max():.0f} plays")
        print(f"   Saved: {output_file}")
        
        return matchups_df

def main():
    """Main data collection pipeline with realistic approach"""
    print("🏈 Realistic NFL Data Collection Pipeline")
    print("Focus: Measurable metrics with proper sample sizes")
    print("=" * 60)
    
    collector = RealisticNFLCollector()
    
    # Collect main dataset
    seasons = [2021, 2022, 2023]  # 3 seasons for good sample size
    pbp_data = collector.collect_play_by_play_data(seasons)
    
    if pbp_data.empty:
        print("❌ Failed to collect data")
        return
    
    print(f"\n✅ Successfully collected {len(pbp_data):,} plays")
    
    # Calculate team tendencies
    team_tendencies = collector.calculate_team_tendencies(pbp_data)
    
    # Analyze realistic matchups
    matchup_analysis = collector.analyze_matchup_success_rates(pbp_data)
    
    print(f"\n🎯 Data collection complete!")
    print(f"   Play-by-play: {len(pbp_data):,} plays")
    print(f"   Team tendencies: {len(team_tendencies)} teams analyzed")
    print(f"   Matchup analysis: {len(matchup_analysis)} measurable scenarios")
    
    print(f"\n📊 Sample insights from the data:")
    if not matchup_analysis.empty:
        # Show most reliable insights (highest sample sizes)
        top_matchups = matchup_analysis.nlargest(3, 'total_plays')
        for _, matchup in top_matchups.iterrows():
            print(f"   {matchup['matchup_type']}: {matchup['offensive_success_rate']:.1%} success rate ({matchup['total_plays']:.0f} plays)")

if __name__ == "__main__":
    main()