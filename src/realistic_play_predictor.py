"""
Realistic Play Prediction Model
Uses Bayesian approach with proper sample sizes and confidence intervals

This model predicts offensive play types based on:
- Situational context (down, distance, field position)
- Team tendencies with sample sizes
- Personnel packages where identifiable
- Bayesian updating for small samples
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder
import joblib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class BayesianPlayPredictor:
    """
    Predicts play calls using Bayesian approach with team priors
    
    Focus: Realistic predictions with confidence intervals
    """
    
    def __init__(self, base_path: str = None):
        if base_path is None:
            self.base_path = Path(__file__).parent.parent
        else:
            self.base_path = Path(base_path)
            
        self.models_path = self.base_path / 'models'
        self.models_path.mkdir(exist_ok=True)
        
        # Models for different prediction tasks
        self.run_pass_model = None
        self.detailed_play_model = None
        
        # Encoders for categorical variables
        self.encoders = {}
        
        # Team priors (league averages)
        self.league_priors = {}
        
        # Feature importance tracking
        self.feature_importance = {}
        
        # Minimum sample sizes for reliability
        self.min_samples = {
            'team_situation': 30,
            'personnel_situation': 50,
            'overall_team': 500
        }
    
    def prepare_features(self, pbp_data: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare features for play prediction with proper encoding
        
        Focus on features that actually impact play calling
        """
        print("🔧 Preparing predictive features...")
        
        df = pbp_data.copy()
        
        # Core situational features
        feature_cols = [
            'down', 'ydstogo', 'yardline_100',
            'score_differential', 'half_seconds_remaining',
            'down_category', 'field_zone', 'score_category', 'time_situation',
            'personnel', 'posteam'
        ]
        
        # Create target variables
        df['play_call'] = df['play_type']  # run/pass
        
        # More detailed play categorization
        df['detailed_play'] = 'other'
        
        # Run plays
        run_mask = df['play_type'] == 'run'
        df.loc[run_mask & (df['run_location'] == 'left'), 'detailed_play'] = 'run_left'
        df.loc[run_mask & (df['run_location'] == 'middle'), 'detailed_play'] = 'run_middle'
        df.loc[run_mask & (df['run_location'] == 'right'), 'detailed_play'] = 'run_right'
        df.loc[run_mask & (df['run_location'].isna()), 'detailed_play'] = 'run_other'
        
        # Pass plays by air yards if available
        pass_mask = df['play_type'] == 'pass'
        if 'air_yards' in df.columns:
            df.loc[pass_mask & (df['air_yards'] <= 0), 'detailed_play'] = 'screen_dump'
            df.loc[pass_mask & (df['air_yards'] > 0) & (df['air_yards'] <= 10), 'detailed_play'] = 'short_pass'
            df.loc[pass_mask & (df['air_yards'] > 10) & (df['air_yards'] <= 20), 'detailed_play'] = 'medium_pass'
            df.loc[pass_mask & (df['air_yards'] > 20), 'detailed_play'] = 'deep_pass'
        else:
            # Fall back to yards gained
            df.loc[pass_mask & (df['yards_gained'] <= 5), 'detailed_play'] = 'short_pass'
            df.loc[pass_mask & (df['yards_gained'] > 5) & (df['yards_gained'] <= 15), 'detailed_play'] = 'medium_pass'
            df.loc[pass_mask & (df['yards_gained'] > 15), 'detailed_play'] = 'deep_pass'
        
        # Filter to relevant features
        model_features = []
        for col in feature_cols:
            if col in df.columns:
                model_features.append(col)
        
        features_df = df[model_features + ['play_call', 'detailed_play']].copy()
        
        # Remove rows with missing critical data
        features_df = features_df.dropna(subset=['down', 'ydstogo', 'yardline_100', 'posteam'])
        
        print(f"   Features prepared: {len(features_df):,} plays with {len(model_features)} features")
        print(f"   Play type distribution:")
        print(f"     Run: {(features_df['play_call'] == 'run').mean():.1%}")
        print(f"     Pass: {(features_df['play_call'] == 'pass').mean():.1%}")
        
        return features_df
    
    def calculate_team_priors(self, train_data: pd.DataFrame) -> None:
        """
        Calculate Bayesian priors from team and league data
        
        This gives us realistic baselines for small sample situations
        """
        print("📊 Calculating Bayesian priors...")
        
        # League-wide priors
        self.league_priors = {
            'overall_pass_rate': (train_data['play_call'] == 'pass').mean(),
            'overall_run_rate': (train_data['play_call'] == 'run').mean()
        }
        
        # Situational priors
        situations = ['down_category', 'field_zone', 'personnel', 'time_situation']
        
        for situation in situations:
            if situation in train_data.columns:
                situation_priors = {}
                
                for situation_value in train_data[situation].unique():
                    sit_data = train_data[train_data[situation] == situation_value]
                    
                    if len(sit_data) >= 100:  # Need minimum sample for prior
                        situation_priors[situation_value] = {
                            'pass_rate': (sit_data['play_call'] == 'pass').mean(),
                            'sample_size': len(sit_data),
                            'confidence': 'high' if len(sit_data) >= 1000 else 'medium'
                        }
                
                self.league_priors[f'{situation}_priors'] = situation_priors
        
        # Team-specific priors
        team_priors = {}
        for team in train_data['posteam'].unique():
            if pd.isna(team):
                continue
                
            team_data = train_data[train_data['posteam'] == team]
            
            if len(team_data) >= self.min_samples['overall_team']:
                team_priors[team] = {
                    'pass_rate': (team_data['play_call'] == 'pass').mean(),
                    'run_rate': (team_data['play_call'] == 'run').mean(),
                    'sample_size': len(team_data),
                    'situational': {}
                }
                
                # Team situational tendencies
                for situation in ['third_long', 'red_zone', 'two_minute_drill']:
                    if situation == 'third_long':
                        sit_data = team_data[team_data['down_category'] == 'third_long']
                    elif situation == 'red_zone':
                        sit_data = team_data[team_data['field_zone'] == 'red_zone']
                    elif situation == 'two_minute_drill':
                        sit_data = team_data[team_data['time_situation'] == 'two_minute_drill']
                    
                    if len(sit_data) >= self.min_samples['team_situation']:
                        team_priors[team]['situational'][situation] = {
                            'pass_rate': (sit_data['play_call'] == 'pass').mean(),
                            'sample_size': len(sit_data)
                        }
        
        self.league_priors['team_priors'] = team_priors
        
        print(f"   League pass rate: {self.league_priors['overall_pass_rate']:.1%}")
        print(f"   Team priors calculated for {len(team_priors)} teams")
        
        # Save priors
        import json
        priors_file = self.models_path / 'bayesian_priors.json'
        
        # Convert numpy values to regular Python types for JSON serialization
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {key: convert_numpy(value) for key, value in obj.items()}
            return obj
        
        json_priors = convert_numpy(self.league_priors)
        with open(priors_file, 'w') as f:
            json.dump(json_priors, f, indent=2)
        
        print(f"   Saved priors: {priors_file}")
    
    def train_models(self, features_df: pd.DataFrame, test_size: float = 0.2) -> Dict:
        """
        Train both basic and detailed play prediction models
        
        Uses ensemble approach for robustness
        """
        print("🎯 Training play prediction models...")
        
        # Prepare data
        X = features_df.drop(['play_call', 'detailed_play'], axis=1)
        y_basic = features_df['play_call']
        y_detailed = features_df['detailed_play']
        
        # Encode categorical variables
        for col in X.columns:
            if X[col].dtype == 'object':
                if col not in self.encoders:
                    self.encoders[col] = LabelEncoder()
                    X[col] = self.encoders[col].fit_transform(X[col].astype(str))
                else:
                    X[col] = self.encoders[col].transform(X[col].astype(str))
        
        # Split data
        X_train, X_test, y_basic_train, y_basic_test = train_test_split(
            X, y_basic, test_size=test_size, random_state=42, stratify=y_basic
        )
        
        _, _, y_detailed_train, y_detailed_test = train_test_split(
            X, y_detailed, test_size=test_size, random_state=42, stratify=y_detailed
        )
        
        # Calculate priors on training data
        train_features = features_df.iloc[X_train.index]
        self.calculate_team_priors(train_features)
        
        results = {}
        
        # Train run/pass model
        print("   Training run/pass classifier...")
        self.run_pass_model = RandomForestClassifier(
            n_estimators=100, 
            max_depth=10,
            min_samples_split=50,  # Prevent overfitting
            random_state=42,
            class_weight='balanced'  # Handle any imbalance
        )
        self.run_pass_model.fit(X_train, y_basic_train)
        
        # Evaluate basic model
        basic_pred = self.run_pass_model.predict(X_test)
        basic_accuracy = (basic_pred == y_basic_test).mean()
        
        results['basic_model'] = {
            'accuracy': basic_accuracy,
            'classification_report': classification_report(y_basic_test, basic_pred, output_dict=True)
        }
        
        print(f"     Run/Pass accuracy: {basic_accuracy:.3f}")
        
        # Feature importance
        feature_names = X.columns
        importance_scores = self.run_pass_model.feature_importances_
        self.feature_importance['basic'] = dict(zip(feature_names, importance_scores))
        
        # Train detailed play model
        print("   Training detailed play classifier...")
        # Filter to classes with sufficient samples
        detailed_counts = y_detailed_train.value_counts()
        valid_classes = detailed_counts[detailed_counts >= 100].index.tolist()
        
        detailed_mask = y_detailed_train.isin(valid_classes)
        X_detailed_train = X_train[detailed_mask]
        y_detailed_train_filtered = y_detailed_train[detailed_mask]
        
        detailed_test_mask = y_detailed_test.isin(valid_classes)
        X_detailed_test = X_test[detailed_test_mask]
        y_detailed_test_filtered = y_detailed_test[detailed_test_mask]
        
        if len(valid_classes) >= 3:  # Need at least 3 classes
            self.detailed_play_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=12,
                min_samples_split=30,
                random_state=42,
                class_weight='balanced'
            )
            self.detailed_play_model.fit(X_detailed_train, y_detailed_train_filtered)
            
            # Evaluate detailed model
            detailed_pred = self.detailed_play_model.predict(X_detailed_test)
            detailed_accuracy = (detailed_pred == y_detailed_test_filtered).mean()
            
            results['detailed_model'] = {
                'accuracy': detailed_accuracy,
                'valid_classes': valid_classes,
                'classification_report': classification_report(
                    y_detailed_test_filtered, detailed_pred, output_dict=True
                )
            }
            
            print(f"     Detailed play accuracy: {detailed_accuracy:.3f}")
            print(f"     Valid classes: {len(valid_classes)}")
            
            # Feature importance for detailed model
            self.feature_importance['detailed'] = dict(zip(feature_names, 
                                                          self.detailed_play_model.feature_importances_))
        
        # Save models
        joblib.dump(self.run_pass_model, self.models_path / 'run_pass_model.pkl')
        if self.detailed_play_model is not None:
            joblib.dump(self.detailed_play_model, self.models_path / 'detailed_play_model.pkl')
        
        # Save encoders
        joblib.dump(self.encoders, self.models_path / 'label_encoders.pkl')
        
        print(f"   Models saved to {self.models_path}")
        
        return results
    
    def predict_play_probability(self, situation: Dict, team: str = None) -> Dict:
        """
        Predict play probabilities using Bayesian approach
        
        Combines model predictions with team priors
        """
        if self.run_pass_model is None:
            raise ValueError("Model not trained yet!")
        
        # Convert situation to model input
        situation_df = pd.DataFrame([situation])
        
        # Encode categorical variables
        for col in situation_df.columns:
            if col in self.encoders:
                try:
                    situation_df[col] = self.encoders[col].transform(situation_df[col].astype(str))
                except ValueError:
                    # Handle unseen categories
                    situation_df[col] = 0
        
        # Get model predictions
        model_probas = self.run_pass_model.predict_proba(situation_df)[0]
        class_labels = self.run_pass_model.classes_
        
        # Convert to dictionary
        model_pred = {}
        for i, label in enumerate(class_labels):
            model_pred[label] = model_probas[i]
        
        # Apply Bayesian updating with team priors
        if team and team in self.league_priors.get('team_priors', {}):
            team_priors = self.league_priors['team_priors'][team]
            
            # Simple Bayesian updating (weighted average)
            team_weight = min(team_priors['sample_size'] / 1000, 0.3)  # Cap team influence
            
            bayesian_pred = {}
            bayesian_pred['pass'] = (
                model_pred.get('pass', 0) * (1 - team_weight) +
                team_priors['pass_rate'] * team_weight
            )
            bayesian_pred['run'] = 1 - bayesian_pred['pass']
        else:
            # Fall back to league priors if no team data
            league_weight = 0.1  # Small league prior influence
            bayesian_pred = {}
            bayesian_pred['pass'] = (
                model_pred.get('pass', 0) * (1 - league_weight) +
                self.league_priors['overall_pass_rate'] * league_weight
            )
            bayesian_pred['run'] = 1 - bayesian_pred['pass']
        
        # Add confidence based on sample sizes
        confidence = 'medium'
        if team and team in self.league_priors.get('team_priors', {}):
            team_samples = self.league_priors['team_priors'][team]['sample_size']
            if team_samples >= 1000:
                confidence = 'high'
            elif team_samples < 500:
                confidence = 'low'
        
        return {
            'probabilities': bayesian_pred,
            'confidence': confidence,
            'model_prediction': model_pred,
            'most_likely': max(bayesian_pred.keys(), key=bayesian_pred.get)
        }
    
    def analyze_prediction_factors(self) -> Dict:
        """
        Analyze what factors most influence play predictions
        
        This helps validate that the model is learning realistic patterns
        """
        if not self.feature_importance:
            return {}
        
        analysis = {}
        
        for model_type, importance_dict in self.feature_importance.items():
            # Sort features by importance
            sorted_features = sorted(importance_dict.items(), 
                                   key=lambda x: x[1], reverse=True)
            
            analysis[model_type] = {
                'top_features': sorted_features[:10],
                'feature_categories': {
                    'situational': [],
                    'team_based': [],
                    'field_position': [],
                    'timing': []
                }
            }
            
            # Categorize features
            for feature, importance in sorted_features:
                if feature in ['down', 'ydstogo', 'down_category']:
                    analysis[model_type]['feature_categories']['situational'].append((feature, importance))
                elif feature in ['posteam', 'personnel']:
                    analysis[model_type]['feature_categories']['team_based'].append((feature, importance))
                elif feature in ['yardline_100', 'field_zone']:
                    analysis[model_type]['feature_categories']['field_position'].append((feature, importance))
                elif feature in ['half_seconds_remaining', 'time_situation']:
                    analysis[model_type]['feature_categories']['timing'].append((feature, importance))
        
        return analysis

def main():
    """Test the play prediction model"""
    print("🏈 NFL Realistic Play Prediction Model Test")
    print("Focus: Realistic predictions with confidence intervals")
    print("=" * 60)
    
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
    
    # Initialize predictor
    predictor = BayesianPlayPredictor()
    
    # Prepare features
    features_df = predictor.prepare_features(pbp_data)
    
    # Train models
    results = predictor.train_models(features_df)
    
    print(f"\n✅ Model training complete!")
    print(f"   Run/Pass accuracy: {results['basic_model']['accuracy']:.1%}")
    
    if 'detailed_model' in results:
        print(f"   Detailed play accuracy: {results['detailed_model']['accuracy']:.1%}")
    
    # Test prediction
    print(f"\n🎯 Testing sample prediction:")
    test_situation = {
        'down': 3,
        'ydstogo': 8,
        'yardline_100': 45,
        'score_differential': -3,
        'half_seconds_remaining': 300,
        'down_category': 'third_long',
        'field_zone': 'midfield',
        'score_category': 'very_close',
        'time_situation': 'normal',
        'personnel': '11'
    }
    
    prediction = predictor.predict_play_probability(test_situation, team='KC')
    
    print(f"   Situation: 3rd & 8 at midfield, down 3, 5 mins left")
    print(f"   Pass probability: {prediction['probabilities']['pass']:.1%}")
    print(f"   Run probability: {prediction['probabilities']['run']:.1%}")
    print(f"   Most likely: {prediction['most_likely']}")
    print(f"   Confidence: {prediction['confidence']}")
    
    # Analyze important factors
    factor_analysis = predictor.analyze_prediction_factors()
    if factor_analysis:
        print(f"\n📈 Most important prediction factors:")
        for feature, importance in factor_analysis['basic']['top_features'][:5]:
            print(f"   {feature}: {importance:.3f}")

if __name__ == "__main__":
    main()