#!/bin/bash
# Quick launcher for tumor simulation with BO
# Usage: bash RUN_SIMULATION.sh

echo "=========================================="
echo "  Tumor Treatment Optimization with BO"
echo "=========================================="
echo ""
echo "Starting simulation..."
echo ""

# Run the simulation
python3 tumor_simulation_with_bo.py

echo ""
echo "=========================================="
echo "  Simulation Complete!"
echo "=========================================="
echo ""
echo "Check the results/ folder for outputs:"
echo "  - comparison_plot.png (visualization)"
echo "  - bo_optimization_history.json (BO data)"
echo "  - comparison_summary.json (results)"
echo ""




