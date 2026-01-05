"""
Example: How to Test Your Own Custom Dosing Strategy

This example shows how to:
1. Define your own manual dosing strategy
2. Compare it against BO-optimized strategy
3. See which performs better
"""

import numpy as np
from tumor_simulation_with_bo import (
    TumorSimulator, 
    BayesianOptimizer,
    create_parameter_config,
    run_bo_optimization,
    compare_strategies,
    plot_results
)


# ============================================================================
# STEP 1: Define Your Custom Strategy
# ============================================================================

# Example 1: Your own schedule
MY_CUSTOM_STRATEGY = {
    'name': 'My Custom Strategy',
    'doses': [40, 35, 30, 25, 20],      # 5 doses in mg
    'intervals': [7, 7, 7, 7]            # 4 intervals in days (weekly dosing)
}

# Example 2: Aggressive early treatment
AGGRESSIVE_STRATEGY = {
    'name': 'Aggressive Early',
    'doses': [50, 50, 30, 20, 10],      # Front-load with max doses
    'intervals': [3, 5, 7, 10]           # Increasing intervals
}

# Example 3: Gradual escalation
GRADUAL_ESCALATION = {
    'name': 'Gradual Escalation',
    'doses': [10, 20, 30, 40, 50],      # Slowly increase
    'intervals': [10, 10, 10, 10]        # Equal spacing
}

# Choose which one to test (or create your own!)
STRATEGY_TO_TEST = MY_CUSTOM_STRATEGY  # Change this to test different strategies


# ============================================================================
# STEP 2: Run Simulation
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("TESTING CUSTOM STRATEGY AGAINST BO")
    print("="*70)
    print()
    
    # Configuration
    NUM_DOSES = 5
    NUM_ITERATIONS = 20  # Can be lower for quick testing
    
    # Create simulator
    print("Creating tumor simulator...")
    simulator = TumorSimulator(
        initial_cells=1e9,
        growth_rate=0.08,
        carrying_capacity=2e9,
        drug_kill_rate=0.08,
        drug_decay_rate=0.25
    )
    print("✓ Simulator ready")
    print()
    
    # Run BO optimization
    print("Running BO optimization...")
    best_params, bo = run_bo_optimization(
        simulator=simulator,
        num_doses=NUM_DOSES,
        num_iterations=NUM_ITERATIONS,
        dose_range=(0.0, 50.0),
        interval_range=(2.0, 15.0),
        total_time=75
    )
    
    # Compare BO vs your custom strategy
    print()
    print("="*70)
    print(f"COMPARING: BO vs {STRATEGY_TO_TEST['name']}")
    print("="*70)
    print()
    
    results_dict, objectives = compare_strategies(
        simulator,
        best_params,
        num_doses=NUM_DOSES,
        custom_strategy=STRATEGY_TO_TEST  # Your strategy here!
    )
    
    # Visualize
    print()
    print("Generating comparison plot...")
    fig = plot_results(results_dict, objectives, save_path='results')
    print()
    
    # Detailed comparison
    print("="*70)
    print("DETAILED COMPARISON")
    print("="*70)
    
    bo_result = results_dict['BO-Optimized']
    custom_result = results_dict[STRATEGY_TO_TEST['name']]
    
    bo_survival = bo_result['tumor_cells'][-1] / bo_result['tumor_cells'][0] * 100
    custom_survival = custom_result['tumor_cells'][-1] / custom_result['tumor_cells'][0] * 100
    
    print()
    print(f"{'Strategy':<30} {'Final Survival':<20} {'Objective':<15} {'Winner'}")
    print("-"*70)
    
    winner = "🏆" if objectives['BO-Optimized'] > objectives[STRATEGY_TO_TEST['name']] else ""
    print(f"{'BO-Optimized':<30} {bo_survival:>6.2f}%              {objectives['BO-Optimized']:>10.4f}    {winner}")
    
    winner = "🏆" if objectives[STRATEGY_TO_TEST['name']] > objectives['BO-Optimized'] else ""
    print(f"{STRATEGY_TO_TEST['name']:<30} {custom_survival:>6.2f}%              {objectives[STRATEGY_TO_TEST['name']]:>10.4f}    {winner}")
    
    print()
    
    # Verdict
    if objectives['BO-Optimized'] > objectives[STRATEGY_TO_TEST['name']]:
        improvement = objectives['BO-Optimized'] - objectives[STRATEGY_TO_TEST['name']]
        print(f"✓ BO outperformed your strategy by {improvement:.4f}")
    else:
        improvement = objectives[STRATEGY_TO_TEST['name']] - objectives['BO-Optimized']
        print(f"✓ Your strategy outperformed BO by {improvement:.4f}!")
        print(f"  Great job! Consider using this schedule.")
    
    print()
    print("="*70)
    print("Files saved:")
    print("  • results/comparison_plot.png")
    print("  • results/bo_optimization_history.json")
    print("  • results/comparison_summary.json")
    print("="*70)




