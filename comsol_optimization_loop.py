"""
COMSOL Optimization Loop
Handles the optimization workflow:
1. Get BO suggestions (dose sizes + timing intervals)
2. Format for COMSOL (single drug)
3. Run COMSOL model
4. Extract survival rates from COMSOL output
5. Calculate objective from survival rates
6. Update BO
7. Loop

This file coordinates between BO parameter generation and COMSOL evaluation.
"""

import numpy as np
import json
import time
import subprocess
from pathlib import Path
from bo_dose_generator import BayesianOptimizer, create_parameter_config


class COMSOLEvaluator:
    """
    Evaluates treatment parameters using COMSOL model.
    Handles communication with COMSOL and extracts survival rates.
    """
    
    def __init__(self, comsol_method='file', model_path=None, comsol_bin=None):
        """
        Initialize COMSOL evaluator.
        
        Parameters:
        -----------
        comsol_method : str
            'livelink', 'file', or 'mock' (for testing)
        model_path : str
            Path to your COMSOL .mph file
        comsol_bin : str
            Path to COMSOL executable
        """
        self.method = comsol_method
        self.model_path = model_path
        self.comsol_bin = comsol_bin
        self.temp_dir = Path('./comsol_temp')
        self.temp_dir.mkdir(exist_ok=True)
        
        print(f"✓ COMSOL evaluator initialized (method: {comsol_method})")
        
        if comsol_method == 'livelink':
            self._init_livelink()
        elif comsol_method == 'file':
            self._init_file_based()
        # 'mock' needs no initialization
    
    def _init_livelink(self):
        """Initialize LiveLink connection."""
        try:
            import mph
            self.client = mph.start()
            if self.model_path:
                self.model = self.client.load(self.model_path)
                print(f"✓ Loaded COMSOL model: {self.model_path}")
            else:
                print("⚠ Warning: No model path provided")
        except ImportError:
            raise ImportError("LiveLink requires 'mph' package. Install: pip install mph")
    
    def _init_file_based(self):
        """Initialize file-based communication."""
        print("✓ Using file-based communication")
        if not self.model_path:
            print("⚠ Warning: No model path provided, will use mock mode")
    
    def evaluate(self, params_dict, num_doses):
        """
        Evaluate treatment parameters using COMSOL.
        
        Parameters:
        -----------
        params_dict : dict
            Parameter values from BO
            Example: {
                'dose_0': 32.5,
                'interval_0': 8.7,
                'dose_1': 28.9,
                'interval_1': 10.2,
                ...
            }
        num_doses : int
            Number of dosing events
        
        Returns:
        --------
        results : dict
            {
                'times': [0, 1, 2, ..., 75],
                'tumor_cells': [1e9, 8.5e8, ...],
                'survival_rates': [100, 85, ...],  # Percentage of initial
                'success': True/False
            }
        """
        # Convert BO parameters to COMSOL format
        comsol_params = self._params_to_comsol_format(params_dict, num_doses)
        
        # Call COMSOL based on method
        if self.method == 'livelink':
            results = self._run_livelink(comsol_params)
        elif self.method == 'file':
            results = self._run_file_based(comsol_params)
        elif self.method == 'mock':
            results = self._run_mock(comsol_params)
        else:
            raise ValueError(f"Unknown method: {self.method}")
        
        # Calculate survival rates from tumor cells
        if results['success']:
            tumor_cells = np.array(results['tumor_cells'])
            initial_cells = tumor_cells[0]
            survival_rates = (tumor_cells / initial_cells) * 100
            results['survival_rates'] = survival_rates.tolist()
        
        return results
    
    def _params_to_comsol_format(self, params_dict, num_doses):
        """
        Convert BO parameter dict to COMSOL-friendly format.
        
        Input: {'dose_0': 30, 'interval_0': 8, 'dose_1': 25, ...}
        Output: {'doses': [30, 25, ...], 'intervals': [8, 10, ...], 'total_time': 75}
        """
        doses = []
        intervals = []
        
        for i in range(num_doses):
            doses.append(params_dict[f'dose_{i}'])
            
            if i < num_doses - 1:
                intervals.append(params_dict[f'interval_{i}'])
        
        return {
            'doses': doses,
            'intervals': intervals,
            'total_time': 75
        }
    
    def _run_livelink(self, comsol_params):
        """Run COMSOL via LiveLink."""
        doses = comsol_params['doses']
        intervals = comsol_params['intervals']
        
        # Calculate dose times
        times = [0]
        current_time = 0
        for interval in intervals:
            current_time += interval
            times.append(current_time)
        
        # Set parameters in COMSOL model
        # ⚠ IMPORTANT: CHANGE THESE TO MATCH YOUR MODEL!
        self.model.parameter('n_doses', str(len(doses)))
        self.model.parameter('total_time', f"{comsol_params['total_time']}[d]")
        
        # Single drug format (not 3 drugs anymore)
        for i, (time, dose) in enumerate(zip(times, doses)):
            self.model.parameter(f'dose_time_{i}', f'{time}[d]')
            self.model.parameter(f'dose_{i}', f'{dose}[mg]')  # Single drug
        
        # Run simulation
        print("  → Running COMSOL simulation...")
        self.model.solve()
        
        # Extract results
        # ⚠ IMPORTANT: CHANGE THESE TO MATCH YOUR MODEL'S OUTPUT VARIABLES!
        times_out = self.model.evaluate('t')  # Your time variable name
        tumor_cells = self.model.evaluate('N')  # Your tumor cell count variable name
        
        return {
            'times': times_out.tolist(),
            'tumor_cells': tumor_cells.tolist(),
            'success': True
        }
    
    def _run_file_based(self, comsol_params):
        """Run COMSOL via file-based communication."""
        if not self.model_path or not self.comsol_bin:
            print("  ⚠ COMSOL not fully configured, using mock mode")
            return self._run_mock(comsol_params)
        
        # Create unique run ID
        run_id = int(time.time() * 1000)
        input_file = self.temp_dir / f"input_{run_id}.json"
        output_file = self.temp_dir / f"output_{run_id}.json"
        
        # Write parameters
        with open(input_file, 'w') as f:
            json.dump(comsol_params, f, indent=2)
        
        print(f"  → Calling COMSOL batch mode...")
        print(f"  → Input file: {input_file}")
        
        # Call COMSOL
        # You need to create a batch script that reads input_file and writes output_file
        cmd = [
            self.comsol_bin,
            'batch',
            '-inputfile', str(input_file),
            '-outputfile', str(output_file)
        ]
        
        try:
            subprocess.run(cmd, timeout=600, check=True)
        except Exception as e:
            print(f"  ✗ COMSOL error: {e}")
            return {'success': False, 'error': str(e)}
        
        # Wait for output file
        timeout = 600
        start_time = time.time()
        while not output_file.exists():
            if time.time() - start_time > timeout:
                return {'success': False, 'error': 'Timeout waiting for COMSOL results'}
            time.sleep(1)
        
        # Read results
        with open(output_file, 'r') as f:
            results = json.load(f)
        
        # Cleanup
        input_file.unlink()
        output_file.unlink()
        
        return results
    
    def _run_mock(self, comsol_params):
        """
        Mock evaluator for testing (when COMSOL not available).
        Uses simple exponential decay model.
        """
        print("  → Using MOCK simulator (not real COMSOL)")
        
        doses = comsol_params['doses']
        intervals = comsol_params['intervals']
        total_time = comsol_params['total_time']
        
        # Simple model: stronger treatment = faster decay
        total_drug = sum(doses)
        avg_interval = np.mean(intervals) if intervals else 10
        
        # Decay rate based on treatment intensity
        decay_rate = 0.015 * (total_drug / 150) * (8 / avg_interval)
        
        # Generate time series
        times = np.linspace(0, total_time, 100)
        tumor_cells = 1e9 * np.exp(-decay_rate * times)
        
        # Add realism: doses cause drops
        current_time = 0
        for i, (dose, interval) in enumerate(zip(doses, intervals + [0])):
            dose_effect = dose / 200  # Normalized
            time_idx = np.searchsorted(times, current_time)
            if time_idx < len(tumor_cells):
                tumor_cells[time_idx:] *= (1 - dose_effect * 0.3)
            current_time += interval
        
        # Add noise
        tumor_cells *= np.random.normal(1, 0.03, len(times))
        tumor_cells = np.maximum(tumor_cells, 1e6)
        
        return {
            'times': times.tolist(),
            'tumor_cells': tumor_cells.tolist(),
            'success': True,
            'mock': True
        }


def calculate_objective_from_survival_rates(results, penalize_regrowth=True):
    """
    Calculate objective value from COMSOL results (survival rates).
    
    The objective should be higher for better treatments.
    Lower survival rates = better treatment.
    
    Parameters:
    -----------
    results : dict
        COMSOL simulation results containing 'survival_rates'
    penalize_regrowth : bool
        If True, adds penalty for tumor regrowth events
    
    Returns:
    --------
    objective : float
        Higher is better (we maximize this in BO)
    """
    if not results['success']:
        return -1e10  # Penalty for failed simulation
    
    survival_rates = np.array(results['survival_rates'])
    times = np.array(results['times'])
    
    # ========================================================================
    # COMPONENT 1: Final survival rate (lower is better)
    # ========================================================================
    final_survival = survival_rates[-1]
    
    # ========================================================================
    # COMPONENT 2: Average survival rate in second half (lower is better)
    # ========================================================================
    mid_idx = len(survival_rates) // 2
    avg_survival = np.mean(survival_rates[mid_idx:])
    
    # ========================================================================
    # COMPONENT 3: Area under survival curve (lower is better)
    # ========================================================================
    auc = np.trapz(survival_rates, times)
    normalized_auc = auc / (max(times) * 100)  # Normalize to 0-1 range
    
    # ========================================================================
    # COMPONENT 4: REGROWTH PENALTY (NEW!)
    # ========================================================================
    regrowth_penalty = 0.0
    
    if penalize_regrowth:
        # Calculate differences between consecutive time points
        survival_diffs = np.diff(survival_rates)
        time_diffs = np.diff(times)
        
        # Calculate rate of change (slope)
        slopes = survival_diffs / time_diffs
        
        # Identify regrowth events (positive slopes = increasing survival = bad!)
        regrowth_indices = np.where(slopes > 0)[0]
        
        if len(regrowth_indices) > 0:
            # Calculate total regrowth magnitude
            regrowth_magnitudes = survival_diffs[regrowth_indices]
            total_regrowth = np.sum(regrowth_magnitudes)
            
            # Calculate number of regrowth events (consecutive increases count as one event)
            regrowth_events = 1
            for i in range(1, len(regrowth_indices)):
                if regrowth_indices[i] != regrowth_indices[i-1] + 1:
                    regrowth_events += 1
            
            # Calculate maximum regrowth magnitude (worst single regrowth event)
            max_regrowth = np.max(regrowth_magnitudes)
            
            # Calculate regrowth duration (how long tumor is regrowing)
            regrowth_duration = len(regrowth_indices) / len(slopes) * 100  # Percentage of time
            
            # Combined regrowth penalty
            # Penalize: total regrowth, number of events, max single event, duration
            regrowth_penalty = (
                0.5 * total_regrowth +           # Total amount of regrowth
                2.0 * regrowth_events +           # Number of separate regrowth events
                0.3 * max_regrowth +              # Worst single regrowth
                0.1 * regrowth_duration           # Percentage of time spent regrowing
            )
            
            # Optional: Print regrowth info for monitoring
            if total_regrowth > 1.0:  # Only print if significant regrowth
                print(f"  ⚠ Regrowth detected: {regrowth_events} event(s), "
                      f"total magnitude: {total_regrowth:.2f}%, "
                      f"max: {max_regrowth:.2f}%")
    
    # ========================================================================
    # COMPONENT 5: BONUS FOR MONOTONIC DECLINE (NEW!)
    # ========================================================================
    monotonic_bonus = 0.0
    
    if penalize_regrowth:
        # Check how close to monotonic (always decreasing) the curve is
        survival_diffs = np.diff(survival_rates)
        decreasing_points = np.sum(survival_diffs <= 0)
        monotonicity_score = decreasing_points / len(survival_diffs) * 100
        
        # Bonus for high monotonicity (smooth decline without regrowth)
        if monotonicity_score > 95:  # Very monotonic
            monotonic_bonus = 5.0
        elif monotonicity_score > 90:
            monotonic_bonus = 3.0
        elif monotonicity_score > 85:
            monotonic_bonus = 1.0
    
    # ========================================================================
    # COMBINED OBJECTIVE
    # ========================================================================
    # Objective: minimize survival and regrowth (so negate for maximization)
    objective = -(
        1.0 * final_survival +              # Weight: final survival
        0.3 * avg_survival +                # Weight: average survival
        0.1 * normalized_auc * 100 +        # Weight: area under curve
        0.5 * regrowth_penalty              # Weight: regrowth penalty (NEW!)
    ) + monotonic_bonus                     # Bonus for smooth decline (NEW!)
    
    return objective


def run_optimization_loop(
    num_doses=5,
    num_iterations=30,
    comsol_method='mock',  # Change to 'livelink' or 'file' for real COMSOL
    model_path=None,
    comsol_bin=None,
    dose_range=(0.0, 50.0),
    interval_range=(2.0, 15.0)
):
    """
    Main optimization loop.
    
    Parameters:
    -----------
    num_doses : int
        Number of dosing events to optimize
    num_iterations : int
        Number of BO iterations
    comsol_method : str
        'livelink', 'file', or 'mock'
    model_path : str
        Path to COMSOL .mph file
    comsol_bin : str
        Path to COMSOL executable
    dose_range : tuple
        (min, max) for dose amounts in mg
    interval_range : tuple
        (min, max) for intervals in days
    
    Returns:
    --------
    best_params : dict
        Optimal parameters found
    history : list
        Optimization history
    """
    
    print("="*70)
    print("COMSOL OPTIMIZATION LOOP - SINGLE DRUG TREATMENT")
    print("="*70)
    print()
    
    # STEP 1: Define parameter space
    print("STEP 1: Defining parameter space")
    print("-"*70)
    
    config = create_parameter_config(
        num_doses=num_doses,
        dose_range=dose_range,
        interval_range=interval_range
    )
    
    total_params = len(config)
    print(f"  Parameters to optimize: {total_params}")
    print(f"    - Dose parameters: {num_doses}")
    print(f"    - Interval parameters: {num_doses - 1}")
    print()
    
    # STEP 2: Initialize BO
    print("STEP 2: Initializing Bayesian Optimizer")
    print("-"*70)
    bo = BayesianOptimizer(config)
    print()
    
    # STEP 3: Initialize COMSOL evaluator
    print("STEP 3: Initializing COMSOL Evaluator")
    print("-"*70)
    evaluator = COMSOLEvaluator(
        comsol_method=comsol_method,
        model_path=model_path,
        comsol_bin=comsol_bin
    )
    print()
    
    # STEP 4: Optimization loop
    print("STEP 4: Running Optimization Loop")
    print("-"*70)
    print(f"Iterations: {num_iterations}")
    print()
    
    for iteration in range(num_iterations):
        print(f"Iteration {iteration + 1}/{num_iterations}")
        
        # 4a: BO suggests parameters
        params = bo.suggest_next_parameters()
        
        # Print suggested schedule
        print("  Suggested schedule:")
        current_day = 0
        for i in range(num_doses):
            dose = params[f'dose_{i}']
            if i < num_doses - 1:
                interval = params[f'interval_{i}']
                print(f"    Day {current_day:.1f}: Dose = {dose:.2f} mg, Next in {interval:.1f} days")
                current_day += interval
            else:
                print(f"    Day {current_day:.1f}: Dose = {dose:.2f} mg")
        
        # 4b: Evaluate with COMSOL
        results = evaluator.evaluate(params, num_doses)
        
        if not results['success']:
            print(f"  ✗ COMSOL simulation failed")
            continue
        
        # 4c: Calculate objective from survival rates
        # Note: penalize_regrowth=True minimizes tumor regrowth events!
        objective = calculate_objective_from_survival_rates(results, penalize_regrowth=True)
        
        # Print survival rate info
        survival_rates = results['survival_rates']
        print(f"  Final survival rate: {survival_rates[-1]:.2f}%")
        print(f"  Objective: {objective:.4f}")
        
        # 4d: Update BO
        is_new_best = bo.update(params, objective)
        
        if is_new_best:
            print(f"  ✓ NEW BEST! Objective = {objective:.4f}")
        else:
            print(f"  (best so far: {bo.best_objective:.4f})")
        
        if results.get('mock', False):
            print(f"  ⚠ Using mock simulator (not real COMSOL)")
        
        print()
    
    # STEP 5: Extract results
    print("="*70)
    print("OPTIMIZATION COMPLETE!")
    print("="*70)
    print()
    
    history = bo.get_history()
    best_params, best_objective = bo.get_best_parameters()
    
    # Print best schedule
    print("OPTIMAL TREATMENT SCHEDULE")
    print("="*70)
    print(f"{'Day':<8} {'Dose (mg)':<15} {'Next in':<15}")
    print("-"*70)
    
    current_day = 0
    total_drug = 0
    
    for i in range(num_doses):
        dose = best_params[f'dose_{i}']
        total_drug += dose
        
        if i < num_doses - 1:
            interval = best_params[f'interval_{i}']
            next_str = f"{interval:.1f} days"
        else:
            interval = 0
            next_str = "-"
        
        print(f"{current_day:<8.1f} {dose:<15.2f} {next_str:<15}")
        
        if i < num_doses - 1:
            current_day += best_params[f'interval_{i}']
    
    print("-"*70)
    print(f"Total drug administered: {total_drug:.2f} mg")
    print(f"Treatment duration: {current_day:.1f} days")
    print(f"Best objective: {best_objective:.4f}")
    print()
    
    # Save history
    bo.save_history('optimization_history.json')
    
    return best_params, history


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print()
    print("╔" + "═"*68 + "╗")
    print("║" + " "*15 + "SINGLE DRUG TREATMENT OPTIMIZER" + " "*23 + "║")
    print("╚" + "═"*68 + "╝")
    print()
    
    # ========================================================================
    # CONFIGURATION - CHANGE THESE FOR YOUR SETUP
    # ========================================================================
    
    # Optimization settings
    NUM_DOSES = 5          # Number of dosing events
    NUM_ITERATIONS = 20    # BO iterations (more = better but slower)
    
    # Objective function settings
    # ⭐ NEW FEATURE: Tumor regrowth minimization is ENABLED by default!
    # The optimizer will now penalize treatments that allow tumor regrowth
    # (those upward bumps in survival curves like in your reference image)
    # To disable: change penalize_regrowth=False in line ~509
    
    # COMSOL settings
    COMSOL_METHOD = 'mock'  # Options: 'mock', 'livelink', 'file'
    MODEL_PATH = None       # e.g., "/path/to/tumor_model.mph"
    COMSOL_BIN = None       # e.g., "/Applications/COMSOL56/Multiphysics/bin/comsol"
    
    # Parameter ranges
    DOSE_RANGE = (0.0, 50.0)      # mg
    INTERVAL_RANGE = (2.0, 15.0)  # days
    
    # ========================================================================
    
    if COMSOL_METHOD == 'mock':
        print("⚠️  Running in MOCK mode (not using real COMSOL)")
        print("   This is for testing the optimization workflow.")
        print("   To use your COMSOL model:")
        print("     1. Set COMSOL_METHOD = 'livelink' or 'file'")
        print("     2. Set MODEL_PATH to your .mph file")
        print("     3. Set COMSOL_BIN to your COMSOL installation")
        print()
        input("   Press Enter to continue with mock mode...")
        print()
    
    # Run optimization
    best_params, history = run_optimization_loop(
        num_doses=NUM_DOSES,
        num_iterations=NUM_ITERATIONS,
        comsol_method=COMSOL_METHOD,
        model_path=MODEL_PATH,
        comsol_bin=COMSOL_BIN,
        dose_range=DOSE_RANGE,
        interval_range=INTERVAL_RANGE
    )
    
    print("="*70)
    print("✓ Optimization complete!")
    print("="*70)
    print()
    print("Files generated:")
    print("  - optimization_history.json: Complete optimization history")
    print()

