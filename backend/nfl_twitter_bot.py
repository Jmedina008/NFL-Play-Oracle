#!/usr/bin/env python3
"""
NFL Analytics Twitter Bot
Automated big play detection and social media engagement

Features:
- Real-time big play detection using EPA and Win Probability
- Automated tweet generation with context
- Visual content creation (charts, graphics)
- Prediction accuracy tracking
- Game thread management
- Hashtag optimization for engagement
"""

import tweepy
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import json
import time
import io
import base64
from PIL import Image, ImageDraw, ImageFont
import sys
from pathlib import Path

# Add our analytics modules
sys.path.append(str(Path(__file__).parent / 'src'))

try:
    from nflfastr_analytics import NFLFastRAnalytics
except ImportError:
    print("Note: nflfastr_analytics not available, using mock data")

class NFLTwitterBot:
    def __init__(self):
        self.analytics = None
        self.twitter_api = None
        self.game_threads = {}
        self.big_play_thresholds = {
            'epa_min': 0.5,          # Minimum EPA for big play
            'wp_change_min': 0.12,   # Minimum win probability change (12%)
            'yards_min': 20,         # Minimum yards for big play
            'touchdown': True,       # Always tweet touchdowns
            'interception': True,    # Always tweet interceptions
            'sack': True            # Always tweet sacks
        }
        self.prediction_accuracy = {'correct': 0, 'total': 0}
        
        print("🤖 Initializing NFL Twitter Bot...")
        self.setup_analytics()
        # Uncomment next line when ready to connect Twitter API
        # self.setup_twitter_api()
        
    def setup_analytics(self):
        """Initialize our nflfastR analytics system"""
        try:
            self.analytics = NFLFastRAnalytics()
            self.analytics.load_data([2023])
            print("✅ Analytics system loaded successfully")
        except Exception as e:
            print(f"⚠️ Analytics system unavailable: {e}")
            print("📊 Using mock data for demonstration")
    
    def setup_twitter_api(self):
        """Setup Twitter API connection (requires API keys)"""
        # Twitter API credentials (use environment variables in production)
        API_KEY = "your_api_key_here"
        API_SECRET = "your_api_secret_here"
        ACCESS_TOKEN = "your_access_token_here"
        ACCESS_TOKEN_SECRET = "your_access_token_secret_here"
        BEARER_TOKEN = "your_bearer_token_here"
        
        try:
            # Twitter API v2 client
            self.twitter_api = tweepy.Client(
                bearer_token=BEARER_TOKEN,
                consumer_key=API_KEY,
                consumer_secret=API_SECRET,
                access_token=ACCESS_TOKEN,
                access_token_secret=ACCESS_TOKEN_SECRET,
                wait_on_rate_limit=True
            )
            print("✅ Twitter API connected successfully")
        except Exception as e:
            print(f"⚠️ Twitter API connection failed: {e}")
            print("📱 Running in simulation mode")
    
    def detect_big_play(self, play_data):
        """
        Detect if a play qualifies as a "big play" for Twitter
        
        Args:
            play_data: Dictionary containing play information
            
        Returns:
            tuple: (is_big_play, significance_score, play_type)
        """
        epa = play_data.get('epa', 0)
        wp_change = abs(play_data.get('wp_change', 0))
        yards_gained = play_data.get('yards_gained', 0)
        is_touchdown = play_data.get('touchdown', False)
        is_interception = play_data.get('interception', False)
        is_sack = play_data.get('sack', False)
        is_fumble = play_data.get('fumble', False)
        
        # Calculate significance score (0-100)
        significance_score = 0
        play_types = []
        
        # EPA contribution (0-40 points)
        if epa > 0:
            significance_score += min(40, epa * 20)
        
        # Win probability contribution (0-30 points)
        significance_score += min(30, wp_change * 100)
        
        # Yards contribution (0-20 points)
        if yards_gained > 0:
            significance_score += min(20, yards_gained / 5)
        
        # Special play bonuses
        if is_touchdown:
            significance_score += 25
            play_types.append('touchdown')
        if is_interception:
            significance_score += 30
            play_types.append('interception')
        if is_sack:
            significance_score += 15
            play_types.append('sack')
        if is_fumble:
            significance_score += 20
            play_types.append('fumble')
        
        # Determine if it's a big play
        is_big_play = (
            epa >= self.big_play_thresholds['epa_min'] or
            wp_change >= self.big_play_thresholds['wp_change_min'] or
            yards_gained >= self.big_play_thresholds['yards_min'] or
            is_touchdown or is_interception or is_sack or is_fumble
        )
        
        return is_big_play, min(100, significance_score), play_types
    
    def generate_tweet_text(self, play_data, significance_score, play_types):
        """Generate engaging tweet text for a big play"""
        
        team = play_data.get('posteam', 'TEAM')
        opponent = play_data.get('defteam', 'OPP')
        player = play_data.get('player_name', 'Player')
        yards = play_data.get('yards_gained', 0)
        epa = play_data.get('epa', 0)
        wp_change = play_data.get('wp_change', 0)
        quarter = play_data.get('quarter', 1)
        time_remaining = play_data.get('time_remaining', '15:00')
        
        # Excitement level based on significance
        if significance_score >= 80:
            excitement = "🔥🔥🔥 MASSIVE PLAY ALERT! "
        elif significance_score >= 60:
            excitement = "🚨 BIG PLAY! "
        elif significance_score >= 40:
            excitement = "⚡ HIGHLIGHT REEL! "
        else:
            excitement = "📈 Notable play: "
        
        # Generate context-specific text
        if 'touchdown' in play_types:
            if yards >= 50:
                action = f"{player} takes it {yards} yards to the HOUSE!"
            else:
                action = f"{player} punches it in for the TD!"
        elif 'interception' in play_types:
            action = f"{player} with the PICK! Game-changing turnover!"
        elif 'sack' in play_types:
            action = f"{player} brings down the QB for a {abs(yards)}-yard loss!"
        elif yards >= 40:
            action = f"{player} explodes for {yards} yards!"
        elif yards >= 20:
            action = f"{player} breaks free for {yards} yards!"
        else:
            action = f"{player} makes the play!"
        
        # Add analytics context
        analytics_text = []
        if abs(epa) >= 0.5:
            analytics_text.append(f"EPA: {epa:+.1f}")
        if abs(wp_change) >= 0.10:
            analytics_text.append(f"WP: {wp_change:+.0%}")
        
        analytics_str = " | ".join(analytics_text)
        if analytics_str:
            analytics_str = f"\n📊 {analytics_str}"
        
        # Game context
        context = f"\nQ{quarter} {time_remaining} | {team} vs {opponent}"
        
        # Hashtags for engagement
        hashtags = self.generate_hashtags(team, opponent, play_types)
        
        tweet = f"{excitement}{action}{analytics_str}{context}\n\n{hashtags}"
        
        return tweet[:280]  # Twitter character limit
    
    def generate_hashtags(self, team, opponent, play_types):
        """Generate relevant hashtags for maximum engagement"""
        
        # Team hashtags (common NFL team hashtags)
        team_hashtags = {
            'KC': '#ChiefsKingdom',
            'BUF': '#BillsMafia', 
            'BAL': '#RavensFlock',
            'CIN': '#WhoDey',
            'MIA': '#FinsUp',
            'GB': '#GoPackGo',
            'TB': '#GoBucs',
            'SF': '#FTTB',
            'DAL': '#DallasCowboys',
            'PHI': '#FlyEaglesFly'
        }
        
        hashtags = ['#NFL']
        
        # Add team hashtags
        if team in team_hashtags:
            hashtags.append(team_hashtags[team])
        if opponent in team_hashtags:
            hashtags.append(team_hashtags[opponent])
        
        # Add play-specific hashtags
        if 'touchdown' in play_types:
            hashtags.extend(['#Touchdown', '#SixPoints'])
        if 'interception' in play_types:
            hashtags.extend(['#Interception', '#Turnover'])
        if 'sack' in play_types:
            hashtags.extend(['#Sack', '#Defense'])
        
        # General engagement hashtags
        hashtags.extend(['#NFLAnalytics', '#BigPlay'])
        
        return ' '.join(hashtags[:8])  # Limit hashtags
    
    def create_play_visualization(self, play_data):
        """Create a visual graphic for the big play"""
        
        # Set up the plot style
        plt.style.use('dark_background')
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
        fig.suptitle('🏈 BIG PLAY BREAKDOWN', fontsize=20, fontweight='bold', color='#ff6b35')
        
        # Play details
        team = play_data.get('posteam', 'TEAM')
        yards = play_data.get('yards_gained', 0)
        epa = play_data.get('epa', 0)
        wp_change = play_data.get('wp_change', 0)
        
        # 1. EPA Impact
        ax1.bar(['This Play', 'Avg Play'], [epa, 0.05], 
                color=['#ff6b35' if epa > 0 else '#e53e3e', '#48bb78'])
        ax1.set_title('Expected Points Added', fontweight='bold')
        ax1.set_ylabel('EPA')
        ax1.grid(alpha=0.3)
        
        # 2. Win Probability Change  
        wp_colors = ['#48bb78' if wp_change > 0 else '#e53e3e']
        ax2.bar([team], [abs(wp_change) * 100], color=wp_colors)
        ax2.set_title('Win Probability Impact', fontweight='bold')
        ax2.set_ylabel('WP Change (%)')
        ax2.grid(alpha=0.3)
        
        # 3. Yards Gained
        yard_ranges = ['0-5', '6-15', '16-25', '26+']
        yard_counts = [15, 45, 25, 15]  # Sample distribution
        current_range = '26+' if yards >= 26 else '16-25' if yards >= 16 else '6-15' if yards >= 6 else '0-5'
        
        colors = ['#ff6b35' if r == current_range else '#4a5568' for r in yard_ranges]
        ax3.bar(yard_ranges, yard_counts, color=colors)
        ax3.set_title(f'Play Distance: {yards} yards', fontweight='bold')
        ax3.set_ylabel('Frequency (%)')
        ax3.grid(alpha=0.3)
        
        # 4. Team Performance
        team_epa_data = [0.15, 0.22, 0.18, 0.25]  # Sample quarterly data
        quarters = ['Q1', 'Q2', 'Q3', 'Q4']
        ax4.plot(quarters, team_epa_data, marker='o', linewidth=3, 
                color='#48bb78', markersize=8)
        ax4.set_title(f'{team} EPA Trend', fontweight='bold')
        ax4.set_ylabel('EPA per Play')
        ax4.grid(alpha=0.3)
        
        # Adjust layout and styling
        plt.tight_layout()
        
        # Save to bytes for Twitter upload
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight',
                   facecolor='#1a1a2e', edgecolor='none')
        img_buffer.seek(0)
        plt.close()
        
        return img_buffer
    
    def tweet_big_play(self, play_data):
        """Tweet about a big play with text and visual"""
        
        is_big_play, significance_score, play_types = self.detect_big_play(play_data)
        
        if not is_big_play:
            return False
        
        try:
            # Generate tweet content
            tweet_text = self.generate_tweet_text(play_data, significance_score, play_types)
            
            # Create visualization
            img_buffer = self.create_play_visualization(play_data)
            
            # Tweet (simulated for now)
            if self.twitter_api:
                # Upload image
                media = self.twitter_api.media_upload(img_buffer)
                
                # Send tweet with image
                response = self.twitter_api.create_tweet(
                    text=tweet_text,
                    media_ids=[media.media_id]
                )
                
                print(f"✅ Tweet sent successfully! ID: {response.data['id']}")
                
            else:
                # Simulation mode
                print("🐦 SIMULATED TWEET:")
                print("=" * 50)
                print(tweet_text)
                print("=" * 50)
                print(f"📊 Significance Score: {significance_score:.1f}/100")
                print(f"🎯 Play Types: {', '.join(play_types) if play_types else 'Standard big play'}")
                print(f"📈 [Visual chart would be attached]")
                print()
            
            return True
            
        except Exception as e:
            print(f"❌ Error tweeting big play: {e}")
            return False
    
    def track_prediction_accuracy(self, prediction, actual_result):
        """Track how accurate our predictions are"""
        
        predicted_play = prediction.get('primary_play', '').lower()
        actual_play = actual_result.get('play_type', '').lower()
        
        # Simple matching logic (can be made more sophisticated)
        is_correct = (
            ('pass' in predicted_play and 'pass' in actual_play) or
            ('run' in predicted_play and 'run' in actual_play)
        )
        
        self.prediction_accuracy['total'] += 1
        if is_correct:
            self.prediction_accuracy['correct'] += 1
        
        accuracy_rate = self.prediction_accuracy['correct'] / self.prediction_accuracy['total']
        
        # Tweet accuracy updates weekly
        if self.prediction_accuracy['total'] % 50 == 0:  # Every 50 predictions
            self.tweet_accuracy_update(accuracy_rate)
    
    def tweet_accuracy_update(self, accuracy_rate):
        """Tweet about prediction accuracy"""
        
        total_predictions = self.prediction_accuracy['total']
        
        if accuracy_rate >= 0.75:
            emoji = "🔥"
            descriptor = "ON FIRE"
        elif accuracy_rate >= 0.65:
            emoji = "🎯"
            descriptor = "SOLID"
        elif accuracy_rate >= 0.55:
            emoji = "📈"
            descriptor = "IMPROVING"
        else:
            emoji = "🔧"
            descriptor = "ADJUSTING"
        
        tweet_text = f"{emoji} PREDICTION UPDATE {emoji}\n\n" \
                    f"Model accuracy over last {total_predictions} predictions:\n" \
                    f"📊 {accuracy_rate:.1%} - {descriptor}!\n\n" \
                    f"Our AI continues to learn and improve with every game.\n" \
                    f"#NFLAnalytics #MachineLearning #NFL"
        
        print("🎯 ACCURACY UPDATE TWEET:")
        print("=" * 40)
        print(tweet_text)
        print("=" * 40)
    
    def start_game_thread(self, game_info):
        """Start a live game thread"""
        
        home_team = game_info.get('home_team')
        away_team = game_info.get('away_team')
        game_id = f"{away_team}_{home_team}"
        
        thread_tweet = f"🏈 LIVE GAME THREAD 🏈\n\n" \
                      f"{away_team} @ {home_team}\n\n" \
                      f"Follow along for real-time analytics:\n" \
                      f"📊 EPA tracking\n" \
                      f"🎯 Win probability updates\n" \
                      f"🔥 Big play alerts\n\n" \
                      f"#NFL #{away_team}vs{home_team}"
        
        self.game_threads[game_id] = {
            'start_time': datetime.now(),
            'tweet_count': 0,
            'big_plays': []
        }
        
        print("🧵 GAME THREAD START:")
        print("=" * 40)
        print(thread_tweet)
        print("=" * 40)
    
    def simulate_live_game(self):
        """Simulate monitoring a live game with big play detection"""
        
        print("🏈 Starting Live Game Simulation...")
        print("🤖 Monitoring for big plays...")
        print()
        
        # Sample big plays to simulate
        sample_plays = [
            {
                'posteam': 'KC',
                'defteam': 'BUF', 
                'player_name': 'Patrick Mahomes',
                'yards_gained': 34,
                'epa': 2.1,
                'wp_change': 0.18,
                'touchdown': False,
                'interception': False,
                'quarter': 2,
                'time_remaining': '8:43'
            },
            {
                'posteam': 'BUF',
                'defteam': 'KC',
                'player_name': 'Matt Milano', 
                'yards_gained': 0,
                'epa': 1.8,
                'wp_change': -0.22,
                'touchdown': False,
                'interception': True,
                'quarter': 3,
                'time_remaining': '5:17'
            },
            {
                'posteam': 'KC', 
                'defteam': 'BUF',
                'player_name': 'Travis Kelce',
                'yards_gained': 12,
                'epa': 1.2,
                'wp_change': 0.15,
                'touchdown': True,
                'interception': False,
                'quarter': 4,
                'time_remaining': '2:31'
            }
        ]
        
        for i, play in enumerate(sample_plays, 1):
            print(f"⚡ Processing Play #{i}...")
            time.sleep(2)  # Simulate real-time delay
            
            self.tweet_big_play(play)
            time.sleep(1)
        
        print("🏁 Game simulation complete!")

def main():
    """Main function to demonstrate the Twitter bot"""
    
    bot = NFLTwitterBot()
    
    print("🤖 NFL Twitter Bot Ready!")
    print("🎯 Features:")
    print("   • Big play detection using EPA and Win Probability") 
    print("   • Automated tweet generation with context")
    print("   • Visual analytics charts")
    print("   • Prediction accuracy tracking")
    print("   • Live game threads")
    print()
    
    # Demonstrate game simulation
    bot.simulate_live_game()
    
    # Demonstrate accuracy tracking
    print("\n📈 Demonstrating prediction accuracy tracking...")
    sample_prediction = {'primary_play': 'Pass to Kelce'}
    sample_result = {'play_type': 'pass'}
    bot.track_prediction_accuracy(sample_prediction, sample_result)

if __name__ == "__main__":
    main()