"""
NFL Data Collector for Play Call Analysis
Collects play-by-play data, formations, and game context for ML models

Started this after getting tired of generic "who wins" predictions.
Want to predict the actual chess match happening between coordinators.
"""

import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta
import time
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# NFL API packages
try:
    import nfl_data_py as nfl
except ImportError:
    print("Need to install nfl_data_py: pip install nfl_data_py")

class NFLDataCollector:
    """
    Collects and processes NFL data for play prediction models
    
    This got pretty complex over time but now pulls everything we need:
    - Play-by-play with formations
    - Personnel packages  
    - Situational data
    - Coordinator tendencies
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.data_path = self.base_path / 'data'
        self.raw_path = self.data_path / 'raw'
        self.processed_path = self.data_path / 'processed'
        
        # Create data directories
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        # Current season for live analysis
        self.current_season = datetime.now().year if datetime.now().month >= 9 else datetime.now().year - 1
        
        # Play type classifications (expanded from basic run/pass)
        self.play_types = {
            'run_left': ['run', 'rushing', 'handoff'],
            'run_right': ['run', 'rushing', 'handoff'],  
            'run_middle': ['run', 'rushing', 'handoff'],
            'short_pass': ['pass', 'slant', 'hitch', 'screen'],
            'medium_pass': ['pass', 'out', 'curl', 'dig'],
            'deep_pass': ['pass', 'go', 'post', 'comeback'],
            'screen': ['screen', 'bubble'],
            'trick_play': ['flea_flicker', 'reverse', 'wildcat'],
            'qb_run': ['scramble', 'designed_run', 'qb_keeper']
        }
    
    def collect_play_by_play_data(self, seasons: List[int] = None) -> pd.DataFrame:
        """
        Get detailed play-by-play data with all the context we need
        
        This takes a while to run but gets us the good stuff
        """
        if seasons is None:
            # Default to last 3 seasons for decent sample size
            seasons = [self.current_season - i for i in range(3)]
        
        print(f"📊 Collecting play-by-play data for seasons: {seasons}")
        
        try:
            # Get the main play-by-play data
            pbp_data = nfl.import_pbp_data(seasons)
            print(f"   Got {len(pbp_data)} total plays")
            
            # Filter to relevant plays (no penalties, timeouts, etc)
            relevant_plays = pbp_data[
                (pbp_data['play_type'].isin(['run', 'pass'])) &
                (pbp_data['penalty'] == 0) &
                (~pbp_data['desc'].str.contains('PENALTY|Timeout|timeout', case=False, na=False))
            ].copy()
            
            print(f"   Filtered to {len(relevant_plays)} relevant plays")
            
            # Add our enhanced features
            relevant_plays = self._add_situational_features(relevant_plays)
            relevant_plays = self._classify_play_types(relevant_plays)
            
            # Save raw data
            output_file = self.raw_path / f'pbp_data_{"-".join(map(str, seasons))}.csv'
            relevant_plays.to_csv(output_file, index=False)
            print(f"   Saved to {output_file}")
            
            return relevant_plays
            
        except Exception as e:
            print(f"❌ Error collecting play-by-play data: {e}")
            return pd.DataFrame()
    
    def collect_roster_data(self, seasons: List[int] = None) -> pd.DataFrame:
        """Get roster data for personnel package analysis"""
        if seasons is None:
            seasons = [self.current_season - i for i in range(3)]
            
        print(f"👥 Collecting roster data for personnel analysis...")
        
        try:
            rosters = nfl.import_rosters(seasons)
            print(f"   Got roster data for {len(rosters)} players")
            
            # Save roster data
            output_file = self.raw_path / f'rosters_{"-".join(map(str, seasons))}.csv'
            rosters.to_csv(output_file, index=False)
            
            return rosters
            
        except Exception as e:
            print(f"❌ Error collecting roster data: {e}")
            return pd.DataFrame()
    
    def collect_team_data(self, seasons: List[int] = None) -> pd.DataFrame:
        """Get team info for context"""
        if seasons is None:
            seasons = [self.current_season - i for i in range(3)]
        
        try:
            teams = nfl.import_team_desc()
            print(f"   Got data for {len(teams)} teams")
            return teams
            
        except Exception as e:
            print(f"❌ Error collecting team data: {e}")
            return pd.DataFrame()
    
    def _add_situational_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add situational context that affects play calling
        
        This is where the magic happens - context drives decisions
        """
        df = df.copy()
        
        # Basic situational features
        df['is_red_zone'] = (df['yardline_100'] <= 20).astype(int)
        df['is_goal_line'] = (df['yardline_100'] <= 5).astype(int)
        df['is_two_minute_drill'] = ((df['half_seconds_remaining'] <= 120) | 
                                    (df['game_seconds_remaining'] <= 120)).astype(int)
        
        # Down and distance categories
        df['down_distance_cat'] = df.apply(self._categorize_down_distance, axis=1)
        
        # Score situation
        df['score_differential'] = df['posteam_score'] - df['defteam_score']
        df['is_winning'] = (df['score_differential'] > 0).astype(int)
        df['is_losing'] = (df['score_differential'] < 0).astype(int)
        df['is_tied'] = (df['score_differential'] == 0).astype(int)
        df['is_close_game'] = (abs(df['score_differential']) <= 7).astype(int)
        
        # Time pressure situations
        df['is_hurry_up'] = (df['no_huddle'] == 1).astype(int)
        df['is_fourth_quarter'] = (df['qtr'] == 4).astype(int)
        
        # Field position categories
        df['field_position'] = df['yardline_100'].apply(self._categorize_field_position)
        
        # Previous play result (affects next play call)
        df['prev_play_success'] = df.groupby(['game_id', 'drive'])['epa'].shift(1)
        df['prev_play_type'] = df.groupby(['game_id', 'drive'])['play_type'].shift(1)
        
        return df
    
    def _categorize_down_distance(self, row) -> str:
        """Categorize down and distance situations"""
        down = row['down']
        distance = row['ydstogo']
        
        if down == 1:
            return 'first_down'
        elif down == 2:
            if distance <= 3:
                return 'second_short'
            elif distance >= 8:
                return 'second_long' 
            else:
                return 'second_medium'
        elif down == 3:
            if distance <= 3:
                return 'third_short'
            elif distance >= 8:
                return 'third_long'
            else:
                return 'third_medium'
        else:
            return 'fourth_down'
    
    def _categorize_field_position(self, yardline_100) -> str:
        """Categorize field position for analysis"""
        if yardline_100 >= 80:
            return 'own_territory'
        elif yardline_100 >= 50:
            return 'midfield'  
        elif yardline_100 >= 20:
            return 'opponent_territory'
        else:
            return 'red_zone'
    
    def _classify_play_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Classify plays into detailed categories beyond run/pass
        
        This is still pretty basic - could get more sophisticated with route data
        """
        df = df.copy()
        
        # Start with basic classification
        df['detailed_play_type'] = 'other'
        
        # Run plays
        run_mask = df['play_type'] == 'run'
        df.loc[run_mask, 'detailed_play_type'] = 'run_middle'  # default
        
        # Try to classify run direction from description
        df.loc[run_mask & df['desc'].str.contains('left|LEFT', na=False), 'detailed_play_type'] = 'run_left'
        df.loc[run_mask & df['desc'].str.contains('right|RIGHT', na=False), 'detailed_play_type'] = 'run_right'
        df.loc[run_mask & df['desc'].str.contains('up the middle|middle', na=False), 'detailed_play_type'] = 'run_middle'
        
        # QB runs
        qb_run_mask = (df['play_type'] == 'run') & (df['desc'].str.contains('scrambles|designed', na=False))
        df.loc[qb_run_mask, 'detailed_play_type'] = 'qb_run'
        
        # Pass plays
        pass_mask = df['play_type'] == 'pass'
        
        # Screen passes
        screen_mask = pass_mask & df['desc'].str.contains('screen|Screen', na=False)
        df.loc[screen_mask, 'detailed_play_type'] = 'screen'
        
        # Pass distance categories
        short_pass_mask = pass_mask & (df['air_yards'] <= 5) & (~screen_mask)
        medium_pass_mask = pass_mask & (df['air_yards'] > 5) & (df['air_yards'] <= 15)
        deep_pass_mask = pass_mask & (df['air_yards'] > 15)
        
        df.loc[short_pass_mask, 'detailed_play_type'] = 'short_pass'
        df.loc[medium_pass_mask, 'detailed_play_type'] = 'medium_pass' 
        df.loc[deep_pass_mask, 'detailed_play_type'] = 'deep_pass'
        
        return df
    
    def get_coordinator_data(self, seasons: List[int] = None) -> pd.DataFrame:
        """
        Get coaching staff data to analyze coordinator tendencies
        
        This would be amazing to have but the data is harder to get consistently
        For now, using team-based tendencies as a proxy
        """
        print("🎯 Analyzing coordinator tendencies...")
        
        # TODO: This would ideally connect to a coaching staff database
        # For now, we'll use team tendencies as a proxy for coordinator style
        
        # Placeholder - in real implementation would track actual coordinators
        coordinator_data = pd.DataFrame({
            'team': ['ARI', 'ATL', 'BAL', 'BUF', 'CAR', 'CHI', 'CIN', 'CLE', 
                    'DAL', 'DEN', 'DET', 'GB', 'HOU', 'IND', 'JAX', 'KC',
                    'LV', 'LAC', 'LAR', 'MIA', 'MIN', 'NE', 'NO', 'NYG',
                    'NYJ', 'PHI', 'PIT', 'SF', 'SEA', 'TB', 'TEN', 'WSH'],
            'offensive_style': ['balanced'] * 32,  # Would have actual coordinator styles
            'defensive_style': ['base'] * 32
        })
        
        print("   Using team-based tendencies for now")
        print("   TODO: Add actual coordinator tracking")
        
        return coordinator_data

def main():
    """Main data collection pipeline"""
    print("🏈 NFL Play Call Data Collection Pipeline")
    print("=" * 50)
    
    collector = NFLDataCollector()
    
    # Collect the main datasets
    seasons = [2021, 2022, 2023]  # Good sample size, recent data
    
    # Get play-by-play data
    pbp_data = collector.collect_play_by_play_data(seasons)
    
    if not pbp_data.empty:
        print(f"✅ Successfully collected {len(pbp_data)} plays")
        
        # Quick analysis
        play_type_counts = pbp_data['detailed_play_type'].value_counts()
        print(f"\n📊 Play type distribution:")
        for play_type, count in play_type_counts.head(10).items():
            print(f"   {play_type}: {count:,} ({count/len(pbp_data)*100:.1f}%)")
        
        # Get supporting data
        roster_data = collector.collect_roster_data(seasons)
        team_data = collector.collect_team_data(seasons)
        coordinator_data = collector.get_coordinator_data(seasons)
        
        print(f"\n🎯 Data collection complete!")
        print(f"   Play-by-play: {len(pbp_data):,} plays")
        print(f"   Rosters: {len(roster_data):,} players" if not roster_data.empty else "   Rosters: Failed to collect")
        print(f"   Teams: {len(team_data):,} teams" if not team_data.empty else "   Teams: Failed to collect")
        
    else:
        print("❌ Failed to collect play-by-play data")

if __name__ == "__main__":
    main()