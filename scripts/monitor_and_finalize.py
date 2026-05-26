"""
Monitor research execution and finalize once complete
Watches for output files and generates conclusions when ready
"""

import os
import time
import json
from pathlib import Path
from datetime import datetime


def wait_for_research_completion(output_dir: str, timeout_seconds: int = 600) -> bool:
    """
    Wait for research execution to complete
    Checks for presence of key output files
    """
    start_time = time.time()
    check_interval = 10  # seconds

    key_files = [
        'conditional_performance_by_regime.csv',
        'runner_analysis.csv',
        'regime_research_results.json',
    ]

    print(f"\nMonitoring research completion...")
    print(f"Looking for key files: {key_files}")
    print(f"Timeout: {timeout_seconds} seconds\n")

    while time.time() - start_time < timeout_seconds:
        found_files = []
        missing_files = []

        for fname in key_files:
            fpath = os.path.join(output_dir, fname)
            if os.path.exists(fpath):
                file_size = os.path.getsize(fpath)
                found_files.append(f"{fname} ({file_size} bytes)")
            else:
                missing_files.append(fname)

        if found_files:
            elapsed = int(time.time() - start_time)
            print(f"[{elapsed}s] Found files: {len(found_files)}/{len(key_files)}")
            for f in found_files:
                print(f"      ✓ {f}")

        if not missing_files:
            print("\n✓ All key files found - research appears complete!")
            return True

        elapsed = int(time.time() - start_time)
        remaining = timeout_seconds - elapsed
        print(f"[{elapsed}s] Waiting... ({remaining}s remaining)")
        print(f"      Missing: {', '.join(missing_files)}\n")

        time.sleep(check_interval)

    print(f"\n✗ Timeout reached - research may not be complete")
    return False


def generate_final_conclusions(output_dir: str):
    """Generate final conclusions from completed research"""
    print("\n" + "=" * 80)
    print("GENERATING FINAL CONCLUSIONS")
    print("=" * 80)

    try:
        from generate_conclusions import ResearchConclusionGenerator

        generator = ResearchConclusionGenerator(output_dir)
        final_conclusions = generator.generate_final_conclusions_document()

        print("✓ Final conclusions generated")
        return True

    except Exception as e:
        print(f"✗ Error generating conclusions: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def verify_research_outputs(output_dir: str) -> Dict[str, bool]:
    """Verify all expected output files exist"""
    expected_files = {
        'regime_filter_research.md': 'Main research report',
        'conditional_performance_by_regime.csv': 'Performance comparison',
        'runner_analysis.csv': 'Runner extraction analysis',
        'yearly_regime_stability.csv': 'Yearly stability',
        'compression_percentile_analysis.csv': 'Percentile analysis',
        'parameter_robustness.csv': 'Parameter robustness',
        'cost_sensitivity.csv': 'Cost sensitivity',
        'regime_research_results.json': 'Complete research results',
        'robustness_test_results.json': 'Robustness test results',
        'research_summary.json': 'Research summary',
        'FINAL_CONCLUSIONS.md': 'Final conclusions',
    }

    print("\n" + "=" * 80)
    print("VERIFYING OUTPUT FILES")
    print("=" * 80)

    results = {}
    found_count = 0

    for filename, description in expected_files.items():
        filepath = os.path.join(output_dir, filename)
        exists = os.path.exists(filepath)
        results[filename] = exists

        if exists:
            file_size = os.path.getsize(filepath)
            status = "✓"
            found_count += 1
            detail = f"({file_size} bytes)"
        else:
            status = "✗"
            detail = "(missing)"

        print(f"{status} {filename:45} {description:30} {detail}")

    completion_pct = (found_count / len(expected_files)) * 100
    print(f"\nCompletion: {found_count}/{len(expected_files)} ({completion_pct:.0f}%)")

    return results


def main():
    """Main monitoring and finalization flow"""
    print("\n" + "=" * 80)
    print("RESEARCH MONITORING AND FINALIZATION")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    output_dir = r"C:\Users\86640\london_breakout\output"

    # Wait for research completion
    research_complete = wait_for_research_completion(output_dir, timeout_seconds=900)

    if research_complete:
        # Give a few extra seconds for file writes to complete
        time.sleep(5)

        # Generate final conclusions
        conclusions_ok = generate_final_conclusions(output_dir)

        # Verify outputs
        results = verify_research_outputs(output_dir)

        # Summary
        print("\n" + "=" * 80)
        print("RESEARCH EXECUTION SUMMARY")
        print("=" * 80)

        if conclusions_ok:
            print("\n✓ RESEARCH COMPLETE WITH CONCLUSIONS")
        else:
            print("\n⚠ Research complete but conclusions generation failed")

        print("\nNext steps:")
        print("1. Review regime_filter_research.md for detailed analysis")
        print("2. Review FINAL_CONCLUSIONS.md for key findings")
        print("3. Check CSV files for detailed breakdowns:")
        print("   - conditional_performance_by_regime.csv")
        print("   - runner_analysis.csv")
        print("   - yearly_regime_stability.csv")
        print("4. Review robustness_test_results.json for validation evidence")

    else:
        print("\n✗ Research did not complete within timeout")
        print("  Check execute_regime_research.py logs for errors")

    print("\n" + "=" * 80)
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80 + "\n")


if __name__ == '__main__':
    main()
