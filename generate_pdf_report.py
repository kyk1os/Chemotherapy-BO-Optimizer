"""
Generate PDF Report for Tumor Simulation with Bayesian Optimization

Creates a comprehensive PDF report including:
- Executive summary
- BO optimization results
- Strategy comparison
- Visualization plots
- Detailed parameters
"""

import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from pathlib import Path
from datetime import datetime


def load_results():
    """Load results from JSON files."""
    with open('results/comparison_summary.json', 'r') as f:
        summary = json.load(f)
    
    with open('results/bo_optimization_history.json', 'r') as f:
        history = json.load(f)
    
    return summary, history


def create_title_page(pdf, summary):
    """Create title page."""
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_subplot(111)
    ax.axis('off')
    
    # Title
    ax.text(0.5, 0.85, 'Tumor Treatment Optimization', 
            ha='center', fontsize=24, fontweight='bold')
    ax.text(0.5, 0.80, 'Using Bayesian Optimization', 
            ha='center', fontsize=20, fontweight='bold')
    
    # Subtitle
    ax.text(0.5, 0.72, 'Comparative Analysis Report', 
            ha='center', fontsize=16, style='italic', color='gray')
    
    # Date
    date_str = datetime.now().strftime('%B %d, %Y')
    ax.text(0.5, 0.65, f'Generated: {date_str}', 
            ha='center', fontsize=12, color='gray')
    
    # Summary box
    summary_text = f"""
    STUDY PARAMETERS
    
    • Number of doses: {summary['num_doses']}
    • Simulation time: {summary['total_time']} days
    • Strategies compared: {len(summary['objectives'])}
    • Optimization approach: Bayesian Optimization (Gryffin)
    """
    
    # Background box
    rect = Rectangle((0.15, 0.35), 0.7, 0.25, 
                     facecolor='lightblue', alpha=0.2, edgecolor='blue', linewidth=2)
    ax.add_patch(rect)
    
    ax.text(0.5, 0.47, summary_text.strip(), 
            ha='center', va='center', fontsize=11, 
            family='monospace', linespacing=1.8)
    
    # Footer
    ax.text(0.5, 0.1, 'Bayesian Optimization for Cancer Treatment Scheduling', 
            ha='center', fontsize=10, color='gray', style='italic')
    
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def create_executive_summary_page(pdf, summary, history):
    """Create executive summary page."""
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_subplot(111)
    ax.axis('off')
    
    # Title
    ax.text(0.5, 0.95, 'Executive Summary', 
            ha='center', fontsize=18, fontweight='bold')
    
    # Best strategy
    best_strategy = max(summary['objectives'], key=summary['objectives'].get)
    best_score = summary['objectives'][best_strategy]
    
    # Key findings
    y_pos = 0.88
    line_height = 0.05
    
    findings = [
        ('KEY FINDINGS', 'bold', 14),
        ('', 'normal', 10),
        (f"🏆 Best Strategy: {best_strategy}", 'bold', 12),
        (f"   Objective Score: {best_score:.4f}", 'normal', 11),
        ('', 'normal', 10),
        ('STRATEGY COMPARISON', 'bold', 14),
        ('', 'normal', 10),
    ]
    
    for text, weight, size in findings:
        if text:
            ax.text(0.1, y_pos, text, fontsize=size, fontweight=weight)
        y_pos -= line_height
    
    # Objective scores table
    sorted_strategies = sorted(summary['objectives'].items(), 
                               key=lambda x: x[1], reverse=True)
    
    table_y = y_pos
    for i, (strategy, score) in enumerate(sorted_strategies):
        marker = '🏆' if i == 0 else f'  {i+1}.'
        color = 'green' if i == 0 else 'black'
        
        ax.text(0.12, table_y, f'{marker} {strategy}', 
                fontsize=10, color=color, fontweight='bold' if i == 0 else 'normal')
        ax.text(0.65, table_y, f'{score:.4f}', 
                fontsize=10, color=color, family='monospace')
        table_y -= 0.04
    
    # BO Performance
    y_pos = table_y - 0.08
    ax.text(0.1, y_pos, 'BAYESIAN OPTIMIZATION PERFORMANCE', 
            fontsize=14, fontweight='bold')
    y_pos -= 0.06
    
    # Extract BO stats
    bo_scores = [h['objective'] for h in history]
    initial_score = bo_scores[0]
    final_score = bo_scores[-1]
    best_score_iter = max(bo_scores)
    improvement = final_score - initial_score
    
    bo_stats = [
        f"• Total iterations: {len(history)}",
        f"• Initial objective: {initial_score:.4f}",
        f"• Final objective: {final_score:.4f}",
        f"• Best objective found: {best_score_iter:.4f}",
        f"• Improvement: {improvement:.4f} ({improvement/abs(initial_score)*100:.1f}%)",
    ]
    
    for stat in bo_stats:
        ax.text(0.12, y_pos, stat, fontsize=10)
        y_pos -= 0.04
    
    # Optimal schedule found
    y_pos -= 0.06
    ax.text(0.1, y_pos, 'OPTIMAL SCHEDULE (BO)', 
            fontsize=14, fontweight='bold')
    y_pos -= 0.05
    
    best_params = summary['best_params']
    num_doses = summary['num_doses']
    
    # Header
    ax.text(0.12, y_pos, 'Day', fontsize=9, fontweight='bold')
    ax.text(0.30, y_pos, 'Dose (mg)', fontsize=9, fontweight='bold')
    ax.text(0.50, y_pos, 'Interval', fontsize=9, fontweight='bold')
    y_pos -= 0.03
    
    # Draw line
    ax.plot([0.12, 0.7], [y_pos+0.01, y_pos+0.01], 'k-', linewidth=0.5)
    y_pos -= 0.02
    
    current_day = 0
    total_drug = 0
    
    for i in range(num_doses):
        dose = best_params[f'dose_{i}']
        total_drug += dose
        
        ax.text(0.12, y_pos, f'{current_day:.1f}', fontsize=9, family='monospace')
        ax.text(0.30, y_pos, f'{dose:.2f}', fontsize=9, family='monospace')
        
        if i < num_doses - 1:
            interval = best_params[f'interval_{i}']
            ax.text(0.50, y_pos, f'{interval:.1f} days', fontsize=9)
            current_day += interval
        else:
            ax.text(0.50, y_pos, '(final)', fontsize=9, style='italic')
        
        y_pos -= 0.03
    
    # Total
    y_pos -= 0.01
    ax.plot([0.12, 0.7], [y_pos+0.01, y_pos+0.01], 'k-', linewidth=0.5)
    y_pos -= 0.02
    ax.text(0.12, y_pos, 'TOTAL:', fontsize=9, fontweight='bold')
    ax.text(0.30, y_pos, f'{total_drug:.2f} mg', fontsize=9, fontweight='bold')
    ax.text(0.50, y_pos, f'{current_day:.1f} days', fontsize=9, fontweight='bold')
    
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def create_convergence_plot(pdf, history):
    """Create BO convergence plot."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5))
    fig.suptitle('Bayesian Optimization Convergence', fontsize=16, fontweight='bold')
    
    iterations = [h['iteration'] + 1 for h in history]
    objectives = [h['objective'] for h in history]
    
    # Running best
    best_so_far = []
    current_best = -np.inf
    for obj in objectives:
        current_best = max(current_best, obj)
        best_so_far.append(current_best)
    
    # Plot 1: Objective over iterations
    ax1.plot(iterations, objectives, 'o-', label='Observed', alpha=0.6, markersize=6)
    ax1.plot(iterations, best_so_far, 'r-', label='Best so far', linewidth=2)
    ax1.set_xlabel('Iteration', fontsize=12)
    ax1.set_ylabel('Objective Score', fontsize=12)
    ax1.set_title('Optimization Progress', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Improvement histogram
    improvements = np.diff(best_so_far)
    significant_improvements = [i+1 for i, imp in enumerate(improvements) if imp > 0]
    
    ax2.bar(significant_improvements, 
            [improvements[i-1] for i in significant_improvements],
            color='green', alpha=0.7)
    ax2.set_xlabel('Iteration', fontsize=12)
    ax2.set_ylabel('Improvement', fontsize=12)
    ax2.set_title('Significant Improvements', fontsize=13, fontweight='bold')
    ax2.grid(True, axis='y', alpha=0.3)
    
    if len(significant_improvements) > 0:
        ax2.text(0.95, 0.95, f'{len(significant_improvements)} improvements',
                transform=ax2.transAxes, ha='right', va='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                fontsize=10)
    
    plt.tight_layout()
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def create_main_comparison_plot(pdf):
    """Include the main comparison plot from PNG."""
    # Load the existing plot
    from PIL import Image
    
    img = Image.open('results/comparison_plot.png')
    
    fig = plt.figure(figsize=(11, 8.5))
    ax = fig.add_subplot(111)
    ax.imshow(img)
    ax.axis('off')
    
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def create_parameter_analysis_page(pdf, summary, history):
    """Analyze parameter evolution."""
    fig = plt.figure(figsize=(11, 8.5))
    fig.suptitle('Parameter Evolution Analysis', fontsize=16, fontweight='bold')
    
    num_doses = summary['num_doses']
    
    # Extract dose and interval values over iterations
    dose_values = {i: [] for i in range(num_doses)}
    interval_values = {i: [] for i in range(num_doses - 1)}
    objectives = []
    
    for h in history:
        params = h['params']
        objectives.append(h['objective'])
        
        for i in range(num_doses):
            dose_values[i].append(params[f'dose_{i}'])
        
        for i in range(num_doses - 1):
            interval_values[i].append(params[f'interval_{i}'])
    
    # Plot doses
    ax1 = plt.subplot(2, 2, 1)
    for i in range(num_doses):
        ax1.plot(dose_values[i], 'o-', label=f'Dose {i}', alpha=0.7, markersize=4)
    ax1.set_xlabel('Iteration', fontsize=10)
    ax1.set_ylabel('Dose Amount (mg)', fontsize=10)
    ax1.set_title('Dose Evolution', fontsize=12, fontweight='bold')
    ax1.legend(fontsize=8, loc='best')
    ax1.grid(True, alpha=0.3)
    
    # Plot intervals
    ax2 = plt.subplot(2, 2, 2)
    for i in range(num_doses - 1):
        ax2.plot(interval_values[i], 's-', label=f'Interval {i}', alpha=0.7, markersize=4)
    ax2.set_xlabel('Iteration', fontsize=10)
    ax2.set_ylabel('Interval (days)', fontsize=10)
    ax2.set_title('Interval Evolution', fontsize=12, fontweight='bold')
    ax2.legend(fontsize=8, loc='best')
    ax2.grid(True, alpha=0.3)
    
    # Plot total drug over iterations
    ax3 = plt.subplot(2, 2, 3)
    total_drugs = [sum(dose_values[i][j] for i in range(num_doses)) 
                   for j in range(len(objectives))]
    
    scatter = ax3.scatter(total_drugs, objectives, c=range(len(objectives)), 
                         cmap='viridis', s=50, alpha=0.7)
    ax3.set_xlabel('Total Drug (mg)', fontsize=10)
    ax3.set_ylabel('Objective Score', fontsize=10)
    ax3.set_title('Total Drug vs Objective', fontsize=12, fontweight='bold')
    ax3.grid(True, alpha=0.3)
    plt.colorbar(scatter, ax=ax3, label='Iteration')
    
    # Plot treatment duration vs objective
    ax4 = plt.subplot(2, 2, 4)
    durations = [sum(interval_values[i][j] for i in range(num_doses - 1))
                 for j in range(len(objectives))]
    
    scatter = ax4.scatter(durations, objectives, c=range(len(objectives)),
                         cmap='plasma', s=50, alpha=0.7)
    ax4.set_xlabel('Treatment Duration (days)', fontsize=10)
    ax4.set_ylabel('Objective Score', fontsize=10)
    ax4.set_title('Duration vs Objective', fontsize=12, fontweight='bold')
    ax4.grid(True, alpha=0.3)
    plt.colorbar(scatter, ax=ax4, label='Iteration')
    
    plt.tight_layout()
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def create_methodology_page(pdf):
    """Create methodology description page."""
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_subplot(111)
    ax.axis('off')
    
    # Title
    ax.text(0.5, 0.95, 'Methodology', 
            ha='center', fontsize=18, fontweight='bold')
    
    y_pos = 0.88
    
    sections = [
        ('TUMOR MODEL', [
            'Gompertz growth model with carrying capacity',
            '  dN/dt = r·N·ln(K/N) - k_drug·C·N',
            '',
            'Parameters:',
            '  • Initial cells: 1×10⁹ cells',
            '  • Growth rate: 0.15 day⁻¹',
            '  • Carrying capacity: 2×10⁹ cells',
            '  • Drug kill rate: 0.02 (mg·day)⁻¹',
            '  • Drug decay rate: 0.3 day⁻¹',
        ]),
        ('', ['']),
        ('OPTIMIZATION ALGORITHM', [
            'Bayesian Optimization with Gryffin framework',
            '',
            'Parameter Space:',
            f'  • Dose amounts: 0-50 mg (continuous)',
            f'  • Intervals: 2-15 days (continuous)',
            f'  • Total dimensions: 9 parameters',
            '',
            'Acquisition Strategy:',
            '  • Intelligent random search (fallback)',
            '  • Explore-exploit balance',
            '  • Sequential optimization',
        ]),
        ('', ['']),
        ('OBJECTIVE FUNCTION', [
            'Minimize tumor survival with regrowth penalty:',
            '',
            '  Objective = -(w₁·S_final + w₂·S_avg + w₃·AUC + w₄·P_regrowth)',
            '              + B_monotonic',
            '',
            'Where:',
            '  • S_final: Final survival rate (%)',
            '  • S_avg: Average survival in 2nd half',
            '  • AUC: Area under survival curve',
            '  • P_regrowth: Regrowth penalty',
            '  • B_monotonic: Monotonic decline bonus',
            '',
            'Weights: w₁=1.0, w₂=0.3, w₃=0.1, w₄=0.5',
        ]),
        ('', ['']),
        ('BASELINE STRATEGIES', [
            '1. Uniform: Equal doses, equal spacing',
            '2. Front-loaded: High initial, tapering',
            '3. Back-loaded: Low initial, increasing',
            '4. Weekly: Fixed 7-day intervals',
            '',
            'All strategies use same total drug amount',
        ]),
    ]
    
    for title, lines in sections:
        if title:
            ax.text(0.1, y_pos, title, fontsize=12, fontweight='bold')
            y_pos -= 0.03
        
        for line in lines:
            if line.startswith('  '):
                ax.text(0.15, y_pos, line.strip(), fontsize=9, family='monospace')
            else:
                ax.text(0.12, y_pos, line, fontsize=9)
            y_pos -= 0.025
    
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()


def generate_pdf_report():
    """Generate complete PDF report."""
    print("="*70)
    print("GENERATING PDF REPORT")
    print("="*70)
    print()
    
    # Load results
    print("Loading results...")
    summary, history = load_results()
    print(f"  ✓ Loaded {len(history)} BO iterations")
    print(f"  ✓ Loaded {len(summary['objectives'])} strategies")
    print()
    
    # Create PDF
    pdf_path = 'results/tumor_optimization_report.pdf'
    print(f"Creating PDF: {pdf_path}")
    
    with PdfPages(pdf_path) as pdf:
        print("  • Page 1: Title page")
        create_title_page(pdf, summary)
        
        print("  • Page 2: Executive summary")
        create_executive_summary_page(pdf, summary, history)
        
        print("  • Page 3: BO convergence analysis")
        create_convergence_plot(pdf, history)
        
        print("  • Page 4: Main comparison plots")
        create_main_comparison_plot(pdf)
        
        print("  • Page 5: Parameter evolution analysis")
        create_parameter_analysis_page(pdf, summary, history)
        
        print("  • Page 6: Methodology")
        create_methodology_page(pdf)
        
        # Set PDF metadata
        d = pdf.infodict()
        d['Title'] = 'Tumor Treatment Optimization with Bayesian Optimization'
        d['Author'] = 'BO Optimization System'
        d['Subject'] = 'Cancer Treatment Scheduling'
        d['Keywords'] = 'Bayesian Optimization, Cancer Treatment, Drug Scheduling'
        d['CreationDate'] = datetime.now()
    
    print()
    print("="*70)
    print("✓ PDF REPORT GENERATED!")
    print("="*70)
    print()
    print(f"Location: {pdf_path}")
    print(f"Pages: 6")
    print()
    print("Contents:")
    print("  1. Title Page")
    print("  2. Executive Summary")
    print("  3. Convergence Analysis")
    print("  4. Strategy Comparison Plots")
    print("  5. Parameter Evolution Analysis")
    print("  6. Methodology")
    print()


if __name__ == "__main__":
    try:
        generate_pdf_report()
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print()
        print("Please run the simulation first:")
        print("  python3 tumor_simulation_with_bo.py")
        print()
    except Exception as e:
        print(f"Error generating PDF: {e}")
        import traceback
        traceback.print_exc()




