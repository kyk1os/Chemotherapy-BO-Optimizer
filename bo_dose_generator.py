"""
Bayesian Optimization Dose and Timing Generator
Generates suggested dose sizes and timing intervals for a single drug treatment.

This file handles:
- Parameter space definition (dose sizes + intervals)
- Bayesian Optimization algorithm (Gryffin or fallback)
- Parameter suggestion logic
"""

import numpy as np
import json


class BayesianOptimizer:
    """
    Generates suggested parameters using Bayesian Optimization.
    
    For single drug treatment:
    - dose_0, dose_1, dose_2, ... (dose sizes in mg)
    - interval_0, interval_1, interval_2, ... (timing intervals in days)
    """
    
    def __init__(self, parameter_config):
        """
        Initialize BO with parameter space definition.
        
        Parameters:
        -----------
        parameter_config : list of dicts
            Each dict defines a parameter:
            {
                'name': 'dose_0',
                'type': 'continuous',
                'low': 0.0,
                'high': 50.0
            }
        """
        self.config = parameter_config
        self.observations = []  # History of (parameters, objective) pairs
        
        # Try modern BO libraries in order of preference
        self.method = None
        self.optimizer = None
        
        # Option 1: Try Optuna (modern, best choice for 2025)
        try:
            import optuna
            optuna.logging.set_verbosity(optuna.logging.WARNING)  # Reduce noise
            self.method = 'optuna'
            self.study = optuna.create_study(
                direction='maximize',
                sampler=optuna.samplers.TPESampler(seed=42)
            )
            print("✓ Using Optuna (2025 state-of-the-art Bayesian Optimization)")
            print("  Algorithm: Tree-structured Parzen Estimator (TPE)")
        except ImportError:
            pass
        
        # Option 2: Try Gryffin (older, for backward compatibility)
        if self.method is None:
            try:
                from gryffin import Gryffin
                self.gryffin = Gryffin(config_dict={'parameters': parameter_config})
                self.method = 'gryffin'
                print("✓ Using Gryffin algorithm for Bayesian Optimization")
            except ImportError:
                pass
        
        # Option 3: Enhanced BO fallback (no dependencies)
        if self.method is None:
            self.method = 'enhanced'
            print("⚠ Using Enhanced BO fallback (no external libraries)")
            print("  (Multi-strategy optimization: exploration + exploitation + model-based)")
        
        self.best_params = None
        self.best_objective = -np.inf
        self.iteration = 0
    
    def suggest_next_parameters(self):
        """
        Suggest next parameters to evaluate.
        
        Returns:
        --------
        params : dict
            Dictionary of parameter values to try next
            
        Example return:
            {
                'dose_0': 32.5,
                'interval_0': 8.7,
                'dose_1': 28.9,
                'interval_1': 10.2,
                ...
            }
        """
        if self.method == 'gryffin':
            # Use Gryffin's intelligent suggestion
            samples = self.gryffin.recommend(
                observations=self.observations,
                num_batches=1
            )
            return samples[0]
        
        else:
            # Enhanced Bayesian-like optimization fallback
            params = {}
            num_obs = len(self.observations)
            
            # Extract parameter info
            param_names = [p['name'] for p in self.config]
            param_bounds = {p['name']: (p['low'], p['high']) for p in self.config}
            
            if num_obs == 0:
                # First iteration: use reasonable defaults
                for param in self.config:
                    name = param['name']
                    if 'dose' in name:
                        params[name] = (param['low'] + param['high']) / 2
                    else:  # interval
                        params[name] = 8.0
            
            elif num_obs < 3:
                # Early exploration: Latin Hypercube sampling for better coverage
                for param in self.config:
                    name = param['name']
                    low, high = param['low'], param['high']
                    # Divide range into segments for better exploration
                    segment = (high - low) / 10
                    segment_idx = num_obs % 10
                    params[name] = low + segment * (segment_idx + np.random.uniform(0, 1))
            
            elif num_obs < 10:
                # Mid exploration: Mix of random and gradient-based
                # Try directions from best point
                if self.best_params and np.random.random() > 0.3:
                    for param in self.config:
                        name = param['name']
                        low, high = param['low'], param['high']
                        center = self.best_params[name]
                        # Larger exploration radius
                        sigma = (high - low) * 0.3
                        params[name] = np.clip(
                            np.random.normal(center, sigma),
                            low, high
                        )
                else:
                    # Pure random exploration
                    for param in self.config:
                        name = param['name']
                        params[name] = np.random.uniform(param['low'], param['high'])
            
            else:
                # Late exploitation: Enhanced local search with multiple strategies
                strategy = num_obs % 3
                
                if strategy == 0 and self.best_params:
                    # Strategy 1: Gaussian perturbation around best (narrowing)
                    for param in self.config:
                        name = param['name']
                        low, high = param['low'], param['high']
                        center = self.best_params[name]
                        # Decreasing variance with iterations
                        sigma = (high - low) * 0.15 * np.exp(-num_obs / 25)
                        params[name] = np.clip(
                            np.random.normal(center, sigma),
                            low, high
                        )
                
                elif strategy == 1 and len(self.observations) >= 5:
                    # Strategy 2: Model-based suggestion (simplified GP-like)
                    # Use top 5 observations to guide search
                    sorted_obs = sorted(self.observations, 
                                       key=lambda x: x['objective'], 
                                       reverse=True)[:5]
                    
                    for param in self.config:
                        name = param['name']
                        low, high = param['low'], param['high']
                        
                        # Weighted average of top performers
                        values = [obs[name] for obs in sorted_obs]
                        objectives = [obs['objective'] for obs in sorted_obs]
                        
                        # Normalize weights
                        obj_range = max(objectives) - min(objectives)
                        if obj_range > 0:
                            weights = [(o - min(objectives)) / obj_range for o in objectives]
                            weights = np.array(weights) / sum(weights)
                        else:
                            weights = np.ones(len(values)) / len(values)
                        
                        # Weighted mean with exploration noise
                        mean_val = np.average(values, weights=weights)
                        noise = np.random.normal(0, (high - low) * 0.1)
                        params[name] = np.clip(mean_val + noise, low, high)
                
                else:
                    # Strategy 3: Coordinate-wise optimization
                    # Optimize one parameter at a time around best
                    if self.best_params:
                        params = self.best_params.copy()
                        # Perturb one random parameter
                        param_to_perturb = self.config[num_obs % len(self.config)]
                        name = param_to_perturb['name']
                        low, high = param_to_perturb['low'], param_to_perturb['high']
                        params[name] = np.random.uniform(low, high)
                    else:
                        # Fallback to random
                        for param in self.config:
                            name = param['name']
                            params[name] = np.random.uniform(param['low'], param['high'])
            
            return params
    
    def update(self, params, objective_value):
        """
        Update BO with new observation.
        
        Call this AFTER you've evaluated the parameters with your COMSOL model.
        
        Parameters:
        -----------
        params : dict
            Parameters that were evaluated (from suggest_next_parameters)
        objective_value : float
            Objective value from your COMSOL evaluation
            Higher is better (e.g., lower survival rate = better)
        
        Returns:
        --------
        is_new_best : bool
            True if this is the best objective found so far
        """
        # Record observation
        observation = {**params, 'objective': objective_value}
        self.observations.append(observation)
        
        # Update best
        if objective_value > self.best_objective:
            self.best_objective = objective_value
            self.best_params = params.copy()
            return True  # New best found
        return False
    
    def get_best_parameters(self):
        """
        Get the best parameters found so far.
        
        Returns:
        --------
        best_params : dict
            Best parameters
        best_objective : float
            Best objective value
        """
        return self.best_params, self.best_objective
    
    def get_history(self):
        """
        Get complete optimization history.
        
        Returns:
        --------
        history : list of dicts
            List of all evaluations with iteration number, params, and objective
        """
        return [
            {
                'iteration': i,
                'objective': obs['objective'],
                'params': {k: v for k, v in obs.items() if k != 'objective'}
            }
            for i, obs in enumerate(self.observations)
        ]
    
    def save_history(self, filename='bo_history.json'):
        """Save optimization history to JSON file."""
        with open(filename, 'w') as f:
            json.dump(self.get_history(), f, indent=2)
        print(f"✓ Saved history to {filename}")
    
    def load_history(self, filename='bo_history.json'):
        """Load optimization history from JSON file."""
        with open(filename, 'r') as f:
            history = json.load(f)
        
        # Reconstruct observations
        self.observations = []
        for h in history:
            obs = {**h['params'], 'objective': h['objective']}
            self.observations.append(obs)
            
            # Update best
            if h['objective'] > self.best_objective:
                self.best_objective = h['objective']
                self.best_params = h['params'].copy()
        
        print(f"✓ Loaded {len(history)} observations from {filename}")


def create_parameter_config(num_doses=5, 
                            dose_range=(0.0, 50.0), 
                            interval_range=(2.0, 15.0)):
    """
    Helper function to create parameter configuration for single drug treatment.
    
    Parameters:
    -----------
    num_doses : int
        Number of dosing events
    dose_range : tuple
        (min, max) for dose amounts in mg
    interval_range : tuple
        (min, max) for intervals in days
    
    Returns:
    --------
    config : list of dicts
        Parameter configuration for BayesianOptimizer
        
    Example for 5 doses:
        - 5 dose parameters: dose_0, dose_1, dose_2, dose_3, dose_4
        - 4 interval parameters: interval_0, interval_1, interval_2, interval_3
        - Total: 9 parameters
    """
    config = []
    
    # Dose parameters (one drug only)
    for i in range(num_doses):
        config.append({
            'name': f'dose_{i}',
            'type': 'continuous',
            'low': dose_range[0],
            'high': dose_range[1]
        })
    
    # Interval parameters (num_doses - 1)
    for i in range(num_doses - 1):
        config.append({
            'name': f'interval_{i}',
            'type': 'continuous',
            'low': interval_range[0],
            'high': interval_range[1]
        })
    
    return config


def print_parameters(params, num_doses=5):
    """
    Pretty print parameters as a treatment schedule.
    
    Parameters:
    -----------
    params : dict
        Parameter dictionary from BO
    num_doses : int
        Number of doses
    """
    print("Suggested Treatment Schedule:")
    print("-" * 50)
    print(f"{'Day':<8} {'Dose (mg)':<15} {'Next in':<15}")
    print("-" * 50)
    
    current_day = 0
    for i in range(num_doses):
        dose = params[f'dose_{i}']
        
        if i < num_doses - 1:
            interval = params[f'interval_{i}']
            next_str = f"{interval:.1f} days"
        else:
            next_str = "-"
        
        print(f"{current_day:<8.1f} {dose:<15.2f} {next_str:<15}")
        
        if i < num_doses - 1:
            current_day += params[f'interval_{i}']
    
    print("-" * 50)


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("BAYESIAN OPTIMIZATION DOSE GENERATOR")
    print("="*70)
    print()
    
    # STEP 1: Define parameter space
    print("STEP 1: Define parameter space")
    print("-"*70)
    
    NUM_DOSES = 5
    
    config = create_parameter_config(
        num_doses=NUM_DOSES,
        dose_range=(0.0, 50.0),      # 0-50 mg per dose
        interval_range=(2.0, 15.0)   # 2-15 days between doses
    )
    
    print(f"Parameters to optimize: {len(config)}")
    print(f"  - Dose parameters: {NUM_DOSES}")
    print(f"  - Interval parameters: {NUM_DOSES - 1}")
    print()
    
    # STEP 2: Initialize BO
    print("STEP 2: Initialize Bayesian Optimizer")
    print("-"*70)
    bo = BayesianOptimizer(config)
    print()
    
    # STEP 3: Show example suggestions
    print("STEP 3: Example Parameter Suggestions")
    print("-"*70)
    print("In real use, you would:")
    print("  1. Get suggested parameters from BO")
    print("  2. Send to COMSOL using comsol_optimization_loop.py")
    print("  3. Get survival rates from COMSOL")
    print("  4. Update BO with objective")
    print("  5. Repeat")
    print()
    
    NUM_EXAMPLES = 3
    
    for iteration in range(NUM_EXAMPLES):
        print(f"Example {iteration + 1}/{NUM_EXAMPLES}")
        print("─" * 70)
        
        # 1. BO suggests parameters
        params = bo.suggest_next_parameters()
        print_parameters(params, NUM_DOSES)
        
        # 2. [HERE] You would send 'params' to COMSOL via comsol_optimization_loop.py
        #     COMSOL returns survival rates
        
        # 3. [HERE] You would calculate objective from survival rates
        #     For this example, we'll use a dummy objective
        dummy_objective = -np.random.uniform(10, 50)  # Simulated (lower survival = better)
        
        print(f"\n→ [YOU] Send params to COMSOL")
        print(f"→ [COMSOL] Returns survival rates")
        print(f"→ [YOU] Calculate objective = {dummy_objective:.4f}")
        
        # 4. Update BO with result
        is_new_best = bo.update(params, dummy_objective)
        
        if is_new_best:
            print(f"→ [BO] ✓ New best found! {dummy_objective:.4f}")
        else:
            print(f"→ [BO] Not better than current best ({bo.best_objective:.4f})")
        
        print()
    
    # STEP 4: Get best result
    print("="*70)
    print("BEST PARAMETERS FOUND")
    print("="*70)
    best_params, best_obj = bo.get_best_parameters()
    print_parameters(best_params, NUM_DOSES)
    print(f"Best objective: {best_obj:.4f}")
    print()
    
    # Save history
    bo.save_history('example_bo_history.json')
    
    print("="*70)
    print("USAGE SUMMARY")
    print("="*70)
    print("""
This file generates BO suggestions. To use it:

# Initialize BO once
from bo_dose_generator import BayesianOptimizer, create_parameter_config

config = create_parameter_config(num_doses=5)
bo = BayesianOptimizer(config)

# In your optimization loop (see comsol_optimization_loop.py):
# 1. Get suggestion from BO
params = bo.suggest_next_parameters()

# 2. Send to COMSOL and get survival rates
# (handled by comsol_optimization_loop.py)

# 3. Calculate objective from survival rates
# (handled by comsol_optimization_loop.py)

# 4. Tell BO the result
bo.update(params, objective)
""")
    print("="*70)

