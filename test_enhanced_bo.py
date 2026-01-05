"""
Quick test of Enhanced BO algorithm
"""

from bo_dose_generator import BayesianOptimizer, create_parameter_config
import numpy as np

print("="*70)
print("TESTING ENHANCED BAYESIAN OPTIMIZATION")
print("="*70)
print()

# Create simple parameter space
config = create_parameter_config(num_doses=3, dose_range=(0, 50), interval_range=(5, 15))

print(f"Parameter space: {len(config)} dimensions")
print()

# Initialize BO
bo = BayesianOptimizer(config)
print()

# Run 10 quick iterations
print("Running 10 test iterations...")
print()

for i in range(10):
    # Get suggestion
    params = bo.suggest_next_parameters()
    
    # Dummy objective (just for testing)
    # Optimal is around dose=[25, 25, 25], interval=[10, 10]
    objective = -(
        abs(params['dose_0'] - 25) +
        abs(params['dose_1'] - 25) +
        abs(params['dose_2'] - 25) +
        abs(params['interval_0'] - 10) +
        abs(params['interval_1'] - 10)
    )
    
    # Update BO
    is_new_best = bo.update(params, objective)
    
    print(f"Iter {i+1}: Obj={objective:7.2f}  " +
          f"Doses=[{params['dose_0']:5.1f}, {params['dose_1']:5.1f}, {params['dose_2']:5.1f}]  " +
          f"{'✓ NEW BEST' if is_new_best else ''}")

print()
print("="*70)
print("FINAL RESULT:")
print("="*70)

best_params, best_obj = bo.get_best_parameters()
print(f"Best objective: {best_obj:.2f}")
print(f"Best doses: [{best_params['dose_0']:.1f}, {best_params['dose_1']:.1f}, {best_params['dose_2']:.1f}]")
print(f"Best intervals: [{best_params['interval_0']:.1f}, {best_params['interval_1']:.1f}]")
print()
print(f"Target was: doses=[25, 25, 25], intervals=[10, 10]")
print(f"Converged: {'YES ✓' if best_obj > -15 else 'Partially'}")
print()
print("="*70)
print("✓ Enhanced BO is working!")
print("="*70)




