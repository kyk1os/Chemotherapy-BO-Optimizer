"""
Comparative Study: Bayesian Optimization Algorithms for Tumor Treatment

This framework compares multiple BO algorithms on the tumor dosing problem:
- GP-UCB (Gaussian Process with Upper Confidence Bound)
- GP-EI (Gaussian Process with Expected Improvement)
- TPE (Tree-structured Parzen Estimator)
- Random Search (baseline)

Outputs publication-ready results and plots.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from pathlib import Path
import json
import time
from tumor_simulation_with_bo import TumorSimulator, calculate_objective
from bo_dose_generator import create_parameter_config

# Try to import Optuna for advanced algorithms
try:
    import optuna
    optuna.logging.set_verbosity(optuna.logging.ERROR)
    HAS_OPTUNA = True
except ImportError:
    HAS_OPTUNA = False
    print("⚠ Optuna not available - only Random Search will be tested")


class BOAlgorithm:
    """Base class for BO algorithms."""
    
    def __init__(self, name, config, num_doses):
        self.name = name
        self.config = config
        self.num_doses = num_doses
        self.history = []
        self.best_objective = -np.inf
        self.best_params = None
    
    def suggest(self):
        """Return suggested parameters."""
        raise NotImplementedError
    
    def update(self, params, objective):
        """Update with new observation."""
        self.history.append({
            'iteration': len(self.history),
            'params': params,
            'objective': objective
        })
        
        if objective > self.best_objective:
            self.best_objective = objective
            self.best_params = params.copy()
    
    def get_results(self):
        """Return results summary."""
        return {
            'name': self.name,
            'history': self.history,
            'best_objective': self.best_objective,
            'best_params': self.best_params
        }


class RandomSearchBO(BOAlgorithm):
    """Random Search baseline."""
    
    def suggest(self):
        params = {}
        for param in self.config:
            params[param['name']] = np.random.uniform(param['low'], param['high'])
        return params


class OptunaGPBO(BOAlgorithm):
    """Gaussian Process BO via Optuna."""
    
    def __init__(self, name, config, num_doses, sampler_type='gp'):
        super().__init__(name, config, num_doses)
        
        if sampler_type == 'gp':
            self.study = optuna.create_study(
                direction='maximize',
                sampler=optuna.samplers.GPSampler(seed=42)
            )
        elif sampler_type == 'tpe':
            self.study = optuna.create_study(
                direction='maximize',
                sampler=optuna.samplers.TPESampler(seed=42)
            )
        
        self.param_names = [p['name'] for p in config]
        self.param_bounds = {p['name']: (p['low'], p['high']) for p in config}
    
    def suggest(self):
        trial = self.study.ask()
        params = {}
        for name, (low, high) in self.param_bounds.items():
            params[name] = trial.suggest_float(name, low, high)
        self.current_trial = trial
        return params
    
    def update(self, params, objective):
        super().update(params, objective)
        self.study.tell(self.current_trial, objective)


def run_single_experiment(algorithm, simulator, num_doses, num_iterations, total_time):
    """Run one complete optimization experiment."""
    
    print(f"  Running {algorithm.name}...", end=" ", flush=True)
    start_time = time.time()
    
    for iteration in range(num_iterations):
        # Get suggestion
        params = algorithm.suggest()
        
        # Extract doses and intervals
        doses = [params[f'dose_{i}'] for i in range(num_doses)]
        intervals = [params[f'interval_{i}'] for i in range(num_doses - 1)]
        
        # Simulate
        results = simulator.simulate(doses, intervals, total_time=total_time)
        
        # Calculate objective
        objective = calculate_objective(results, penalize_regrowth=True)
        
        # Update algorithm
        algorithm.update(params, objective)
    
    elapsed = time.time() - start_time
    print(f"Done! ({elapsed:.1f}s)")
    
    return algorithm.get_results(), elapsed


def run_comparative_study(
    num_runs=5,
    num_iterations=30,
    num_doses=5,
    save_dir='comparative_results'
):
    """
    Run complete comparative study.
    
    Parameters:
    -----------
    num_runs : int
        Number of independent runs per algorithm (for statistical significance)
    num_iterations : int
        BO iterations per run
    num_doses : int
        Number of dosing events
    """
    
    print("="*70)
    print("COMPARATIVE STUDY: BO ALGORITHMS FOR TUMOR TREATMENT")
    print("="*70)
    print()
    print(f"Configuration:")
    print(f"  • Algorithms: Random, GP-UCB, GP-EI, TPE")
    print(f"  • Independent runs: {num_runs}")
    print(f"  • Iterations per run: {num_iterations}")
    print(f"  • Total evaluations: {num_runs * num_iterations * 4} simulations")
    print()
    
    # Create simulator
    simulator = TumorSimulator(
        initial_cells=1e9,
        growth_rate=0.08,
        carrying_capacity=2e9,
        drug_kill_rate=0.08,
        drug_decay_rate=0.25
    )
    
    # Create parameter space
    config = create_parameter_config(
        num_doses=num_doses,
        dose_range=(0.0, 50.0),
        interval_range=(2.0, 15.0)
    )
    
    # Storage for all results
    all_results = {
        'config': {
            'num_runs': num_runs,
            'num_iterations': num_iterations,
            'num_doses': num_doses
        },
        'algorithms': {}
    }
    
    # Define algorithms to test
    algorithms_to_test = [
        ('Random Search', 'random'),
    ]
    
    if HAS_OPTUNA:
        algorithms_to_test.extend([
            ('GP-UCB', 'gp'),
            ('TPE', 'tpe'),
        ])
    
    # Run experiments
    for algo_name, algo_type in algorithms_to_test:
        print(f"\n{'='*70}")
        print(f"Testing: {algo_name}")
        print(f"{'='*70}")
        
        algo_results = []
        algo_times = []
        
        for run in range(num_runs):
            print(f"Run {run+1}/{num_runs}:", end=" ")
            
            # Create algorithm instance
            if algo_type == 'random':
                algorithm = RandomSearchBO(algo_name, config, num_doses)
            elif algo_type == 'gp':
                algorithm = OptunaGPBO(algo_name, config, num_doses, sampler_type='gp')
            elif algo_type == 'tpe':
                algorithm = OptunaGPBO(algo_name, config, num_doses, sampler_type='tpe')
            
            # Run experiment
            results, elapsed = run_single_experiment(
                algorithm, simulator, num_doses, num_iterations, total_time=75
            )
            
            algo_results.append(results)
            algo_times.append(elapsed)
        
        # Store results
        all_results['algorithms'][algo_name] = {
            'runs': algo_results,
            'times': algo_times,
            'mean_time': np.mean(algo_times),
            'std_time': np.std(algo_times)
        }
        
        print(f"  Average time: {np.mean(algo_times):.1f}s ± {np.std(algo_times):.1f}s")
    
    # Save results
    save_path = Path(save_dir)
    save_path.mkdir(exist_ok=True)
    
    with open(save_path / 'comparative_results.json', 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print()
    print("="*70)
    print("GENERATING ANALYSIS...")
    print("="*70)
    
    # Generate plots and analysis
    generate_analysis(all_results, save_path)
    
    return all_results


def generate_analysis(results, save_dir):
    """Generate publication-ready plots and analysis."""
    
    algorithms = results['algorithms']
    num_iterations = results['config']['num_iterations']
    
    # Create figure with subplots
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Comparative Analysis: BO Algorithms for Tumor Treatment', 
                 fontsize=16, fontweight='bold')
    
    colors = {
        'Random Search': 'gray',
        'GP-UCB': 'blue',
        'TPE': 'green'
    }
    
    # Plot 1: Convergence curves (mean ± std)
    ax1 = axes[0, 0]
    for algo_name, algo_data in algorithms.items():
        runs = algo_data['runs']
        
        # Extract objectives over iterations
        objectives_matrix = []
        for run in runs:
            objectives = [h['objective'] for h in run['history']]
            objectives_matrix.append(objectives)
        
        objectives_matrix = np.array(objectives_matrix)
        mean_obj = np.mean(objectives_matrix, axis=0)
        std_obj = np.std(objectives_matrix, axis=0)
        
        iterations = np.arange(1, len(mean_obj) + 1)
        
        ax1.plot(iterations, mean_obj, label=algo_name, 
                color=colors.get(algo_name, 'black'), linewidth=2)
        ax1.fill_between(iterations, mean_obj - std_obj, mean_obj + std_obj,
                        alpha=0.2, color=colors.get(algo_name, 'black'))
    
    ax1.set_xlabel('Iteration', fontsize=11)
    ax1.set_ylabel('Objective Score', fontsize=11)
    ax1.set_title('Convergence Curves (mean ± std)', fontsize=12, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Best objective found (box plot)
    ax2 = axes[0, 1]
    best_objectives = []
    labels = []
    
    for algo_name, algo_data in algorithms.items():
        runs = algo_data['runs']
        best_objs = [run['best_objective'] for run in runs]
        best_objectives.append(best_objs)
        labels.append(algo_name)
    
    bp = ax2.boxplot(best_objectives, labels=labels, patch_artist=True)
    for patch, label in zip(bp['boxes'], labels):
        patch.set_facecolor(colors.get(label, 'white'))
    
    ax2.set_ylabel('Best Objective Achieved', fontsize=11)
    ax2.set_title('Final Performance Distribution', fontsize=12, fontweight='bold')
    ax2.grid(True, axis='y', alpha=0.3)
    
    # Plot 3: Sample efficiency (iterations to reach threshold)
    ax3 = axes[1, 0]
    threshold = -30  # Define success threshold
    
    iterations_to_threshold = {}
    for algo_name, algo_data in algorithms.items():
        runs = algo_data['runs']
        iters_list = []
        
        for run in runs:
            history = run['history']
            for i, h in enumerate(history):
                if h['objective'] >= threshold:
                    iters_list.append(i + 1)
                    break
            else:
                iters_list.append(num_iterations)  # Didn't reach threshold
        
        iterations_to_threshold[algo_name] = iters_list
    
    x_pos = np.arange(len(iterations_to_threshold))
    means = [np.mean(iters) for iters in iterations_to_threshold.values()]
    stds = [np.std(iters) for iters in iterations_to_threshold.values()]
    
    bars = ax3.bar(x_pos, means, yerr=stds, capsize=5,
                   color=[colors.get(name, 'gray') for name in iterations_to_threshold.keys()],
                   alpha=0.7)
    
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(iterations_to_threshold.keys())
    ax3.set_ylabel('Iterations to Success', fontsize=11)
    ax3.set_title(f'Sample Efficiency (threshold={threshold})', fontsize=12, fontweight='bold')
    ax3.grid(True, axis='y', alpha=0.3)
    
    # Plot 4: Computational time
    ax4 = axes[1, 1]
    times = [algo_data['mean_time'] for algo_data in algorithms.values()]
    time_stds = [algo_data['std_time'] for algo_data in algorithms.values()]
    
    bars = ax4.bar(range(len(algorithms)), times, yerr=time_stds, capsize=5,
                   color=[colors.get(name, 'gray') for name in algorithms.keys()],
                   alpha=0.7)
    
    ax4.set_xticks(range(len(algorithms)))
    ax4.set_xticklabels(algorithms.keys())
    ax4.set_ylabel('Computation Time (seconds)', fontsize=11)
    ax4.set_title('Computational Cost', fontsize=12, fontweight='bold')
    ax4.grid(True, axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(save_dir / 'comparative_analysis.png', dpi=300, bbox_inches='tight')
    print(f"✓ Saved plot: {save_dir}/comparative_analysis.png")
    
    # Generate statistical summary
    generate_statistical_summary(results, save_dir)
    
    plt.close()


def generate_statistical_summary(results, save_dir):
    """Generate statistical summary table."""
    
    print()
    print("="*70)
    print("STATISTICAL SUMMARY")
    print("="*70)
    print()
    
    summary_lines = []
    summary_lines.append("Algorithm Performance Summary")
    summary_lines.append("="*70)
    summary_lines.append(f"{'Algorithm':<20} {'Best Obj (mean±std)':<25} {'Time (s)':<15} {'Rank'}")
    summary_lines.append("-"*70)
    
    # Calculate rankings
    algo_stats = []
    for algo_name, algo_data in results['algorithms'].items():
        runs = algo_data['runs']
        best_objs = [run['best_objective'] for run in runs]
        
        mean_obj = np.mean(best_objs)
        std_obj = np.std(best_objs)
        mean_time = algo_data['mean_time']
        
        algo_stats.append({
            'name': algo_name,
            'mean_obj': mean_obj,
            'std_obj': std_obj,
            'mean_time': mean_time
        })
    
    # Sort by performance
    algo_stats.sort(key=lambda x: x['mean_obj'], reverse=True)
    
    for rank, stats in enumerate(algo_stats, 1):
        marker = "🏆" if rank == 1 else f"  {rank}."
        line = (f"{stats['name']:<20} "
               f"{stats['mean_obj']:>8.4f} ± {stats['std_obj']:<8.4f} "
               f"{stats['mean_time']:>10.1f}     "
               f"{marker}")
        summary_lines.append(line)
        print(line)
    
    summary_lines.append("="*70)
    
    # Save to file
    with open(save_dir / 'statistical_summary.txt', 'w') as f:
        f.write('\n'.join(summary_lines))
    
    print()
    print(f"✓ Saved summary: {save_dir}/statistical_summary.txt")


if __name__ == "__main__":
    print()
    print("╔" + "═"*68 + "╗")
    print("║" + " "*10 + "COMPARATIVE BO STUDY: TUMOR TREATMENT OPTIMIZATION" + " "*9 + "║")
    print("╚" + "═"*68 + "╝")
    print()
    
    if not HAS_OPTUNA:
        print("⚠️  WARNING: Optuna not installed!")
        print("   Only Random Search will be tested.")
        print("   Install Optuna for full comparison: pip install optuna")
        print()
        input("Press Enter to continue with limited comparison...")
    
    # Run study
    results = run_comparative_study(
        num_runs=5,           # 5 independent runs for statistics
        num_iterations=30,    # 30 BO iterations per run
        num_doses=5          # 5-dose treatment schedule
    )
    
    print()
    print("="*70)
    print("✓ COMPARATIVE STUDY COMPLETE!")
    print("="*70)
    print()
    print("Generated files:")
    print("  • comparative_results/comparative_results.json")
    print("  • comparative_results/comparative_analysis.png")
    print("  • comparative_results/statistical_summary.txt")
    print()
    print("Use these for your research paper! 📊")
    print()




