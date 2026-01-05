"""
Tumor Cell Simulation with Bayesian Optimization

This standalone file simulates tumor cell dynamics and uses BO to find
optimal dosing schedules. No COMSOL required!

Components:
1. Simple tumor growth model (Gompertz + drug kill dynamics)
2. BO optimization using Gryffin
3. Comparison: BO-optimized vs. manual dosing
4. Visualization of results
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
from pathlib import Path
import json
from bo_dose_generator import BayesianOptimizer, create_parameter_config


# ============================================================================
# TUMOR CELL SIMULATION MODEL
# ============================================================================

class TumorSimulator:
    """
    Simulates tumor cell dynamics with drug treatment.
    
    Model:
    - Tumor growth: Gompertz model (logistic-like growth with saturation)
    - Drug effect: Immediate kill + decay over time
    - Regrowth: Tumor can regrow between doses if not enough drug is present
    """
    
    def __init__(self, 
                 initial_cells=1e9,           # Initial tumor burden
                 growth_rate=0.15,            # Intrinsic growth rate (1/day)
                 carrying_capacity=2e9,       # Maximum tumor size
                 drug_kill_rate=0.02,         # Drug kill efficacy (per mg per day)
                 drug_decay_rate=0.3):        # Drug elimination rate (1/day)
        """
        Initialize tumor simulator with biological parameters.
        """
        self.N0 = initial_cells
        self.r = growth_rate
        self.K = carrying_capacity
        self.k_drug = drug_kill_rate
        self.lambda_drug = drug_decay_rate
        
    def simulate(self, doses, intervals, total_time=75, dt=0.1):
        """
        Simulate tumor dynamics under treatment schedule.
        
        Parameters:
        -----------
        doses : list
            Dose amounts in mg [dose_0, dose_1, ...]
        intervals : list
            Time intervals in days [interval_0, interval_1, ...]
        total_time : float
            Total simulation time in days
        dt : float
            Time step for simulation
            
        Returns:
        --------
        results : dict
            {
                'times': array of time points,
                'tumor_cells': array of tumor cell counts,
                'drug_concentration': array of drug levels,
                'dose_times': list of when doses were given
            }
        """
        # Setup time grid
        times = np.arange(0, total_time + dt, dt)
        n_steps = len(times)
        
        # Initialize arrays
        tumor_cells = np.zeros(n_steps)
        drug_conc = np.zeros(n_steps)
        tumor_cells[0] = self.N0
        drug_conc[0] = 0
        
        # Calculate dose times
        dose_times = [0]
        current_time = 0
        for interval in intervals:
            current_time += interval
            if current_time < total_time:
                dose_times.append(current_time)
        
        # Create dose schedule (which dose at which time)
        dose_schedule = {}
        for i, t in enumerate(dose_times):
            if i < len(doses):
                dose_schedule[t] = doses[i]
        
        # Simulate using Euler integration
        for i in range(1, n_steps):
            t = times[i]
            N = tumor_cells[i-1]
            C = drug_conc[i-1]
            
            # Check if dose should be administered at this time
            for dose_time, dose_amount in dose_schedule.items():
                if abs(t - dose_time) < dt/2:  # Within one time step
                    C += dose_amount  # Add drug to system
            
            # Tumor growth: Gompertz model
            # dN/dt = r * N * ln(K/N) - k_drug * C * N
            if N > 0 and N < self.K:
                growth = self.r * N * np.log(self.K / N)
            else:
                growth = 0
            
            # Drug killing effect (proportional to drug concentration and tumor size)
            kill = self.k_drug * C * N
            
            # Update tumor cells
            dN_dt = growth - kill
            N_new = N + dN_dt * dt
            N_new = max(N_new, 1e4)  # Minimum viable tumor size
            
            # Drug decay (exponential elimination)
            dC_dt = -self.lambda_drug * C
            C_new = C + dC_dt * dt
            C_new = max(C_new, 0)
            
            tumor_cells[i] = N_new
            drug_conc[i] = C_new
        
        return {
            'times': times,
            'tumor_cells': tumor_cells,
            'drug_concentration': drug_conc,
            'dose_times': dose_times,
            'doses': doses,
            'success': True
        }


# ============================================================================
# OBJECTIVE FUNCTION
# ============================================================================

def calculate_objective(results, penalize_regrowth=True):
    """
    Calculate objective value from simulation results.
    
    Lower tumor survival = better (we maximize negative survival)
    Penalize regrowth events (upward trends in survival curve)
    
    Returns:
    --------
    objective : float
        Higher is better (we maximize this)
    """
    if not results['success']:
        return -1e10
    
    tumor_cells = np.array(results['tumor_cells'])
    times = np.array(results['times'])
    
    # Calculate survival rates (% of initial)
    survival_rates = (tumor_cells / tumor_cells[0]) * 100
    
    # Component 1: Final survival rate (lower is better)
    final_survival = survival_rates[-1]
    
    # Component 2: Average survival in second half
    mid_idx = len(survival_rates) // 2
    avg_survival = np.mean(survival_rates[mid_idx:])
    
    # Component 3: Area under curve (lower is better)
    auc = np.trapezoid(survival_rates, times)
    normalized_auc = auc / (max(times) * 100)
    
    # Component 4: Regrowth penalty
    regrowth_penalty = 0.0
    if penalize_regrowth:
        survival_diffs = np.diff(survival_rates)
        regrowth_indices = np.where(survival_diffs > 0.01)[0]  # Threshold for noise
        
        if len(regrowth_indices) > 0:
            total_regrowth = np.sum(survival_diffs[regrowth_indices])
            
            # Count regrowth events
            regrowth_events = 1
            for i in range(1, len(regrowth_indices)):
                if regrowth_indices[i] != regrowth_indices[i-1] + 1:
                    regrowth_events += 1
            
            max_regrowth = np.max(survival_diffs[regrowth_indices])
            regrowth_duration = len(regrowth_indices) / len(survival_diffs) * 100
            
            regrowth_penalty = (
                0.5 * total_regrowth +
                2.0 * regrowth_events +
                0.3 * max_regrowth +
                0.1 * regrowth_duration
            )
    
    # Component 5: Monotonic decline bonus
    monotonic_bonus = 0.0
    if penalize_regrowth:
        survival_diffs = np.diff(survival_rates)
        decreasing_points = np.sum(survival_diffs <= 0)
        monotonicity_score = decreasing_points / len(survival_diffs) * 100
        
        if monotonicity_score > 95:
            monotonic_bonus = 5.0
        elif monotonicity_score > 90:
            monotonic_bonus = 3.0
        elif monotonicity_score > 85:
            monotonic_bonus = 1.0
    
    # Combined objective (maximize negative survival)
    objective = -(
        1.0 * final_survival +
        0.3 * avg_survival +
        0.1 * normalized_auc * 100 +
        0.5 * regrowth_penalty
    ) + monotonic_bonus
    
    return objective


# ============================================================================
# BAYESIAN OPTIMIZATION LOOP
# ============================================================================

def run_bo_optimization(
    simulator,
    num_doses=5,
    num_iterations=30,
    dose_range=(0.0, 50.0),
    interval_range=(2.0, 15.0),
    total_time=75
):
    """
    Run BO to find optimal dosing schedule.
    
    Returns:
    --------
    best_params : dict
        Optimal parameters found
    bo : BayesianOptimizer
        BO object with history
    """
    print("="*70)
    print("BAYESIAN OPTIMIZATION FOR TUMOR TREATMENT")
    print("="*70)
    print()
    
    # Step 1: Define parameter space
    print("Step 1: Defining parameter space")
    print("-"*70)
    config = create_parameter_config(
        num_doses=num_doses,
        dose_range=dose_range,
        interval_range=interval_range
    )
    print(f"  Optimizing {len(config)} parameters:")
    print(f"    - {num_doses} dose amounts")
    print(f"    - {num_doses-1} timing intervals")
    print()
    
    # Step 2: Initialize BO
    print("Step 2: Initializing Bayesian Optimizer")
    print("-"*70)
    bo = BayesianOptimizer(config)
    print()
    
    # Step 3: Optimization loop
    print("Step 3: Running optimization iterations")
    print("-"*70)
    print(f"Total iterations: {num_iterations}")
    print()
    
    for iteration in range(num_iterations):
        print(f"Iteration {iteration + 1}/{num_iterations}")
        
        # Get BO suggestion
        params = bo.suggest_next_parameters()
        
        # Extract doses and intervals
        doses = [params[f'dose_{i}'] for i in range(num_doses)]
        intervals = [params[f'interval_{i}'] for i in range(num_doses - 1)]
        
        # Print schedule
        print("  Schedule:", end=" ")
        for i, (d, iv) in enumerate(zip(doses[:-1], intervals)):
            print(f"D{i}={d:.1f}mg@{sum(intervals[:i]):.1f}d", end=", ")
        print(f"D{num_doses-1}={doses[-1]:.1f}mg@{sum(intervals):.1f}d")
        
        # Simulate
        results = simulator.simulate(doses, intervals, total_time=total_time)
        
        # Calculate objective
        objective = calculate_objective(results, penalize_regrowth=True)
        
        # Print results
        survival_final = results['tumor_cells'][-1] / results['tumor_cells'][0] * 100
        print(f"  Final survival: {survival_final:.2f}%, Objective: {objective:.4f}")
        
        # Update BO
        is_new_best = bo.update(params, objective)
        if is_new_best:
            print(f"  ✓ NEW BEST!")
        
        print()
    
    print("="*70)
    print("OPTIMIZATION COMPLETE!")
    print("="*70)
    print()
    
    best_params, best_objective = bo.get_best_parameters()
    return best_params, bo


# ============================================================================
# BASELINE MANUAL DOSING STRATEGIES
# ============================================================================

def create_manual_schedules(num_doses=5, total_drug=125, custom_strategy=None):
    """
    Create baseline manual dosing schedules for comparison.
    
    Parameters:
    -----------
    num_doses : int
        Number of doses
    total_drug : float
        Total drug amount to use
    custom_strategy : dict or None
        Custom strategy: {'name': 'MyStrategy', 'doses': [...], 'intervals': [...]}
        If provided, only this strategy will be used.
        If None, all baseline strategies will be generated.
    
    Returns:
    --------
    schedules : dict
        Dictionary of {name: (doses, intervals)}
    """
    schedules = {}
    
    # If custom strategy provided, use only that
    if custom_strategy is not None:
        name = custom_strategy.get('name', 'Custom')
        doses = custom_strategy['doses']
        intervals = custom_strategy['intervals']
        
        # Validate
        if len(doses) != num_doses:
            raise ValueError(f"Custom strategy must have {num_doses} doses, got {len(doses)}")
        if len(intervals) != num_doses - 1:
            raise ValueError(f"Custom strategy must have {num_doses-1} intervals, got {len(intervals)}")
        
        schedules[name] = (doses, intervals)
        return schedules
    
    # Strategy 1: Uniform dosing (equal doses, equal intervals)
    uniform_dose = total_drug / num_doses
    uniform_interval = 60 / (num_doses - 1)  # Spread over 60 days
    schedules['Uniform'] = (
        [uniform_dose] * num_doses,
        [uniform_interval] * (num_doses - 1)
    )
    
    # Strategy 2: Front-loaded (high initial, tapering)
    front_doses = [total_drug * (2**(num_doses-1-i)) / (2**num_doses - 1) for i in range(num_doses)]
    front_intervals = [8] * (num_doses - 1)
    schedules['Front-loaded'] = (front_doses, front_intervals)
    
    # Strategy 3: Back-loaded (low initial, increasing)
    back_doses = front_doses[::-1]
    back_intervals = [8] * (num_doses - 1)
    schedules['Back-loaded'] = (back_doses, back_intervals)
    
    # Strategy 4: Weekly dosing
    weekly_doses = [total_drug / num_doses] * num_doses
    weekly_intervals = [7] * (num_doses - 1)
    schedules['Weekly'] = (weekly_doses, weekly_intervals)
    
    return schedules


# ============================================================================
# COMPARISON AND VISUALIZATION
# ============================================================================

def compare_strategies(simulator, bo_params, num_doses=5, custom_strategy=None):
    """
    Compare BO-optimized schedule against manual baselines.
    
    Parameters:
    -----------
    custom_strategy : dict or None
        If provided, compares only BO vs this custom strategy
    """
    print("="*70)
    print("COMPARING STRATEGIES")
    print("="*70)
    print()
    
    # Extract BO schedule
    bo_doses = [bo_params[f'dose_{i}'] for i in range(num_doses)]
    bo_intervals = [bo_params[f'interval_{i}'] for i in range(num_doses - 1)]
    
    # Get manual schedules (or just custom one)
    total_drug = sum(bo_doses)
    manual_schedules = create_manual_schedules(num_doses, total_drug, custom_strategy=custom_strategy)
    
    # Add BO schedule
    all_schedules = {'BO-Optimized': (bo_doses, bo_intervals)}
    all_schedules.update(manual_schedules)
    
    # Simulate all strategies
    results_dict = {}
    objectives = {}
    
    for name, (doses, intervals) in all_schedules.items():
        results = simulator.simulate(doses, intervals)
        objective = calculate_objective(results, penalize_regrowth=True)
        results_dict[name] = results
        objectives[name] = objective
        
        final_survival = results['tumor_cells'][-1] / results['tumor_cells'][0] * 100
        print(f"{name:20s}: Final survival = {final_survival:6.2f}%, Objective = {objective:8.4f}")
    
    print()
    
    # Find best
    best_strategy = max(objectives, key=objectives.get)
    print(f"🏆 Best strategy: {best_strategy} (Objective = {objectives[best_strategy]:.4f})")
    print()
    
    return results_dict, objectives


def plot_results(results_dict, objectives, save_path='results'):
    """
    Create visualization of all strategies.
    """
    Path(save_path).mkdir(exist_ok=True)
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Tumor Treatment Comparison: BO vs Manual Strategies', fontsize=16, fontweight='bold')
    
    # Color scheme
    colors = {
        'BO-Optimized': 'red',
        'Uniform': 'blue',
        'Front-loaded': 'green',
        'Back-loaded': 'orange',
        'Weekly': 'purple'
    }
    
    # Plot 1: Tumor survival percentage (clearer than absolute count)
    ax1 = axes[0, 0]
    for name, results in results_dict.items():
        times = results['times']
        cells = results['tumor_cells']
        survival_pct = (cells / cells[0]) * 100  # Percentage of initial
        ax1.plot(times, survival_pct, label=name, color=colors.get(name, 'gray'), linewidth=2)
    
    ax1.set_xlabel('Time (days)', fontsize=11)
    ax1.set_ylabel('Tumor Survival (%)', fontsize=11)
    ax1.set_title('Tumor Cell Survival (% of Initial)', fontsize=12, fontweight='bold')
    ax1.legend(fontsize=9)
    ax1.grid(True, alpha=0.3)
    ax1.axhline(y=100, color='red', linestyle='--', alpha=0.3, label='Initial size')
    ax1.set_ylim(bottom=0)
    
    # Plot 2: Survival rate (% of initial)
    ax2 = axes[0, 1]
    for name, results in results_dict.items():
        times = results['times']
        cells = results['tumor_cells']
        survival = (cells / cells[0]) * 100
        ax2.plot(times, survival, label=name, color=colors.get(name, 'gray'), linewidth=2)
    
    ax2.set_xlabel('Time (days)', fontsize=11)
    ax2.set_ylabel('Survival Rate (%)', fontsize=11)
    ax2.set_title('Tumor Survival Rate', fontsize=12, fontweight='bold')
    ax2.legend(fontsize=9)
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=100, color='black', linestyle='--', alpha=0.3)
    
    # Plot 3: Objective scores
    ax3 = axes[1, 0]
    names = list(objectives.keys())
    scores = list(objectives.values())
    bars = ax3.bar(names, scores, color=[colors.get(n, 'gray') for n in names])
    
    # Highlight best
    best_idx = scores.index(max(scores))
    bars[best_idx].set_edgecolor('gold')
    bars[best_idx].set_linewidth(3)
    
    ax3.set_ylabel('Objective Score', fontsize=11)
    ax3.set_title('Objective Comparison (Higher is Better)', fontsize=12, fontweight='bold')
    ax3.tick_params(axis='x', rotation=45)
    ax3.grid(True, axis='y', alpha=0.3)
    
    # Plot 4: Dosing schedules
    ax4 = axes[1, 1]
    for name, results in results_dict.items():
        dose_times = results['dose_times']
        doses = results['doses']
        ax4.scatter(dose_times, doses, label=name, color=colors.get(name, 'gray'), s=100, alpha=0.7)
        ax4.plot(dose_times, doses, color=colors.get(name, 'gray'), alpha=0.3, linestyle='--')
    
    ax4.set_xlabel('Time (days)', fontsize=11)
    ax4.set_ylabel('Dose Amount (mg)', fontsize=11)
    ax4.set_title('Dosing Schedules', fontsize=12, fontweight='bold')
    ax4.legend(fontsize=9)
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{save_path}/comparison_plot.png', dpi=300, bbox_inches='tight')
    print(f"✓ Plot saved: {save_path}/comparison_plot.png")
    
    return fig


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print()
    print("╔" + "═"*68 + "╗")
    print("║" + " "*10 + "TUMOR TREATMENT OPTIMIZATION WITH BAYESIAN OPTIMIZATION" + " "*3 + "║")
    print("╚" + "═"*68 + "╝")
    print()
    print("This simulation demonstrates:")
    print("  • Tumor cell growth dynamics (Gompertz model)")
    print("  • Drug treatment with multiple doses")
    print("  • Bayesian Optimization to find optimal dosing schedule")
    print("  • Comparison: BO vs. manual strategies")
    print()
    # input("Press Enter to start optimization...")  # Commented for non-interactive runs
    print()
    
    # ========================================================================
    # CONFIGURATION
    # ========================================================================
    
    # Simulation parameters
    NUM_DOSES = 5
    NUM_ITERATIONS = 25  # BO iterations (increase for better results)
    TOTAL_TIME = 75  # days
    
    # ========================================================================
    # CUSTOM MANUAL STRATEGY (OPTIONAL)
    # ========================================================================
    # To test your own manual strategy, uncomment and edit this:
    # 
    # CUSTOM_STRATEGY = {
    #     'name': 'My Custom Strategy',  # Name for your strategy
    #     'doses': [40, 35, 30, 25, 20],  # 5 dose amounts in mg
    #     'intervals': [7, 7, 7, 7]       # 4 intervals in days
    # }
    #
    # Then change compare_strategies() call to include: custom_strategy=CUSTOM_STRATEGY
    # This will compare ONLY your strategy vs BO (no other baselines)
    # ========================================================================
    
    CUSTOM_STRATEGY = None  # Set to None to use all baseline strategies
    
    # Parameter ranges
    DOSE_RANGE = (0.0, 50.0)      # mg per dose
    INTERVAL_RANGE = (2.0, 15.0)  # days between doses
    
    # Tumor biology parameters
    # NOTE: These are tuned so treatment actually REDUCES tumor!
    INITIAL_CELLS = 1e9           # 1 billion cells
    GROWTH_RATE = 0.08            # Intrinsic growth (1/day) - REDUCED
    CARRYING_CAPACITY = 2e9       # Max tumor size
    DRUG_KILL_RATE = 0.08         # Drug efficacy (per mg per day) - INCREASED 4x
    DRUG_DECAY_RATE = 0.25        # Drug elimination (1/day) - slightly slower
    
    # ========================================================================
    
    # Step 1: Create tumor simulator
    print("Creating tumor simulator...")
    simulator = TumorSimulator(
        initial_cells=INITIAL_CELLS,
        growth_rate=GROWTH_RATE,
        carrying_capacity=CARRYING_CAPACITY,
        drug_kill_rate=DRUG_KILL_RATE,
        drug_decay_rate=DRUG_DECAY_RATE
    )
    print("✓ Tumor simulator initialized")
    print(f"  Initial cells: {INITIAL_CELLS:.0e}")
    print(f"  Growth rate: {GROWTH_RATE}")
    print(f"  Drug kill rate: {DRUG_KILL_RATE}")
    print()
    
    # Step 2: Run Bayesian Optimization
    best_params, bo = run_bo_optimization(
        simulator=simulator,
        num_doses=NUM_DOSES,
        num_iterations=NUM_ITERATIONS,
        dose_range=DOSE_RANGE,
        interval_range=INTERVAL_RANGE,
        total_time=TOTAL_TIME
    )
    
    # Step 3: Print best schedule
    print("OPTIMAL SCHEDULE FOUND BY BO:")
    print("="*70)
    print(f"{'Day':<10} {'Dose (mg)':<15} {'Interval':<15}")
    print("-"*70)
    
    current_day = 0
    for i in range(NUM_DOSES):
        dose = best_params[f'dose_{i}']
        if i < NUM_DOSES - 1:
            interval = best_params[f'interval_{i}']
            print(f"{current_day:<10.1f} {dose:<15.2f} {interval:<15.1f} days")
            current_day += interval
        else:
            print(f"{current_day:<10.1f} {dose:<15.2f} (final dose)")
    
    print("-"*70)
    total_drug = sum([best_params[f'dose_{i}'] for i in range(NUM_DOSES)])
    print(f"Total drug: {total_drug:.2f} mg")
    print(f"Treatment duration: {current_day:.1f} days")
    print()
    
    # Step 4: Compare with manual strategies
    results_dict, objectives = compare_strategies(
        simulator, 
        best_params, 
        num_doses=NUM_DOSES,
        custom_strategy=CUSTOM_STRATEGY  # Pass custom strategy if provided
    )
    
    # Step 5: Visualize
    print("Generating plots...")
    fig = plot_results(results_dict, objectives, save_path='results')
    print()
    
    # Step 6: Save results
    print("Saving results...")
    bo.save_history('results/bo_optimization_history.json')
    
    # Save comparison data
    comparison_data = {
        'best_params': best_params,
        'objectives': objectives,
        'num_doses': NUM_DOSES,
        'total_time': TOTAL_TIME
    }
    
    with open('results/comparison_summary.json', 'w') as f:
        json.dump(comparison_data, f, indent=2)
    
    print("✓ Results saved to 'results/' folder")
    print()
    
    print("="*70)
    print("✓ OPTIMIZATION COMPLETE!")
    print("="*70)
    print()
    print("Summary:")
    print(f"  • BO found optimal schedule after {NUM_ITERATIONS} iterations")
    print(f"  • Best BO objective: {objectives['BO-Optimized']:.4f}")
    print(f"  • Compared against {len(objectives)-1} manual strategies")
    
    if objectives['BO-Optimized'] == max(objectives.values()):
        print(f"  • 🏆 BO outperformed all manual strategies!")
    else:
        best_manual = max([k for k in objectives.keys() if k != 'BO-Optimized'], 
                         key=lambda k: objectives[k])
        improvement = objectives['BO-Optimized'] - objectives[best_manual]
        print(f"  • ⚠ Best manual strategy ({best_manual}) was better by {-improvement:.4f}")
    
    print()
    print("Files generated:")
    print("  • results/comparison_plot.png")
    print("  • results/bo_optimization_history.json")
    print("  • results/comparison_summary.json")
    print()
    
    # plt.show()  # Uncomment to display plots interactively

