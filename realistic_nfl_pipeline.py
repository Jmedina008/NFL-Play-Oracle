"""
Realistic NFL Analytics Pipeline
Complete end-to-end system focused on measurable metrics with proper statistical rigor

This pipeline orchestrates:
1. Data collection with realistic expectations
2. Play prediction using Bayesian methods
3. Defensive success evaluation using EPA
4. Integrated analysis with confidence intervals

Focus: What we can actually measure and validate
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import warnings
warnings.filterwarnings('ignore')

# Add src directory to path
sys.path.append(str(Path(__file__).parent / 'src'))

from realistic_nfl_collector import RealisticNFLCollector
from realistic_play_predictor import BayesianPlayPredictor
from defensive_success_evaluator import DefensiveSuccessEvaluator

class RealisticNFLPipeline:
    """
    Complete realistic NFL analytics pipeline
    
    Combines data collection, play prediction, and defensive analysis
    with proper statistical rigor and confidence intervals
    """
    
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.data_path = self.base_path / 'data'
        self.results_path = self.base_path / 'results'
        self.results_path.mkdir(exist_ok=True)
        
        # Components
        self.collector = RealisticNFLCollector()
        self.play_predictor = BayesianPlayPredictor()
        self.defense_evaluator = DefensiveSuccessEvaluator()
        
        # Pipeline data
        self.pbp_data = None
        self.team_tendencies = None
        self.defensive_stats = None
        
        # Analysis results
        self.prediction_results = None
        self.defensive_results = None
        self.integrated_insights = None
    
    def run_complete_pipeline(self, seasons: list = None, run_data_collection: bool = True):
        """
        Run the complete realistic NFL analytics pipeline
        
        This is the main entry point that orchestrates everything
        """
        print("🏈 Realistic NFL Analytics Pipeline")
        print("Focus: Measurable metrics with statistical confidence")
        print("=" * 70)
        
        # Step 1: Data Collection
        if run_data_collection:
            print("\n📊 STEP 1: Data Collection")
            print("-" * 40)
            self.collect_data(seasons)
        else:
            print("\n📊 STEP 1: Loading Existing Data")
            print("-" * 40)
            self.load_existing_data()
        
        if self.pbp_data is None or self.pbp_data.empty:
            print("❌ No data available. Pipeline cannot continue.")
            return
        
        # Step 2: Play Prediction Modeling
        print("\n🎯 STEP 2: Play Prediction Modeling")
        print("-" * 40)
        self.build_play_prediction_models()
        
        # Step 3: Defensive Success Analysis
        print("\n🛡️ STEP 3: Defensive Success Analysis")
        print("-" * 40)
        self.analyze_defensive_success()
        
        # Step 4: Integrated Analysis
        print("\n🔍 STEP 4: Integrated Analysis")
        print("-" * 40)
        self.perform_integrated_analysis()
        
        # Step 5: Generate Insights
        print("\n📋 STEP 5: Generating Actionable Insights")
        print("-" * 40)
        self.generate_insights()
        
        print("\n✅ Pipeline Complete!")
        self.save_pipeline_results()
    
    def collect_data(self, seasons: list = None):
        """Step 1: Collect realistic NFL data"""
        if seasons is None:
            seasons = [2021, 2022, 2023]  # 3 seasons for good sample size
        
        # Collect main play-by-play data
        self.pbp_data = self.collector.collect_play_by_play_data(seasons)
        
        if self.pbp_data.empty:
            print("❌ Failed to collect play-by-play data")
            return
        
        # Calculate team tendencies
        self.team_tendencies = self.collector.calculate_team_tendencies(self.pbp_data)
        
        # Analyze matchups
        self.collector.analyze_matchup_success_rates(self.pbp_data)
        
        print(f"✅ Data collection complete: {len(self.pbp_data):,} plays from {seasons}")
    
    def load_existing_data(self):
        """Load existing processed data if available"""
        data_files = list((self.data_path / 'processed').glob('realistic_pbp_*.csv'))
        
        if data_files:
            print(f"📂 Loading existing data: {data_files[0]}")
            self.pbp_data = pd.read_csv(data_files[0])
            
            # Load team tendencies if available
            tendencies_file = self.data_path / 'processed' / 'team_tendencies.csv'
            if tendencies_file.exists():
                self.team_tendencies = pd.read_csv(tendencies_file)
            
            print(f"✅ Loaded {len(self.pbp_data):,} plays")
        else:
            print("❌ No existing processed data found")
    
    def build_play_prediction_models(self):
        """Step 2: Build realistic play prediction models"""
        if self.pbp_data is None:
            print("❌ No data available for modeling")
            return
        
        # Prepare features for modeling
        features_df = self.play_predictor.prepare_features(self.pbp_data)
        
        if features_df.empty:
            print("❌ Failed to prepare features for modeling")
            return
        
        # Train prediction models
        self.prediction_results = self.play_predictor.train_models(features_df)
        
        print(f"✅ Play prediction models trained")
        if 'basic_model' in self.prediction_results:
            print(f"   Run/Pass accuracy: {self.prediction_results['basic_model']['accuracy']:.1%}")
        
        if 'detailed_model' in self.prediction_results:
            print(f"   Detailed play accuracy: {self.prediction_results['detailed_model']['accuracy']:.1%}")
    
    def analyze_defensive_success(self):
        """Step 3: Analyze defensive success using EPA metrics"""
        if self.pbp_data is None:
            print("❌ No data available for defensive analysis")
            return
        
        # Prepare defensive data
        defense_data = self.defense_evaluator.prepare_defensive_data(self.pbp_data)
        
        # Calculate baselines
        self.defense_evaluator.calculate_defensive_baselines(defense_data)
        
        # Evaluate team defenses
        self.defensive_stats = self.defense_evaluator.evaluate_team_defenses(defense_data)
        
        # Train defensive prediction models
        self.defensive_results = self.defense_evaluator.train_defensive_prediction_models(defense_data)
        
        print(f"✅ Defensive analysis complete")
        print(f"   Analyzed {len(self.defensive_stats)} team defenses")
        
        if self.defensive_results and 'epa_model' in self.defensive_results:
            print(f"   Defensive EPA model R²: {self.defensive_results['epa_model']['r2_score']:.3f}")
    
    def perform_integrated_analysis(self):
        """Step 4: Integrate offensive and defensive insights"""
        if self.team_tendencies is None or self.defensive_stats is None:
            print("❌ Missing data for integrated analysis")
            return
        
        print("🔗 Performing integrated offense-defense analysis...")
        
        integrated_data = []
        
        # For each team, combine offensive and defensive metrics
        all_teams = set()
        if self.team_tendencies is not None:
            all_teams.update(self.team_tendencies['team'].unique())
        if self.defensive_stats is not None:
            all_teams.update(self.defensive_stats['defense_team'].unique())
        
        for team in all_teams:
            if pd.isna(team):
                continue
            
            team_analysis = {'team': team}
            
            # Offensive metrics
            offense_data = self.team_tendencies[self.team_tendencies['team'] == team]
            if not offense_data.empty:
                offense = offense_data.iloc[0]
                team_analysis.update({\n                    'off_total_plays': offense.get('total_plays', 0),\n                    'off_pass_rate': offense.get('pass_rate', 0),\n                    'off_epa_per_play': offense.get('epa_per_play', 0),\n                    'off_success_rate': offense.get('success_rate', 0),\n                    'off_explosive_rate': offense.get('explosive_rate', 0)\n                })\n            \n            # Defensive metrics\n            defense_data = self.defensive_stats[self.defensive_stats['defense_team'] == team]\n            if not defense_data.empty:\n                defense = defense_data.iloc[0]\n                team_analysis.update({\n                    'def_total_plays': defense.get('total_plays_faced', 0),\n                    'def_epa_allowed': defense.get('epa_allowed_per_play', 0),\n                    'def_success_allowed': defense.get('success_rate_allowed', 0),\n                    'def_explosive_allowed': defense.get('explosive_rate_allowed', 0),\n                    'def_rank': defense.get('epa_rank', 0)\n                })\n            \n            # Calculate team efficiency metrics\n            if 'off_epa_per_play' in team_analysis and 'def_epa_allowed' in team_analysis:\n                team_analysis['net_epa'] = team_analysis.get('off_epa_per_play', 0) - team_analysis.get('def_epa_allowed', 0)\n                team_analysis['team_efficiency'] = 'high' if team_analysis['net_epa'] > 0.1 else 'low' if team_analysis['net_epa'] < -0.1 else 'average'\n            \n            integrated_data.append(team_analysis)\n        \n        self.integrated_insights = pd.DataFrame(integrated_data)\n        \n        print(f\"✅ Integrated analysis complete for {len(self.integrated_insights)} teams\")\n        \n        # Save integrated results\n        output_file = self.results_path / 'integrated_team_analysis.csv'\n        self.integrated_insights.to_csv(output_file, index=False)\n        print(f\"   Saved: {output_file}\")\n    \n    def generate_insights(self):\n        \"\"\"Step 5: Generate actionable insights from the analysis\"\"\"\n        print(\"📝 Generating actionable insights...\")\n        \n        insights = {}\n        \n        # Team rankings and efficiency\n        if self.integrated_insights is not None and not self.integrated_insights.empty:\n            # Best overall teams (offense + defense)\n            if 'net_epa' in self.integrated_insights.columns:\n                top_teams = self.integrated_insights.nlargest(5, 'net_epa')\n                insights['top_teams'] = [\n                    {\n                        'team': row['team'],\n                        'net_epa': row.get('net_epa', 0),\n                        'off_epa': row.get('off_epa_per_play', 0),\n                        'def_epa': row.get('def_epa_allowed', 0)\n                    }\n                    for _, row in top_teams.iterrows()\n                ]\n        \n        # Play prediction insights\n        if self.play_predictor.feature_importance:\n            feature_analysis = self.play_predictor.analyze_prediction_factors()\n            if feature_analysis and 'basic' in feature_analysis:\n                insights['key_prediction_factors'] = feature_analysis['basic']['top_features'][:5]\n        \n        # Defensive insights\n        if self.defensive_stats is not None and not self.defensive_stats.empty:\n            # Best defenses\n            top_defenses = self.defensive_stats.nsmallest(5, 'epa_allowed_per_play')\n            insights['top_defenses'] = [\n                {\n                    'team': row['defense_team'],\n                    'epa_allowed': row['epa_allowed_per_play'],\n                    'vs_league': row.get('epa_vs_league', 0),\n                    'confidence': row.get('confidence', 'unknown')\n                }\n                for _, row in top_defenses.iterrows()\n            ]\n        \n        # Situational insights\n        matchup_file = self.data_path / 'processed' / 'realistic_matchups.csv'\n        if matchup_file.exists():\n            matchups_df = pd.read_csv(matchup_file)\n            # Most reliable situational insights (highest sample sizes)\n            reliable_matchups = matchups_df.nlargest(3, 'total_plays')\n            insights['reliable_situations'] = [\n                {\n                    'situation': row['matchup_type'],\n                    'success_rate': row['offensive_success_rate'],\n                    'sample_size': row['total_plays'],\n                    'confidence': row.get('confidence_level', 'unknown')\n                }\n                for _, row in reliable_matchups.iterrows()\n            ]\n        \n        # Print key insights\n        print(\"\\n🎯 KEY INSIGHTS:\")\n        \n        if 'top_teams' in insights:\n            print(\"\\n📊 Top 5 Most Efficient Teams (Net EPA):\")\n            for i, team in enumerate(insights['top_teams'], 1):\n                print(f\"   {i}. {team['team']}: {team['net_epa']:.3f} net EPA\")\n        \n        if 'top_defenses' in insights:\n            print(\"\\n🛡️ Top 5 Defenses (EPA Allowed):\")\n            for i, defense in enumerate(insights['top_defenses'], 1):\n                print(f\"   {i}. {defense['team']}: {defense['epa_allowed']:.3f} EPA/play ({defense['confidence']} confidence)\")\n        \n        if 'key_prediction_factors' in insights:\n            print(\"\\n🎯 Most Important Play Prediction Factors:\")\n            for factor, importance in insights['key_prediction_factors']:\n                print(f\"   {factor}: {importance:.3f}\")\n        \n        if 'reliable_situations' in insights:\n            print(\"\\n📈 Most Reliable Situational Insights:\")\n            for situation in insights['reliable_situations']:\n                print(f\"   {situation['situation']}: {situation['success_rate']:.1%} success ({situation['sample_size']} plays)\")\n        \n        # Save insights\n        import json\n        insights_file = self.results_path / 'actionable_insights.json'\n        \n        # Convert numpy types for JSON serialization\n        def convert_for_json(obj):\n            if isinstance(obj, (np.integer, np.int64)):\n                return int(obj)\n            elif isinstance(obj, (np.floating, np.float64)):\n                return float(obj)\n            elif isinstance(obj, np.ndarray):\n                return obj.tolist()\n            elif pd.isna(obj):\n                return None\n            return obj\n        \n        json_insights = json.loads(json.dumps(insights, default=convert_for_json))\n        \n        with open(insights_file, 'w') as f:\n            json.dump(json_insights, f, indent=2)\n        \n        print(f\"\\n💾 Insights saved to: {insights_file}\")\n        \n        return insights\n    \n    def save_pipeline_results(self):\n        \"\"\"Save all pipeline results and metadata\"\"\"\n        results_summary = {\n            'pipeline_version': 'realistic_v1.0',\n            'data_summary': {\n                'total_plays': len(self.pbp_data) if self.pbp_data is not None else 0,\n                'teams_analyzed': len(self.integrated_insights) if self.integrated_insights is not None else 0,\n                'seasons_covered': '2021-2023'  # Default assumption\n            },\n            'model_performance': {},\n            'statistical_confidence': 'high_sample_sizes'\n        }\n        \n        # Add model performance\n        if self.prediction_results:\n            if 'basic_model' in self.prediction_results:\n                results_summary['model_performance']['play_prediction_accuracy'] = self.prediction_results['basic_model']['accuracy']\n            if 'detailed_model' in self.prediction_results:\n                results_summary['model_performance']['detailed_play_accuracy'] = self.prediction_results['detailed_model']['accuracy']\n        \n        if self.defensive_results:\n            if 'epa_model' in self.defensive_results:\n                results_summary['model_performance']['defensive_epa_r2'] = self.defensive_results['epa_model']['r2_score']\n        \n        # Save summary\n        summary_file = self.results_path / 'pipeline_summary.json'\n        with open(summary_file, 'w') as f:\n            json.dump(results_summary, f, indent=2)\n        \n        print(f\"\\n💾 Pipeline summary saved to: {summary_file}\")\n        print(\"\\n📁 All results available in:\", self.results_path)\n        \n        # List all output files\n        output_files = list(self.results_path.glob('*.csv')) + list(self.results_path.glob('*.json'))\n        if output_files:\n            print(\"\\n📋 Output files:\")\n            for file in output_files:\n                print(f\"   - {file.name}\")\n    \n    def test_predictions(self, test_scenarios: list = None):\n        \"\"\"Test the trained models with sample scenarios\"\"\"\n        if not hasattr(self.play_predictor, 'run_pass_model') or self.play_predictor.run_pass_model is None:\n            print(\"❌ Play prediction model not trained yet\")\n            return\n        \n        if test_scenarios is None:\n            test_scenarios = [\n                {\n                    'name': '3rd & Long, Trailing',\n                    'scenario': {\n                        'down': 3, 'ydstogo': 8, 'yardline_100': 45,\n                        'score_differential': -7, 'half_seconds_remaining': 600,\n                        'down_category': 'third_long', 'field_zone': 'midfield',\n                        'score_category': 'losing', 'time_situation': 'normal',\n                        'personnel': '11'\n                    },\n                    'team': 'KC'\n                },\n                {\n                    'name': 'Goal Line, Close Game',\n                    'scenario': {\n                        'down': 2, 'ydstogo': 2, 'yardline_100': 2,\n                        'score_differential': 0, 'half_seconds_remaining': 300,\n                        'down_category': 'second_short', 'field_zone': 'goal_line',\n                        'score_category': 'very_close', 'time_situation': 'normal',\n                        'personnel': '21'\n                    },\n                    'team': 'SF'\n                }\n            ]\n        \n        print(\"\\n🧪 Testing Predictions:\")\n        print(\"-\" * 40)\n        \n        for test in test_scenarios:\n            print(f\"\\n📍 Scenario: {test['name']}\")\n            \n            try:\n                prediction = self.play_predictor.predict_play_probability(\n                    test['scenario'], team=test['team']\n                )\n                \n                print(f\"   Pass: {prediction['probabilities']['pass']:.1%}\")\n                print(f\"   Run: {prediction['probabilities']['run']:.1%}\")\n                print(f\"   Most likely: {prediction['most_likely']}\")\n                print(f\"   Confidence: {prediction['confidence']}\")\n                \n            except Exception as e:\n                print(f\"   ❌ Prediction failed: {e}\")\n\ndef main():\n    \"\"\"Run the complete realistic NFL analytics pipeline\"\"\"\n    pipeline = RealisticNFLPipeline()\n    \n    # Run the complete pipeline\n    pipeline.run_complete_pipeline(\n        seasons=[2021, 2022, 2023],\n        run_data_collection=True  # Set to False to use existing data\n    )\n    \n    # Test predictions with sample scenarios\n    pipeline.test_predictions()\n    \n    print(\"\\n🎉 Realistic NFL Analytics Pipeline Complete!\")\n    print(\"\\nThis pipeline provides:\")\n    print(\"✅ Statistically rigorous analysis\")\n    print(\"✅ Proper confidence intervals\")\n    print(\"✅ Measurable success metrics (EPA-based)\")\n    print(\"✅ Realistic team tendencies\")\n    print(\"✅ Actionable insights with sample sizes\")\n\nif __name__ == \"__main__\":\n    main()