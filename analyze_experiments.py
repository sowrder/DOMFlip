#!/usr/bin/env python3
"""
HIERARCHICAL COMBINATORIAL DISTRIBUTION TESTER
Advanced interactive analysis with Rich terminal UI
"""

import json
import glob
import os
import numpy as np
import pandas as pd
from scipy import stats
from datetime import datetime
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# Import Rich for beautiful terminal UI
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm, IntPrompt, FloatPrompt
from rich.progress import Progress
from rich import box
from rich.text import Text

# Initialize Rich console
console = Console()


# ============================================================================
# DATA LOADING & PROCESSING
# ============================================================================

def load_all_experiments():
    """Load all experiment JSON files"""
    experiments = []
    
    json_files = glob.glob("experiments_*.json")
    
    if not json_files:
        console.print("[red]❌ No experiment files found![/red]")
        return []
    
    with Progress() as progress:
        task = progress.add_task("[cyan]Loading experiments...", total=len(json_files))
        
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    experiments.append(data)
                    progress.update(task, advance=1, description=f"[cyan]Loading {os.path.basename(json_file)}...")
            except Exception as e:
                console.print(f"[red]✗ Failed to load {json_file}: {e}[/red]")
    
    console.print(f"[green]✓ Loaded {len(experiments)} experiment files[/green]")
    return experiments


def file_management_menu():
    """Standalone file management menu"""
    import webbrowser
    
    console.clear()
    console.print(Panel.fit("🗑️  FILE MANAGEMENT", border_style="red"))
    
    while True:
        # Show current files
        json_files = sorted(glob.glob("experiments_*.json"))
        html_files = sorted(glob.glob("*.html"))
        pkl_files = sorted(glob.glob("lambda_matrices_*.pkl"))
        txt_files = sorted(glob.glob("*.txt"))
        all_files = json_files + html_files + pkl_files + txt_files
        
        if not all_files:
            console.print("[yellow]⚠ No files found![/yellow]")
            return
        
        # Show summary
        table = Table(title="Current Files", box=box.SIMPLE)
        table.add_column("Type", style="cyan", width=15)
        table.add_column("Count", style="yellow", width=10)
        table.add_column("Total Size", style="green", width=15)
        
        file_types = {
            "Experiments (.json)": json_files,
            "Plots (.html)": html_files,
            "Matrices (.pkl)": pkl_files,
            "Reports (.txt)": txt_files
        }
        
        for type_name, files in file_types.items():
            count = len(files)
            total_size = sum(os.path.getsize(f) for f in files)
            if total_size > 1024*1024:
                size_display = f"{total_size/(1024*1024):.1f} MB"
            elif total_size > 1024:
                size_display = f"{total_size/1024:.1f} KB"
            else:
                size_display = f"{total_size} B"
            
            table.add_row(type_name, str(count), size_display)
        
        console.print(table)
        
        console.print(f"\n[bold cyan]🗑️  DELETE OPTIONS[/bold cyan]")
        console.print("  [red]1.[/red] Delete specific experiment")
        console.print("  [red]2.[/red] Delete all auto_* experiments")
        console.print("  [red]3.[/red] Delete all test_* experiments")
        console.print("  [red]4.[/red] Delete all plot files (.html)")
        console.print("  [red]5.[/red] Delete all matrix files (.pkl, .json)")
        console.print("  [red]6.[/red] Delete all text reports (.txt)")
        console.print("  [red]7.[/red] Clean old files (keep latest 5)")
        console.print("  [red]8.[/red] Delete ALL files (DANGEROUS!)")
        console.print("  [cyan]9.[/cyan] Open file explorer here")
        console.print("  [green]0.[/green] Back to main menu")
        
        choice = Prompt.ask("\n[bright_white]Select action (0-9)[/bright_white]", 
                          choices=[str(i) for i in range(10)])
        
        if choice == '0':
            return
        
        elif choice == '1':
            # Show experiments for deletion
            experiments = load_all_experiments()
            show_experiment_selection(experiments)  # This now has deletion built-in
        
        elif choice == '2':
            confirm = Confirm.ask("[red bold]⚠️ DELETE ALL auto_* experiments?[/red bold]")
            if confirm:
                deleted = 0
                for json_file in json_files:
                    if "experiments_auto_" in json_file:
                        try:
                            os.remove(json_file)
                            deleted += 1
                        except:
                            pass
                console.print(f"[green]✓ Deleted {deleted} auto experiments[/green]")
        
        elif choice == '3':
            confirm = Confirm.ask("[red bold]⚠️ DELETE ALL test_* experiments?[/red bold]")
            if confirm:
                deleted = 0
                for json_file in json_files:
                    if "experiments_test_" in json_file:
                        try:
                            os.remove(json_file)
                            deleted += 1
                        except:
                            pass
                console.print(f"[green]✓ Deleted {deleted} test experiments[/green]")
        
        elif choice == '4':
            confirm = Confirm.ask("[red bold]⚠️ DELETE ALL plot files?[/red bold]")
            if confirm:
                deleted = 0
                for html_file in html_files:
                    try:
                        os.remove(html_file)
                        deleted += 1
                    except:
                        pass
                console.print(f"[green]✓ Deleted {deleted} plot files[/green]")
        
        elif choice == '5':
            confirm = Confirm.ask("[red bold]⚠️ DELETE ALL matrix files?[/red bold]")
            if confirm:
                deleted = 0
                for pattern in ["lambda_matrices_*.pkl", "lambda_matrices_*.json"]:
                    for file in glob.glob(pattern):
                        try:
                            os.remove(file)
                            deleted += 1
                        except:
                            pass
                console.print(f"[green]✓ Deleted {deleted} matrix files[/green]")
        
        elif choice == '6':
            confirm = Confirm.ask("[red bold]⚠️ DELETE ALL text reports?[/red bold]")
            if confirm:
                deleted = 0
                for txt_file in txt_files:
                    try:
                        os.remove(txt_file)
                        deleted += 1
                    except:
                        pass
                console.print(f"[green]✓ Deleted {deleted} text reports[/green]")
        
        elif choice == '7':
            confirm = Confirm.ask("[yellow]Keep only latest 5 files of each type?[/yellow]")
            if confirm:
                # Clean each type
                for files, name in [(json_files, "experiments"), 
                                  (html_files, "plots"),
                                  (pkl_files, "matrices"),
                                  (txt_files, "reports")]:
                    if files:
                        sorted_files = sorted(files, key=os.path.getmtime, reverse=True)
                        for old_file in sorted_files[5:]:
                            try:
                                os.remove(old_file)
                            except:
                                pass
                console.print("[green]✓ Kept latest 5 files of each type[/green]")
        
        elif choice == '8':
            confirm = Confirm.ask("[red bold blink]⚠️ ⚠️ ⚠️ DELETE ALL FILES? (NO UNDO!)[/red bold blink]")
            if confirm:
                confirm2 = Confirm.ask("[red bold]ARE YOU ABSOLUTELY SURE?[/red bold]")
                if confirm2:
                    deleted = 0
                    for file in all_files:
                        try:
                            os.remove(file)
                            deleted += 1
                        except:
                            pass
                    console.print(f"[red]🗑️  Deleted ALL {deleted} files[/red]")
        
        elif choice == '9':
            # Open file explorer
            try:
                import subprocess
                cwd = os.getcwd()
                if os.name == 'nt':  # Windows
                    subprocess.run(['explorer', cwd])
                elif os.name == 'posix':  # macOS/Linux
                    subprocess.run(['open', cwd] if sys.platform == 'darwin' else ['xdg-open', cwd])
                console.print(f"[green]✓ Opened file explorer[/green]")
            except:
                console.print("[yellow]⚠ Could not open file explorer[/yellow]")
        
        input("\nPress Enter to continue...")

def create_experiment_dataframe(experiments, selected_indices):
    """Create comprehensive DataFrame with all raw data"""
    records = []
    
    with Progress() as progress:
        task = progress.add_task("[cyan]Processing experiment data...", total=len(selected_indices))
        
        for exp_idx in selected_indices:
            exp = experiments[exp_idx]
            exp_label = exp.get("metadata", {}).get("experiment_label", f"Exp_{exp_idx}")
            baseline_end = exp.get("metadata", {}).get("baseline_end", 0)
            interaction_end = exp.get("metadata", {}).get("interaction_end", 1000)
            
            if "observations" in exp:
                for obs in exp["observations"]:
                    depth = obs.get("element_depth")
                    element_coord = obs.get("element_coord")
                    tau1_raw = obs.get("tau1_raw", [])
                    timestamps = obs.get("timestamps", [])
                    observation_id = obs.get("observation_id")
                    
                    if depth is not None and tau1_raw and timestamps:
                        for t, tau in zip(timestamps, tau1_raw):
                            if t <= baseline_end:
                                phase = 'baseline'
                            elif t <= interaction_end:
                                phase = 'active'
                            else:
                                phase = 'deactivate'
                            
                            records.append({
                                "experiment": exp_label,
                                "experiment_idx": exp_idx,
                                "depth": depth,
                                "element_coord": tuple(element_coord) if isinstance(element_coord, list) else element_coord,
                                "observation_id": observation_id,
                                "tau1": tau,
                                "timestamp": t,
                                "phase": phase,
                                "cycle_rate": 1000 / tau if tau > 0 else 0,
                                "baseline_end": baseline_end,
                                "interaction_end": interaction_end
                            })
            
            progress.update(task, advance=1)
    
    if records:
        df = pd.DataFrame(records)
        console.print(f"[green]✓ Created DataFrame with {len(df):,} measurements[/green]")
        return df
    else:
        console.print("[red]⚠️ No data created![/red]")
        return pd.DataFrame()


# ============================================================================
# INTERACTIVE EXPERIMENT SELECTION WITH RICH
# ============================================================================

def show_experiment_selection(experiments):
    """Show experiment selection table with sorting AND deletion options"""
    
    console.clear()
    console.print(Panel.fit("📋 EXPERIMENT SELECTION & MANAGEMENT", border_style="cyan"))
    
    # Natural sorting key function
    def natural_sort_key(s):
        import re
        return [int(text) if text.isdigit() else text.lower() 
                for text in re.split(r'(\d+)', s)]
    
    # Create list of (index, experiment, label) tuples
    experiment_list = []
    for idx, exp in enumerate(experiments):
        metadata = exp.get("metadata", {})
        exp_label = metadata.get("experiment_label", f"Exp_{idx}")
        experiment_list.append((idx, exp, exp_label))
    
    # Sort by natural_sort_key on the label
    sorted_experiment_list = sorted(experiment_list, key=lambda x: natural_sort_key(x[2]))
    
    # Create sorted_indices_map and sorted_experiments_display
    sorted_indices_map = {}
    sorted_experiments_display = []
    
    for sorted_idx, (original_idx, exp, exp_label) in enumerate(sorted_experiment_list):
        sorted_indices_map[sorted_idx] = original_idx
        sorted_experiments_display.append((original_idx, exp))
    
    # Display table
    table = Table(title="Available Experiments", 
                 box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("#", style="cyan", width=4)
    table.add_column("Group", style="dim", width=8)
    table.add_column("Experiment Label", style="green", width=25)
    table.add_column("Observations", style="yellow", width=10)
    table.add_column("Measurements", style="blue", width=12)
    table.add_column("Size", style="white", width=10)
    table.add_column("File", style="dim", width=20)
    
    # Find corresponding JSON files
    json_files = glob.glob("experiments_*.json")
    file_size_map = {}
    for json_file in json_files:
        try:
            size = os.path.getsize(json_file)
            # Extract label from filename
            basename = os.path.basename(json_file)
            if basename.startswith("experiments_"):
                label = basename[12:-5]  # Remove "experiments_" and ".json"
                file_size_map[label] = (json_file, size)
        except:
            pass
    
    # Group for display
    current_prefix = None
    
    for sorted_idx, (original_idx, exp) in enumerate(sorted_experiments_display):
        metadata = exp.get("metadata", {})
        exp_label = metadata.get("experiment_label", f"Exp_{original_idx}")
        obs_count = len(exp.get("observations", []))
        
        # Count measurements
        total_measurements = 0
        if "observations" in exp:
            for obs in exp["observations"]:
                total_measurements += len(obs.get("tau1_raw", []))
        
        # Extract prefix for grouping display
        import re
        parts = re.split(r'(\d+)', exp_label)
        prefix_parts = []
        for part in parts:
            if part.isdigit():
                break
            prefix_parts.append(part)
        prefix = ''.join(prefix_parts)
        if not prefix:
            prefix = exp_label
        
        # Clean up prefix for display
        if prefix.endswith('_'):
            prefix = prefix[:-1]
        
        # Color coding
        if prefix.startswith("auto"):
            group_color = "yellow"
            label_color = "yellow"
        elif prefix.startswith("test"):
            group_color = "cyan"
            label_color = "cyan"
        elif prefix.startswith("run"):
            group_color = "green"
            label_color = "green"
        elif prefix.startswith("exp"):
            group_color = "magenta"
            label_color = "magenta"
        else:
            group_color = "dim"
            label_color = "white"
        
        # Show group name only when it changes
        group_display = f"[{group_color}]{prefix}[/{group_color}]" if prefix != current_prefix else ""
        current_prefix = prefix
        
        # Get file size
        file_info = file_size_map.get(exp_label, (None, 0))
        file_size = file_info[1]
        file_name = os.path.basename(file_info[0]) if file_info[0] else "N/A"
        
        # Format size
        if file_size > 1024*1024:
            size_display = f"{file_size/(1024*1024):.1f} MB"
        elif file_size > 1024:
            size_display = f"{file_size/1024:.1f} KB"
        else:
            size_display = f"{file_size} B"
        
        table.add_row(
            str(sorted_idx),
            group_display,
            f"[{label_color}]{exp_label}[/{label_color}]",
            f"{obs_count:,}",
            f"{total_measurements:,}",
            size_display,
            f"[dim]{file_name[:18]}...[/dim]" if len(file_name) > 18 else f"[dim]{file_name}[/dim]"
        )
    
    console.print(table)
    
    # Also show other related files
    console.print(f"\n[bold cyan]📁 RELATED FILES ON DISK[/bold cyan]")
    
    html_files = sorted(glob.glob("*.html"))
    pkl_files = sorted(glob.glob("lambda_matrices_*.pkl"))
    txt_files = sorted(glob.glob("*.txt"))
    
    file_counts = {
        "Experiments": len(json_files),
        "HTML plots": len(html_files),
        "Matrix files": len(pkl_files),
        "Text reports": len(txt_files)
    }
    
    for file_type, count in file_counts.items():
        console.print(f"  [dim]{file_type}:[/dim] {count} files")
    
    console.print(f"\n[bold cyan]⚙️  SELECTION & MANAGEMENT OPTIONS[/bold cyan]")
    console.print("  [yellow]Selection:[/yellow]")
    console.print("    • [cyan]Single[/cyan]: '0' (sorted number)")
    console.print("    • [cyan]Range[/cyan]: '0-5' (sorted indices)")
    console.print("    • [cyan]Group[/cyan]: 'test_*' (all test experiments)")
    console.print("    • [cyan]All[/cyan]: 'all' or press Enter")
    
    console.print("  [yellow]Deletion:[/yellow]")
    console.print("    • [red]d #[/red] - Delete single experiment (e.g., 'd 0')")
    console.print("    • [red]da[/red] - Delete all auto experiments")
    console.print("    • [red]dt[/red] - Delete all test experiments")
    console.print("    • [red]dp[/red] - Delete all plots (.html files)")
    console.print("    • [red]dm[/red] - Delete all matrix files (.pkl, .json)")
    console.print("    • [red]dr[/red] - Delete all text reports (.txt)")
    console.print("    • [red]dc[/red] - Clean old files (keep latest 5 of each)")
    
    command = Prompt.ask("\n[bright_white]Enter selection or command[/bright_white]", default="all")
    
    # Handle deletion commands first
    if command.startswith('d '):
        # Delete single experiment
        try:
            sorted_idx = int(command[2:].strip())
            if sorted_idx in sorted_indices_map:
                original_idx = sorted_indices_map[sorted_idx]
                exp_label = experiments[original_idx].get("metadata", {}).get("experiment_label", f"Exp_{original_idx}")
                
                confirm = Confirm.ask(f"[red bold]⚠️  DELETE experiment '{exp_label}'?[/red bold]")
                if confirm:
                    # Find and delete the JSON file
                    json_file = f"experiments_{exp_label}.json"
                    if os.path.exists(json_file):
                        os.remove(json_file)
                        console.print(f"[green]✓ Deleted: {json_file}[/green]")
                    
                    # Also delete associated plots if they exist
                    for pattern in [f"*{exp_label}*.html", f"*{exp_label}*.png", f"*{exp_label}*.txt"]:
                        for file in glob.glob(pattern):
                            try:
                                os.remove(file)
                                console.print(f"[dim]  Also deleted: {os.path.basename(file)}[/dim]")
                            except:
                                pass
                    
                    # Reload experiments
                    experiments = load_all_experiments()
                    return show_experiment_selection(experiments)  # Recursive refresh
                else:
                    console.print("[yellow]Deletion cancelled[/yellow]")
                    return show_experiment_selection(experiments)
            else:
                console.print("[red]❌ Invalid experiment number[/red]")
                return show_experiment_selection(experiments)
        except ValueError:
            console.print("[red]❌ Invalid format. Use 'd 0' to delete experiment #0[/red]")
            return show_experiment_selection(experiments)
    
    elif command == 'da':
        # Delete all auto experiments
        confirm = Confirm.ask("[red bold]⚠️  DELETE ALL auto_* experiments?[/red bold]")
        if confirm:
            deleted = 0
            for json_file in json_files:
                if "experiments_auto_" in json_file:
                    try:
                        os.remove(json_file)
                        # Also delete associated files
                        basename = os.path.basename(json_file)[12:-5]  # Extract label
                        for pattern in [f"*{basename}*.html", f"*{basename}*.png", f"*{basename}*.txt"]:
                            for file in glob.glob(pattern):
                                try:
                                    os.remove(file)
                                except:
                                    pass
                        deleted += 1
                    except:
                        pass
            console.print(f"[green]✓ Deleted {deleted} auto experiments[/green]")
            experiments = load_all_experiments()
            return show_experiment_selection(experiments)
    
    elif command == 'dt':
        # Delete all test experiments
        confirm = Confirm.ask("[red bold]⚠️  DELETE ALL test_* experiments?[/red bold]")
        if confirm:
            deleted = 0
            for json_file in json_files:
                if "experiments_test_" in json_file:
                    try:
                        os.remove(json_file)
                        basename = os.path.basename(json_file)[12:-5]
                        for pattern in [f"*{basename}*.html", f"*{basename}*.png", f"*{basename}*.txt"]:
                            for file in glob.glob(pattern):
                                try:
                                    os.remove(file)
                                except:
                                    pass
                        deleted += 1
                    except:
                        pass
            console.print(f"[green]✓ Deleted {deleted} test experiments[/green]")
            experiments = load_all_experiments()
            return show_experiment_selection(experiments)
    
    elif command == 'dp':
        # Delete all plots
        confirm = Confirm.ask("[red bold]⚠️  DELETE ALL plot files (.html)?[/red bold]")
        if confirm:
            deleted = 0
            for html_file in html_files:
                try:
                    os.remove(html_file)
                    deleted += 1
                except:
                    pass
            console.print(f"[green]✓ Deleted {deleted} plot files[/green]")
            return show_experiment_selection(experiments)
    
    elif command == 'dm':
        # Delete all matrix files
        confirm = Confirm.ask("[red bold]⚠️  DELETE ALL matrix files (.pkl, .json)?[/red bold]")
        if confirm:
            deleted = 0
            for pattern in ["lambda_matrices_*.pkl", "lambda_matrices_*.json"]:
                for file in glob.glob(pattern):
                    try:
                        os.remove(file)
                        deleted += 1
                    except:
                        pass
            console.print(f"[green]✓ Deleted {deleted} matrix files[/green]")
            return show_experiment_selection(experiments)
    
    elif command == 'dr':
        # Delete all text reports
        confirm = Confirm.ask("[red bold]⚠️  DELETE ALL text reports (.txt)?[/red bold]")
        if confirm:
            deleted = 0
            for txt_file in txt_files:
                try:
                    os.remove(txt_file)
                    deleted += 1
                except:
                    pass
            console.print(f"[green]✓ Deleted {deleted} text reports[/green]")
            return show_experiment_selection(experiments)
    
    elif command == 'dc':
        # Clean old files (keep latest 5)
        confirm = Confirm.ask("[yellow]Keep only latest 5 files of each type?[/yellow]")
        if confirm:
            # Keep latest 5 JSON files
            json_files_sorted = sorted(json_files, key=os.path.getmtime, reverse=True)
            for old_file in json_files_sorted[5:]:
                try:
                    os.remove(old_file)
                    console.print(f"[dim]  Deleted old: {os.path.basename(old_file)}[/dim]")
                except:
                    pass
            
            # Keep latest 5 HTML files
            html_files_sorted = sorted(html_files, key=os.path.getmtime, reverse=True)
            for old_file in html_files_sorted[5:]:
                try:
                    os.remove(old_file)
                    console.print(f"[dim]  Deleted old: {os.path.basename(old_file)}[/dim]")
                except:
                    pass
            
            console.print("[green]✓ Kept latest 5 files of each type[/green]")
            experiments = load_all_experiments()
            return show_experiment_selection(experiments)
    
    # Handle regular selection (non-deletion commands)
    if not command or command.lower() == 'all':
        selected_indices = list(range(len(experiments)))
        console.print(f"[green]✓ Selected all {len(experiments)} experiments[/green]")
        return selected_indices
    
    # Check if it's a group selection
    if command.endswith('_*'):
        group_prefix = command[:-2]
        selected_indices = []
        selected_labels = []
        
        for original_idx, exp in enumerate(experiments):
            exp_label = exp.get("metadata", {}).get("experiment_label", f"Exp_{original_idx}")
            if exp_label.startswith(group_prefix):
                selected_indices.append(original_idx)
                selected_labels.append(exp_label)
        
        if selected_indices:
            console.print(f"[green]✓ Selected group '{group_prefix}*': {len(selected_indices)} experiments[/green]")
            console.print(f"[dim]{', '.join(selected_labels[:5])}" + 
                         (f"... and {len(selected_labels)-5} more" if len(selected_labels) > 5 else "") + "[/dim]")
            return selected_indices
        else:
            console.print(f"[red]❌ No experiments found in group '{group_prefix}*'[/red]")
            return None
    
    # Handle numeric selections
    try:
        indices = set()
        parts = command.split(',')
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
            
            if '-' in part:
                start, end = part.split('-')
                start_idx = int(start.strip())
                end_idx = int(end.strip())
                for sorted_idx in range(start_idx, end_idx + 1):
                    if sorted_idx in sorted_indices_map:
                        original_idx = sorted_indices_map[sorted_idx]
                        indices.add(original_idx)
            else:
                sorted_idx = int(part.strip())
                if sorted_idx in sorted_indices_map:
                    original_idx = sorted_indices_map[sorted_idx]
                    indices.add(original_idx)
        
        selected_indices = sorted(list(indices))
        
        if selected_indices:
            selected_labels = []
            for idx in selected_indices:
                label = experiments[idx].get("metadata", {}).get("experiment_label", f"Exp_{idx}")
                selected_labels.append(label)
            
            console.print(f"[green]✓ Selected {len(selected_indices)} experiments[/green]")
            console.print(f"[dim]{', '.join(selected_labels)}[/dim]")
            return selected_indices
        else:
            console.print("[red]❌ No valid experiments selected[/red]")
            return None
            
    except ValueError as e:
        console.print(f"[red]❌ Invalid selection: {e}[/red]")
        return None

def show_data_distribution(df, filter_type, phase_filter=None):
    """Show data distribution tables with Rich"""
    
    console.clear()
    
    if phase_filter:
        filtered_df = df[df['phase'] == phase_filter]
        console.print(Panel.fit(f"📊 DATA DISTRIBUTION - '{phase_filter.upper()}' PHASE ONLY", border_style="cyan"))
        console.print(f"[yellow]Total measurements after phase filter: {len(filtered_df):,}[/yellow]")
    else:
        filtered_df = df
        console.print(Panel.fit("📊 DATA DISTRIBUTION - ALL PHASES", border_style="cyan"))
        console.print(f"[yellow]Total measurements: {len(filtered_df):,}[/yellow]")
    
    # Convert element_coord to string representation for grouping
    filtered_df = filtered_df.copy()
    filtered_df['coord_str'] = filtered_df['element_coord'].apply(
        lambda x: str(list(x)) if isinstance(x, (tuple, list)) else str(x)
    )
    
    # Show per depth distribution
    depth_counts = filtered_df.groupby('depth').size()
    
    table1 = Table(title="📈 OBSERVATIONS PER DEPTH", box=box.ROUNDED)
    table1.add_column("Depth", style="cyan", width=8)
    table1.add_column("Count", style="green", width=12)
    table1.add_column("% of Total", style="yellow", width=12)
    table1.add_column("Experiments", style="blue", width=12)
    
    for depth in sorted(depth_counts.index):
        count = depth_counts[depth]
        percent = (count / len(filtered_df)) * 100
        exp_count = filtered_df[filtered_df['depth'] == depth]['experiment'].nunique()
        table1.add_row(
            str(depth),
            f"{count:,}",
            f"{percent:.1f}%",
            str(exp_count)
        )
    
    console.print(table1)
    
    # If grouping by element, show element distribution
    if filter_type == 'element':
        # Group by depth and assign element indices based on coordinate
        filtered_df['element_index'] = 0
        
        for depth in filtered_df['depth'].unique():
            depth_mask = filtered_df['depth'] == depth
            # Get all unique coordinates at this depth
            depth_df = filtered_df[depth_mask]
            unique_coords = sorted(depth_df['coord_str'].unique())
            
            # Map each coordinate to an index within this depth
            coord_to_index = {coord: idx for idx, coord in enumerate(unique_coords)}
            
            # Assign element indices
            filtered_df.loc[depth_mask, 'element_index'] = filtered_df.loc[depth_mask, 'coord_str'].map(coord_to_index)
        
        # Create group key: "depth.element_index"
        filtered_df['group_key'] = filtered_df.apply(lambda row: f"{row['depth']}.{row['element_index']}", axis=1)
        
        # Count observations per element
        element_counts = filtered_df.groupby(['depth', 'element_index', 'coord_str']).size().reset_index(name='count')
        
        table2 = Table(title="📈 OBSERVATIONS PER ELEMENT", box=box.ROUNDED)
        table2.add_column("Depth", style="cyan", width=8)
        table2.add_column("Element", style="green", width=10)
        table2.add_column("Coordinate", style="white", width=20)
        table2.add_column("Count", style="yellow", width=12)
        table2.add_column("Experiments", style="blue", width=12)
        
        # Sort and show
        element_counts = element_counts.sort_values(['depth', 'element_index'])
        
        for _, row in element_counts.iterrows():
            depth = row['depth']
            elem_idx = row['element_index']
            coord = row['coord_str']
            
            # Count experiments for this element
            exp_count = filtered_df[
                (filtered_df['depth'] == depth) & 
                (filtered_df['element_index'] == elem_idx)
            ]['experiment'].nunique()
            
            table2.add_row(
                str(depth),
                str(elem_idx),
                coord[:18] + "..." if len(coord) > 18 else coord,
                f"{row['count']:,}",
                str(exp_count)
            )
        
        console.print(table2)
        
        # Calculate statistics
        console.print(f"\n[bold cyan]Element Statistics by Depth:[/bold cyan]")
        depth_stats = filtered_df.groupby('depth').agg(
            unique_elements=('element_index', 'nunique')
        ).reset_index()
        
        for _, stats in depth_stats.iterrows():
            depth = stats['depth']
            unique_elements = stats['unique_elements']
            console.print(f"  λ={depth}: {unique_elements} unique elements")
        
        # Overall statistics
        min_observations = element_counts['count'].min()
        avg_observations = element_counts['count'].mean()
        max_observations = element_counts['count'].max()
        
        console.print(f"\n[bold cyan]Overall Element Statistics:[/bold cyan]")
        console.print(f"  Total elements: {len(element_counts)}")
        console.print(f"  Min observations per element: {min_observations:,}")
        console.print(f"  Max observations per element: {max_observations:,}")
        console.print(f"  Average observations per element: {avg_observations:,.0f}")
        
        return min_observations, avg_observations, filtered_df
    
    else:  # depth grouping
        filtered_df = filtered_df.copy()
        filtered_df['group_key'] = filtered_df['depth'].astype(str)
        
        min_observations = depth_counts.min()
        avg_observations = depth_counts.mean()
        console.print(f"\n[bold cyan]Depth Statistics:[/bold cyan]")
        console.print(f"  Min observations per depth: {min_observations:,}")
        console.print(f"  Max observations per depth: {depth_counts.max():,}")
        console.print(f"  Average observations per depth: {avg_observations:,.0f}")
        
        return min_observations, avg_observations, filtered_df

def filter_data_automatically(df, filter_type, phase_filter, use_minimum=True):
    """
    Filter data with automatic minimum calculation
    use_minimum: True = use smallest group size, False = use all data
    """
    
    console.print(f"\n[cyan]🔧 APPLYING FILTERS...[/cyan]")
    
    # Apply phase filter
    if phase_filter:
        df = df[df['phase'] == phase_filter].copy()
        console.print(f"  [yellow]Phase filter[/yellow]: '{phase_filter}' → {len(df):,} measurements")
    else:
        console.print(f"  [yellow]Phase filter[/yellow]: All phases → {len(df):,} measurements")
    
    # Create grouping key (should already be done in show_data_distribution)
    if filter_type == 'depth':
        df['group_key'] = df['depth'].astype(str)
        key_label = 'Depth'
    else:  # element
        key_label = 'Element'
    
    # Calculate group sizes
    group_counts = df.groupby('group_key').size()
    
    if use_minimum:
        # Use smallest group size as minimum
        min_obs = group_counts.min()
        valid_groups = group_counts[group_counts >= min_obs].index
        df = df[df['group_key'].isin(valid_groups)].copy()
        console.print(f"  [yellow]Minimum filter[/yellow]: ≥{min_obs:,} (smallest group) → {len(df):,} measurements")
    else:
        # Use all data
        min_obs = 0
        console.print(f"  [yellow]Minimum filter[/yellow]: None (using all data) → {len(df):,} measurements")
    
    console.print(f"  [yellow]Valid {key_label.lower()}s[/yellow]: {len(group_counts.index)}")
    console.print(f"  [green]✓ Final data for analysis: {len(df):,} measurements[/green]")
    
    return df, key_label, min_obs


# ============================================================================
# VARIANCE ANALYSIS & ANOVA
# ============================================================================

def analyze_variance_across_experiments(df, key_label):
    """Run comprehensive variance analysis across experiments"""
    
    console.clear()
    console.print(Panel.fit("📊 VARIANCE ANALYSIS ACROSS EXPERIMENTS", border_style="cyan"))
    
    experiments = df['experiment'].unique()
    groups = df['group_key'].unique()
    
    console.print(f"\n[bold]Analysis Parameters:[/bold]")
    console.print(f"  Experiments: {len(experiments)}")
    console.print(f"  {key_label}s: {len(groups)}")
    console.print(f"  Total measurements: {len(df):,}")
    
    # Create matrix: experiments × groups
    n_exp = len(experiments)
    n_groups = len(groups)
    
    # Calculate means for each experiment-group combination
    mean_matrix = np.zeros((n_exp, n_groups))
    var_matrix = np.zeros((n_exp, n_groups))
    n_matrix = np.zeros((n_exp, n_groups), dtype=int)
    
    with Progress() as progress:
        task = progress.add_task("[cyan]Calculating statistics...", total=n_exp)
        
        for i, exp in enumerate(experiments):
            exp_data = df[df['experiment'] == exp]
            for j, group in enumerate(groups):
                group_data = exp_data[exp_data['group_key'] == group]
                if len(group_data) > 0:
                    mean_matrix[i, j] = group_data['tau1'].mean()
                    var_matrix[i, j] = group_data['tau1'].var(ddof=1) if len(group_data) > 1 else 0
                    n_matrix[i, j] = len(group_data)
                else:
                    mean_matrix[i, j] = np.nan
                    var_matrix[i, j] = np.nan
            
            progress.update(task, advance=1)
    
    # 1. ANOVA across experiments (for each group)
    console.print(f"\n[bold cyan]🔬 ANOVA RESULTS (by {key_label}):[/bold cyan]")
    console.print("-" * 60)
    
    anova_results = []
    for j, group in enumerate(groups):
        group_data = []
        valid_experiments = []
        
        for i, exp in enumerate(experiments):
            exp_data = df[(df['experiment'] == exp) & (df['group_key'] == group)]
            if len(exp_data) > 0:
                group_data.append(exp_data['tau1'].values)
                valid_experiments.append(exp)
        
        if len(group_data) >= 2:
            try:
                f_stat, p_value = stats.f_oneway(*group_data)
                anova_results.append({
                    'group': group,
                    'f_stat': f_stat,
                    'p_value': p_value,
                    'n_experiments': len(group_data)
                })
            except:
                pass
    
    # Sort by p-value
    anova_results.sort(key=lambda x: x['p_value'])
    
    if anova_results:
        table = Table(title="Top 10 Most Significant Differences", box=box.SIMPLE)
        table.add_column(f"{key_label}", style="cyan")
        table.add_column("F-statistic", style="green")
        table.add_column("p-value", style="yellow")
        table.add_column("Experiments", style="blue")
        
        for result in anova_results[:10]:
            sig = "***" if result['p_value'] < 0.001 else "**" if result['p_value'] < 0.01 else "*" if result['p_value'] < 0.05 else ""
            table.add_row(
                str(result['group']),
                f"{result['f_stat']:.2f}",
                f"{result['p_value']:.4f}{sig}",
                str(result['n_experiments'])
            )
        
        console.print(table)
    else:
        console.print("[yellow]⚠️ No valid ANOVA results (need at least 2 experiments per group)[/yellow]")
    
    # Create visualizations
    console.print("\n[cyan]🎨 Creating visualizations...[/cyan]")
    
    # Experiment correlation heatmap
    valid_mask = ~np.isnan(mean_matrix).all(axis=1)
    valid_means = mean_matrix[valid_mask]
    
    if valid_means.shape[0] > 1 and valid_means.shape[1] > 1:
        corr_matrix = np.corrcoef(valid_means, rowvar=True)
        
        fig1 = go.Figure(data=go.Heatmap(
            z=corr_matrix,
            x=np.array(experiments)[valid_mask],
            y=np.array(experiments)[valid_mask],
            colorscale='RdBu',
            zmid=0,
            zmin=-1,
            zmax=1,
            colorbar=dict(title='Correlation'),
            hovertemplate='%{y} vs %{x}<br>Correlation: %{z:.3f}<extra></extra>'
        ))
        
        fig1.update_layout(
            title='Experiment Correlation Matrix',
            xaxis_title='Experiment',
            yaxis_title='Experiment',
            height=600,
            width=700
        )
    else:
        fig1 = None
    
    # Group mean heatmap
    fig2 = go.Figure(data=go.Heatmap(
        z=mean_matrix,
        x=[str(g) for g in groups],
        y=experiments,
        colorscale='Viridis',
        colorbar=dict(title='Mean τ₁'),
        hovertemplate='Exp: %{y}<br>{key_label}: %{x}<br>Mean: %{z:.3f}<extra></extra>'
    ))
    
    fig2.update_layout(
        title=f'{key_label} Means Across Experiments',
        xaxis_title=key_label,
        yaxis_title='Experiment',
        height=500,
        width=1200
    )
    
    # Save visualizations
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"variance_analysis_{timestamp}.html"
    
    with open(filename, 'w') as f:
        f.write('<html><head><title>Variance Analysis</title></head><body>')
        f.write(f'<h1>Variance Analysis & ANOVA</h1>')
        f.write(f'<h3>{key_label} Analysis</h3>')
        
        if fig1:
            f.write(fig1.to_html(full_html=False, include_plotlyjs='cdn'))
        f.write(fig2.to_html(full_html=False, include_plotlyjs='cdn'))
        
        f.write('</body></html>')
    
    console.print(f"[green]✓ Analysis saved to: {filename}[/green]")
    
    import webbrowser
    import os
    webbrowser.open(f'file://{os.path.abspath(filename)}')
    
    return {
        'anova_results': anova_results,
        'mean_matrix': mean_matrix,
        'var_matrix': var_matrix,
        'experiments': experiments,
        'groups': groups
    }


# ============================================================================
# L1, L2, L3 λ-SWEEP ANALYSIS
# ============================================================================

def calculate_expected_value(depth, λ, distribution_type, scaling_factor=1.0):
    """Calculate expected value based on distribution type with scaling"""
    scaled_depth = depth / scaling_factor
    
    if distribution_type == 'poisson':
        return scaled_depth + λ
    elif distribution_type == 'normal':
        return scaled_depth + λ
    elif distribution_type == 'exponential':
        return 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 0
    elif distribution_type == 'geometric':
        p = 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 1e-10
        return (1 - p) / p
    elif distribution_type == 'binomial':
        p = np.clip(λ, 0, 1)
        return scaled_depth * p
    else:
        return scaled_depth + λ


def calculate_distribution_pvalue(observed, expected, distribution_type):
    """
    Calculate two-tailed p-value for observing 'observed' given 'expected'
    under the specified distribution.
    Returns: 1 - p_value (0 to 1), where higher = better fit
    """
    from scipy import stats
    
    try:
        if distribution_type == 'poisson':
            # Poisson: observed should be integer count
            k = int(round(observed))
            λ = max(expected, 1e-10)
            
            # Calculate probability of observing k or more extreme
            if k <= λ:
                # Left tail: P(X ≤ k)
                left_p = stats.poisson.cdf(k, λ)
                # Right tail: P(X ≥ value symmetric about λ)
                # Symmetric value: λ + (λ - k) = 2λ - k
                symmetric_k = int(2 * λ - k)
                right_p = 1 - stats.poisson.cdf(symmetric_k - 1, λ) if symmetric_k > 0 else 1
                p_val = left_p + right_p
            else:
                # Right tail: P(X ≥ k)
                right_p = 1 - stats.poisson.cdf(k - 1, λ)
                # Left tail: P(X ≤ symmetric value)
                symmetric_k = int(2 * λ - k)
                left_p = stats.poisson.cdf(symmetric_k, λ) if symmetric_k >= 0 else 0
                p_val = left_p + right_p
            
            # Convert to L-score (1 - p_value), higher = better
            return max(0, 1 - min(p_val, 1.0))
        
        elif distribution_type == 'normal':
            # Normal distribution with unit variance
            z_score = (observed - expected)
            # Two-tailed p-value
            p_val = 2 * (1 - stats.norm.cdf(abs(z_score)))
            return max(0, 1 - p_val)
        
        elif distribution_type == 'exponential':
            # Exponential: rate = 1/expected
            rate = 1.0 / expected if expected > 0 else 1e10
            # Two-tailed p-value for exponential
            p_val = 2 * min(stats.expon.cdf(observed, scale=1/rate),
                          1 - stats.expon.cdf(observed, scale=1/rate))
            return max(0, 1 - p_val)
        
        elif distribution_type == 'geometric':
            # Geometric: p = 1/(1+expected)
            p = 1.0 / (1 + expected) if expected > 0 else 0.5
            # Two-tailed p-value approximation
            mean_geo = (1 - p) / p
            std_geo = np.sqrt((1 - p) / (p ** 2))
            z_score = (observed - mean_geo) / std_geo
            p_val = 2 * (1 - stats.norm.cdf(abs(z_score)))
            return max(0, 1 - p_val)
        
        elif distribution_type == 'binomial':
            # Binomial: n = depth, p = λ
            n = int(round(expected / max(λ, 0.001))) if λ > 0 else 1
            p = np.clip(λ, 0, 1)
            k = int(round(observed))
            # Two-tailed p-value
            p_val = 2 * min(stats.binom.cdf(k, n, p),
                          1 - stats.binom.cdf(k-1, n, p))
            return max(0, 1 - min(p_val, 1.0))
        
        else:
            # Default to normal approximation
            z_score = (observed - expected)
            p_val = 2 * (1 - stats.norm.cdf(abs(z_score)))
            return max(0, 1 - p_val)
    
    except Exception as e:
        return 0.0  # Return worst fit on error

def calculate_theoretical_variance_simple(depth, λ, distribution_type, scaling_factor=1.0):
    """Calculate theoretical variance for standard λ-sweep (no ψ parameter)"""
    scaled_depth = depth / scaling_factor
    
    if distribution_type == 'poisson':
        # Poisson: variance = mean
        return max(scaled_depth + λ, 1e-10)
    
    elif distribution_type == 'normal':
        # Normal: use λ as variance parameter directly
        return max(λ, 1e-10)  # λ represents variance
    
    elif distribution_type == 'exponential':
        # Exponential: variance = mean²
        mean = 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 0
        return max(mean ** 2, 1e-10)
    
    elif distribution_type == 'geometric':
        # Geometric: variance = (1-p)/p²
        p = 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 1e-10
        return max((1 - p) / (p ** 2), 1e-10)
    
    elif distribution_type == 'binomial':
        # Binomial: variance = n·p·(1-p)
        n = scaled_depth
        p = np.clip(λ, 0, 1)
        return max(n * p * (1 - p), 1e-10)
    
    else:
        return 1.0

def calculate_theoretical_variance_bivariate(depth, λ, distribution_type, scaling_factor=1.0):
    """Calculate theoretical variance for Fourier mode"""
    scaled_depth = depth / scaling_factor
    
    if distribution_type == 'poisson':
        # Poisson: variance = mean
        mean = scaled_depth + λ
        return mean
    
    elif distribution_type == 'normal':
        # Normal: variance is free parameter ψ, handled separately
        return 0  # Base theoretical variance is 0, ψ adds to it
    
    elif distribution_type == 'exponential':
        # Exponential: variance = mean²
        mean = 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 0
        return mean ** 2
    
    elif distribution_type == 'geometric':
        # Geometric: variance = (1-p)/p²
        p = 1.0 / (scaled_depth + λ) if (scaled_depth + λ) > 0 else 1e-10
        return (1 - p) / (p ** 2)
    
    elif distribution_type == 'binomial':
        # Binomial: variance = n·p·(1-p)
        n = scaled_depth
        p = np.clip(λ, 0, 1)
        return n * p * (1 - p)
    
    else:
        return 0

def calculate_bivariate_pvalue(mean_obs, var_obs, expected_mean, total_variance,
                               distribution_type, n_obs=10):
    """
    Calculate bivariate p-value with proper degrees of freedom.
    
    Uses Hotelling's T²-like statistic for testing mean and variance simultaneously.
    
    For n_obs observations from distribution with mean μ and variance σ²:
    1. Sample mean ~ N(μ, σ²/n) approximately
    2. Sample variance ~ (σ²/(n-1)) * χ²_{n-1}
    
    Under null hypothesis (μ, σ²) = (expected_mean, total_variance):
    T² = n*(mean_obs - μ)²/σ² + (n-1)*(var_obs/σ² - 1)²/2
    follows χ²(2) asymptotically.
    
    For small n, use exact F-distribution.
    """
    from scipy import stats
    
    try:
        if n_obs < 2:
            # Not enough data for variance test
            if total_variance > 0:
                # Test mean only
                z = (mean_obs - expected_mean) / np.sqrt(total_variance)
                p_value = 2 * (1 - stats.norm.cdf(abs(z)))
                return max(0, 1 - p_value)
            else:
                return 0.0
        
        if total_variance <= 0:
            return 0.0
        
        # Component 1: Mean deviation (scaled chi-square)
        chi2_mean = n_obs * ((mean_obs - expected_mean) ** 2) / total_variance
        
        # Component 2: Variance deviation
        # Using Wilson-Hilferty approximation for chi-square
        if var_obs > 0:
            # Variance ratio statistic
            F_var = var_obs / total_variance
            
            # Transform to approximate normal
            # For (n-1)*s²/σ² ~ χ²_{n-1}, cube root is approximately normal
            df_var = n_obs - 1
            chi2_var_raw = df_var * F_var
            
            # Wilson-Hilferty transformation
            chi2_var = ((chi2_var_raw / df_var) ** (1/3) - (1 - 2/(9*df_var))) / np.sqrt(2/(9*df_var))
            chi2_var = chi2_var ** 2  # Square to get chi-square
        else:
            chi2_var = 0
        
        # Combined test statistic
        # For independent mean and variance tests:
        T2 = chi2_mean + chi2_var
        
        # Degrees of freedom:
        # - Mean test: 1 df
        # - Variance test: 1 df (after transformation)
        # Total: 2 df asymptotically
        
        if n_obs >= 30:
            # Large sample: use chi-square(2)
            p_value = 1 - stats.chi2.cdf(T2, df=2)
        else:
            # Small sample: use F-distribution correction
            # T² ~ (2*(n-1)/(n-2)) * F_{2, n-2} for small n
            if n_obs > 2:
                F_stat = T2 * (n_obs - 2) / (2 * (n_obs - 1))
                p_value = 1 - stats.f.cdf(F_stat, 2, n_obs - 2)
            else:
                # Very small n: use mean test only
                p_value = 1 - stats.chi2.cdf(chi2_mean, df=1)
        
        # For distributions where variance is theoretically determined,
        # adjust degrees of freedom
        if distribution_type in ['poisson', 'exponential', 'geometric']:
            # Variance test adds little information
            # Use only mean test with 1 df
            p_value = 1 - stats.chi2.cdf(chi2_mean, df=1)
        
        elif distribution_type == 'binomial':
            # Partial information from variance
            # Weighted combination
            T2_weighted = chi2_mean + 0.3 * chi2_var
            p_value = 1 - stats.chi2.cdf(T2_weighted, df=1.3)
        
        # Convert to L-score
        L_score = max(0, min(1, 1 - p_value))
        
        return L_score
    
    except Exception as e:
        # Robust fallback
        try:
            # Simple two-sample moment test
            if total_variance > 0 and n_obs > 1:
                # Test mean
                z_mean = abs(mean_obs - expected_mean) / np.sqrt(total_variance/n_obs)
                p_mean = 2 * (1 - stats.norm.cdf(z_mean))
                
                # Test variance using F-test
                if var_obs > 0:
                    F_var = max(var_obs, 1e-10) / max(total_variance, 1e-10)
                    p_var = 2 * min(
                        stats.f.cdf(F_var, n_obs-1, n_obs-1),
                        1 - stats.f.cdf(F_var, n_obs-1, n_obs-1)
                    )
                else:
                    p_var = 1.0
                
                # Combine p-values using Brown's method for dependent tests
                # For bivariate normal with correlation ρ:
                if distribution_type == 'normal':
                    rho = 0  # Independent for normal
                elif distribution_type == 'poisson':
                    rho = 0.7  # Mean and variance correlated for Poisson
                else:
                    rho = 0.3  # Moderate correlation
                
        
                cov = 3.263 * rho + 0.710 * rho**2 + 0.027 * rho**3
                mean_p = (p_mean + p_var) / 2
                if mean_p * (1 - mean_p) > 0:
                    Z = -2 * (np.log(p_mean) + np.log(p_var)) / (4 + cov)
                    p_combined = 1 - stats.chi2.cdf(Z, df=8/(4+cov))
                else:
                    p_combined = min(p_mean, p_var)
                
                return max(0, 1 - p_combined)
        except:
            pass
        
        return 0.0


class FourierDistributionTester:
    """Fourier mode: Bivariate λ-ψ sweep analysis"""
    
    def __init__(self, df, group_key='group_key'):
        self.df = df
        self.group_key = group_key
        self.results = {}

    def run_fourier_sweep(self, partition, distribution_type='normal',
                        λ_start=-5.0, λ_end=5.0, λ_step=0.1,
                        ψ_start=-2.0, ψ_end=2.0, ψ_step=0.1,
                        save_matrices=True, scaling_factor=1.0):
        """
        Run Fourier mode λ-ψ sweep analysis with proper degrees of freedom
        Tests bivariate consistency: mean (λ) and variance (ψ)
        """
        
        # Set scaling factor to K-set cardinality if not specified
        if scaling_factor == 1.0:
            total_groups = sum(len(chunk) for chunk in partition)
            scaling_factor = total_groups
            console.print(f"[yellow]Using automatic scaling: S = {scaling_factor} (K-set cardinality)[/yellow]")
        
        title = f"🎼 FOURIER MODE: {distribution_type.upper()} λ-ψ SWEEP"
        if scaling_factor != 1.0:
            title += f" (S={scaling_factor})"
        
        console.print(Panel.fit(title, border_style="magenta"))
        console.print(f"[yellow]λ range:[/yellow] {λ_start:.3f} to {λ_end:.3f}, step: {λ_step:.3f}")
        console.print(f"[yellow]ψ range:[/yellow] {ψ_start:.3f} to {ψ_end:.3f}, step: {ψ_step:.3f}")
        console.print(f"[yellow]Partition:[/yellow] {len(partition)} chunks")
        
        # Get all unique groups from partition
        all_groups = []
        for chunk in partition:
            all_groups.extend(chunk)
        all_groups = sorted(set(all_groups))
        
        # Calculate observed statistics WITH SAMPLE SIZES
        observed_stats = {}
        actual_depths = {}
        
        for group in all_groups:
            group_data = self.df[self.df[self.group_key] == group]
            n_obs = len(group_data)
            
            if n_obs > 1:
                observed_stats[group] = {
                    'mean': group_data['tau1'].mean(),
                    'var': group_data['tau1'].var(ddof=1),
                    'n_obs': n_obs
                }
                actual_depths[group] = group_data['depth'].iloc[0]
            elif n_obs == 1:
                observed_stats[group] = {
                    'mean': group_data['tau1'].iloc[0],
                    'var': 0,
                    'n_obs': 1
                }
                actual_depths[group] = group_data['depth'].iloc[0]
            else:
                observed_stats[group] = {'mean': 0, 'var': 0, 'n_obs': 0}
                actual_depths[group] = 0
        
        # Generate parameter grids
        λ_values = np.arange(λ_start, λ_end + λ_step/2, λ_step)
        ψ_values = np.arange(ψ_start, ψ_end + ψ_step/2, ψ_step)
        n_λ = len(λ_values)
        n_ψ = len(ψ_values)
        
        console.print(f"[cyan]Testing {n_λ}×{n_ψ}={n_λ*n_ψ:,} parameter combinations...[/cyan]")
        console.print(f"[cyan]Total observations across all groups: {sum(stats['n_obs'] for stats in observed_stats.values()):,}[/cyan]")
        
        # Initialize results
        results = {
            'distribution_type': distribution_type,
            'mode': 'fourier',
            'partition': partition,
            'λ_values': λ_values.tolist(),
            'ψ_values': ψ_values.tolist(),
            'groups': all_groups,
            'observed_stats': observed_stats,
            'actual_depths': actual_depths,
            'scaling_factor': scaling_factor,
            'L1_matrices': None,  # Now 3D: groups × λ × ψ
            'L2_matrices': None,
            'L3_matrices': None,
            'chunks': [],
            'optimal_params': {}
        }
        
        # Process each chunk
        with Progress() as progress:
            task = progress.add_task("[cyan]Running Fourier sweep...", total=len(partition))
            
            for chunk_idx, chunk_groups in enumerate(partition):
                n_chunk = len(chunk_groups)
                
                # Get observed values, variances, depths, and sample sizes for this chunk
                chunk_means = np.array([observed_stats[g]['mean'] for g in chunk_groups])
                chunk_vars = np.array([observed_stats[g]['var'] for g in chunk_groups])
                chunk_depths = np.array([actual_depths[g] for g in chunk_groups])
                chunk_n_obs = np.array([observed_stats[g]['n_obs'] for g in chunk_groups])
                
                # Initialize 3D matrices for this chunk
                L1_chunk = np.zeros((n_chunk, n_λ, n_ψ))
                L2_chunk = np.zeros((n_chunk, n_λ, n_ψ))
                L3_chunk = np.zeros((n_chunk, n_λ, n_ψ))
                
                # For each λ value
                for λ_idx, λ in enumerate(λ_values):
                    # For each ψ value
                    for ψ_idx, ψ in enumerate(ψ_values):
                        # Calculate theoretical means and variances for all groups
                        expected_means = np.array([
                            calculate_expected_value(depth, λ, distribution_type, scaling_factor)
                            for depth in chunk_depths
                        ])
                        
                        theoretical_variances = np.array([
                            calculate_theoretical_variance_bivariate(depth, λ, distribution_type, scaling_factor)
                            for depth in chunk_depths
                        ])
                        
                        # Total variance = theoretical + ψ (ψ can be positive or negative)
                        total_variances = np.maximum(theoretical_variances + ψ, 1e-10)
                        
                        # L1: Individual bivariate goodness-of-fit WITH PROPER DF
                        for i in range(n_chunk):
                            L1_chunk[i, λ_idx, ψ_idx] = calculate_bivariate_pvalue(
                                mean_obs=chunk_means[i],
                                var_obs=chunk_vars[i],
                                expected_mean=expected_means[i],
                                total_variance=total_variances[i],
                                distribution_type=distribution_type,
                                n_obs=chunk_n_obs[i]
                            )
                        
                        # L2: Cumulative bivariate fit WITH CUMULATIVE SAMPLE SIZE
                        for i in range(n_chunk):
                            # Cumulative statistics up to element i
                            cum_mean_obs = np.sum(chunk_means[:i+1])
                            cum_var_obs = np.sum(chunk_vars[:i+1])  # Sum of variances
                            cum_mean_exp = np.sum(expected_means[:i+1])
                            cum_var_exp = np.sum(total_variances[:i+1])
                            
                            # Cumulative sample size
                            cum_n_obs = np.sum(chunk_n_obs[:i+1])
                            
                            # For cumulative test, we need to account for pooled variance
                            # Average variance weighted by sample size
                            if cum_n_obs > 0:
                                # Weighted average of variances
                                weights = chunk_n_obs[:i+1] / cum_n_obs
                                weighted_var_obs = np.sum(weights * chunk_vars[:i+1])
                                weighted_var_exp = np.sum(weights * total_variances[:i+1])
                                
                                L2_chunk[i, λ_idx, ψ_idx] = calculate_bivariate_pvalue(
                                    mean_obs=cum_mean_obs / (i+1),  # Average mean
                                    var_obs=weighted_var_obs,
                                    expected_mean=cum_mean_exp / (i+1),
                                    total_variance=weighted_var_exp,
                                    distribution_type=distribution_type,
                                    n_obs=cum_n_obs
                                )
                            else:
                                L2_chunk[i, λ_idx, ψ_idx] = 0.0
                        
                        # L3: Exclusion bivariate fit
                        total_mean_obs = np.sum(chunk_means)
                        total_mean_exp = np.sum(expected_means)
                        total_var_exp = np.sum(total_variances)
                        total_n_obs = np.sum(chunk_n_obs)
                        
                        # Weighted average variances for total
                        if total_n_obs > 0:
                            total_weights = chunk_n_obs / total_n_obs
                            total_var_obs = np.sum(total_weights * chunk_vars)
                        else:
                            total_var_obs = 0
                        
                        for i in range(n_chunk):
                            # Excluding element i
                            excl_mean_obs = total_mean_obs - chunk_means[i]
                            excl_mean_exp = total_mean_exp - expected_means[i]
                            excl_var_exp = total_var_exp - total_variances[i]
                            
                            # Recalculate weights excluding element i
                            excl_n_obs = total_n_obs - chunk_n_obs[i]
                            
                            if excl_n_obs > 0:
                                # Indices excluding i
                                excl_indices = [j for j in range(n_chunk) if j != i]
                                excl_weights = chunk_n_obs[excl_indices] / excl_n_obs
                                excl_var_obs = np.sum(excl_weights * chunk_vars[excl_indices])
                                
                                # Average means (divide by number of remaining elements)
                                n_remaining = n_chunk - 1
                                
                                L3_chunk[i, λ_idx, ψ_idx] = calculate_bivariate_pvalue(
                                    mean_obs=excl_mean_obs / n_remaining,
                                    var_obs=excl_var_obs,
                                    expected_mean=excl_mean_exp / n_remaining,
                                    total_variance=excl_var_exp / n_remaining,
                                    distribution_type=distribution_type,
                                    n_obs=excl_n_obs
                                )
                            else:
                                L3_chunk[i, λ_idx, ψ_idx] = 0.0
                    
                    # Update progress after each λ value (for smoother progress bar)
                    progress.update(task, advance=1/(n_λ*len(partition)))
                
                # Store chunk results
                chunk_results = {
                    'groups': chunk_groups,
                    'depths': chunk_depths.tolist(),
                    'observed_means': chunk_means.tolist(),
                    'observed_vars': chunk_vars.tolist(),
                    'sample_sizes': chunk_n_obs.tolist(),
                    'L1_matrix': L1_chunk.tolist(),  # 3D
                    'L2_matrix': L2_chunk.tolist(),
                    'L3_matrix': L3_chunk.tolist()
                }
                results['chunks'].append(chunk_results)
                
                # Update progress for this chunk
                progress.update(task, advance=1/len(partition))
        
        # Combine matrices from all chunks
        L1_matrices = []
        L2_matrices = []
        L3_matrices = []
        
        for chunk in results['chunks']:
            L1_matrices.append(np.array(chunk['L1_matrix']))
            L2_matrices.append(np.array(chunk['L2_matrix']))
            L3_matrices.append(np.array(chunk['L3_matrix']))
        
        if L1_matrices:
            L1_full = np.vstack(L1_matrices)  # Stack along groups dimension
            L2_full = np.vstack(L2_matrices)
            L3_full = np.vstack(L3_matrices)
            
            results['L1_matrices'] = L1_full.tolist()
            results['L2_matrices'] = L2_full.tolist()
            results['L3_matrices'] = L3_full.tolist()
            
            # Calculate average sample sizes for interpretation
            avg_sample_size = np.mean([stats['n_obs'] for stats in observed_stats.values()])
            min_sample_size = np.min([stats['n_obs'] for stats in observed_stats.values() if stats['n_obs'] > 0])
            
            console.print(f"\n[yellow]Sample size statistics:[/yellow]")
            console.print(f"  Average observations per group: {avg_sample_size:.1f}")
            console.print(f"  Minimum observations per group: {min_sample_size}")
            console.print(f"  Total groups with data: {sum(1 for stats in observed_stats.values() if stats['n_obs'] > 0)}")
            
            # Find optimal parameters
            self._analyze_fourier_results(results, λ_values, ψ_values, avg_sample_size)
        
        else:
            console.print("[red]❌ No valid matrices created[/red]")
            return results
        
        # Store results
        key = f"fourier_{distribution_type}_{len(partition)}chunks"
        if scaling_factor != 1.0:
            key += f"_S{scaling_factor}"
        
        self.results[key] = results
        
        # Create visualization
        if results['L1_matrices']:
            console.print("\n[cyan]🎨 Creating Fourier mode visualizations...[/cyan]")
            self.create_fourier_visualization(results)
        
        # Save matrices if requested
        if save_matrices and results['L1_matrices']:
            self.save_fourier_matrices(results)
        
        return results

    def _analyze_fourier_results(self, results, λ_values, ψ_values, avg_sample_size):
        """Analyze and display Fourier mode results with sample size context"""
        from scipy import ndimage
        
        L1_full = np.array(results['L1_matrices'])
        L2_full = np.array(results['L2_matrices'])
        L3_full = np.array(results['L3_matrices'])
        
        console.print("\n[bold magenta]🎼 FOURIER MODE RESULTS (n̄={:.1f})[/bold magenta]".format(avg_sample_size))
        
        # Find optimal (λ, ψ) for each method
        methods = [
            ('L1 - Individual', L1_full),
            ('L2 - Cumulative', L2_full),
            ('L3 - Exclusion', L3_full)
        ]
        
        table = Table(title=f"Optimal Parameters (Average n={avg_sample_size:.1f})", box=box.ROUNDED)
        table.add_column("Method", style="cyan", width=20)
        table.add_column("Optimal λ", style="green", width=12)
        table.add_column("Optimal ψ", style="yellow", width=12)
        table.add_column("Max L-score", style="magenta", width=12)
        table.add_column("Region Size", style="blue", width=15)
        table.add_column("Est. Power", style="white", width=12)
        
        optimal_params = {}
        λ_values_arr = np.array(λ_values)
        ψ_values_arr = np.array(ψ_values)
        
        for name, matrix in methods:
            # Find global maximum
            max_val = np.nanmax(matrix)
            if np.isfinite(max_val):
                max_idx = np.unravel_index(np.nanargmax(matrix), matrix.shape)
                opt_λ = λ_values_arr[max_idx[1]]
                opt_ψ = ψ_values_arr[max_idx[2]]
                
                # Calculate region where L-score > 0.9 * max
                threshold = 0.9 * max_val
                region_mask = matrix > threshold
                
                # Calculate region size and centroid
                region_size = np.sum(region_mask)
                if region_size > 0:
                    # Get indices of region points
                    region_indices = np.where(region_mask)
                    region_λs = λ_values_arr[region_indices[1]]
                    region_ψs = ψ_values_arr[region_indices[2]]
                    
                    # Calculate centroid and spread
                    centroid_λ = np.mean(region_λs)
                    centroid_ψ = np.mean(region_ψs)
                    spread_λ = np.std(region_λs)
                    spread_ψ = np.std(region_ψs)
                else:
                    centroid_λ = opt_λ
                    centroid_ψ = opt_ψ
                    spread_λ = 0
                    spread_ψ = 0
                
                # Estimate statistical power based on sample size
                # Rough heuristic: power ≈ 1 - exp(-avg_sample_size/10)
                est_power = 1 - np.exp(-avg_sample_size / 10)
                
                table.add_row(
                    name,
                    f"{opt_λ:.4f}",
                    f"{opt_ψ:.4f}",
                    f"{max_val:.4f}",
                    f"{region_size:,} cells",
                    f"{est_power:.2f}"
                )
                
                optimal_params[name] = {
                    'λ': float(opt_λ),
                    'ψ': float(opt_ψ),
                    'centroid_λ': float(centroid_λ),
                    'centroid_ψ': float(centroid_ψ),
                    'spread_λ': float(spread_λ),
                    'spread_ψ': float(spread_ψ),
                    'max_score': float(max_val),
                    'region_size': int(region_size),
                    'estimated_power': float(est_power)
                }
            else:
                table.add_row(name, "N/A", "N/A", "N/A", "N/A", "N/A")
        
        console.print(table)
        
        # Find consensus region using centroids
        if all(method in optimal_params for method in ['L1 - Individual', 'L2 - Cumulative', 'L3 - Exclusion']):
            # Calculate weighted average using region sizes as weights
            weights = []
            λ_vals = []
            ψ_vals = []
            
            for method_name in ['L1 - Individual', 'L2 - Cumulative', 'L3 - Exclusion']:
                params = optimal_params[method_name]
                weight = params['region_size']
                weights.append(weight)
                λ_vals.append(params['centroid_λ'])
                ψ_vals.append(params['centroid_ψ'])
            
            if sum(weights) > 0:
                weights = np.array(weights) / sum(weights)
                consensus_λ = np.sum(weights * np.array(λ_vals))
                consensus_ψ = np.sum(weights * np.array(ψ_vals))
                
                # Calculate consensus spread (weighted average of spreads)
                spread_λ_vals = [optimal_params[m]['spread_λ'] for m in ['L1 - Individual', 'L2 - Cumulative', 'L3 - Exclusion']]
                spread_ψ_vals = [optimal_params[m]['spread_ψ'] for m in ['L1 - Individual', 'L2 - Cumulative', 'L3 - Exclusion']]
                
                consensus_spread_λ = np.sum(weights * np.array(spread_λ_vals))
                consensus_spread_ψ = np.sum(weights * np.array(spread_ψ_vals))
                
                console.print(f"\n[bold green]🎯 WEIGHTED CONSENSUS (Region-size weighted)[/bold green]")
                console.print(f"  Optimal λ: {consensus_λ:.4f} ± {consensus_spread_λ:.4f}")
                console.print(f"  Optimal ψ: {consensus_ψ:.4f} ± {consensus_spread_ψ:.4f}")
                console.print(f"  Total region area: {sum(weights * 100):.0f}% of search space")
                
                # Interpretation based on distribution type
                dist_type = results['distribution_type']
                self._interpret_fourier_results(dist_type, consensus_λ, consensus_ψ, 
                                            consensus_spread_λ, consensus_spread_ψ,
                                            avg_sample_size)
                
                results['optimal_params']['consensus'] = {
                    'λ': float(consensus_λ),
                    'ψ': float(consensus_ψ),
                    'spread_λ': float(consensus_spread_λ),
                    'spread_ψ': float(consensus_spread_ψ),
                    'weighted_region_area': float(sum(weights))
                }
        
        results['optimal_params'].update(optimal_params)


    def _interpret_fourier_results(self, dist_type, λ, ψ, spread_λ, spread_ψ, avg_n):
        """Interpret Fourier mode results based on distribution type"""
        
        console.print(f"\n[bold cyan]📊 INTERPRETATION ({dist_type.upper()} Distribution)[/bold cyan]")
        
        if dist_type == 'normal':
            console.print(f"  Mean structure: μ = depth/S + {λ:.4f} ± {spread_λ:.4f}")
            console.print(f"  Variance: σ² = {ψ:.4f} ± {spread_ψ:.4f}")
            
            if ψ < 0.1:
                console.print(f"  [yellow]⚠ Very low variance - may indicate overfitting or measurement error[/yellow]")
            elif ψ > 10:
                console.print(f"  [yellow]⚠ High variance - data may be overdispersed for Normal[/yellow]")
            
            # Check if ψ is significantly different from 0
            if abs(ψ) < 2 * spread_ψ:
                console.print(f"  [dim]Variance parameter ψ not significantly different from 0[/dim]")
        
        elif dist_type == 'poisson':
            console.print(f"  Rate parameter: λ_poisson = depth/S + {λ:.4f} ± {spread_λ:.4f}")
            console.print(f"  Overdispersion: ψ = {ψ:.4f} ± {spread_ψ:.4f}")
            
            # Test if ψ is significantly different from 0 (Poisson assumption)
            z_poisson = abs(ψ) / max(spread_ψ, 1e-10)
            if z_poisson < 1.96:  # 95% confidence
                console.print(f"  [green]✓ Consistent with Poisson (ψ ≈ 0 within 95% CI)[/green]")
            elif ψ > 0:
                console.print(f"  [yellow]⚠ Overdispersed: Variance > mean (ψ > 0, z={z_poisson:.2f})[/yellow]")
                console.print(f"  [dim]Consider Negative Binomial or Quasi-Poisson model[/dim]")
            else:
                console.print(f"  [yellow]⚠ Underdispersed: Variance < mean (ψ < 0, z={z_poisson:.2f})[/yellow]")
        
        elif dist_type == 'exponential':
            console.print(f"  Rate parameter: λ_exp = depth/S + {λ:.4f} ± {spread_λ:.4f}")
            console.print(f"  Variance deviation: ψ = {ψ:.4f} ± {spread_ψ:.4f}")
            
            # Exponential: variance = 1/λ²
            expected_var = 1/(λ**2) if λ != 0 else 0
            console.print(f"  Expected variance if Exponential: {expected_var:.4f}")
            
            if abs(ψ) < 0.1:
                console.print(f"  [green]✓ Variance matches Exponential expectation[/green]")
            else:
                console.print(f"  [yellow]⚠ Variance differs from Exponential - consider Gamma distribution[/yellow]")
        
        elif dist_type == 'binomial':
            console.print(f"  Probability: p = {λ:.4f} ± {spread_λ:.4f} (clipped to [0,1])")
            console.print(f"  Overdispersion: ψ = {ψ:.4f} ± {spread_ψ:.4f}")
            
            # Clip λ to valid probability range
            λ_clipped = max(0, min(1, λ))
            expected_var_msg = f"Expected variance if Binomial: n·p·(1-p) where p={λ_clipped:.4f}"
            
            if avg_n > 0:
                expected_var = avg_n * λ_clipped * (1 - λ_clipped)
                console.print(f"  {expected_var_msg} ≈ {expected_var:.4f}")
            
            if abs(ψ) < 0.1:
                console.print(f"  [green]✓ Consistent with Binomial variance[/green]")
            elif ψ > 0:
                console.print(f"  [yellow]⚠ Overdispersed Binomial (ψ > 0)[/yellow]")
                console.print(f"  [dim]Consider Beta-Binomial model[/dim]")
        
        # Statistical power note
        if avg_n < 10:
            console.print(f"\n  [red]⚠ Low sample size warning (n̄={avg_n:.1f})[/red]")
            console.print(f"  [dim]Parameter estimates may be unstable[/dim]")
            console.print(f"  [dim]Consider collecting more data or using Bayesian methods[/dim]")
        elif avg_n < 30:
            console.print(f"\n  [yellow]⚠ Moderate sample size (n̄={avg_n:.1f})[/yellow]")
            console.print(f"  [dim]Results are suggestive but confirm with more data[/dim]")
        else:
            console.print(f"\n  [green]✓ Adequate sample size (n̄={avg_n:.1f})[/green]")
            console.print(f"  [dim]Results are statistically reliable[/dim]")
            
    def create_fourier_visualization(self, results):
        """Create 3D and 2D visualizations for Fourier mode"""
        λ_values = np.array(results['λ_values'])
        ψ_values = np.array(results['ψ_values'])
        groups = results['groups']
        dist_type = results['distribution_type']
        
        # Get average L-scores across groups
        L1_avg = np.nanmean(np.array(results['L1_matrices']), axis=0)
        L2_avg = np.nanmean(np.array(results['L2_matrices']), axis=0)
        L3_avg = np.nanmean(np.array(results['L3_matrices']), axis=0)
        
        # Create 3D surface plots
        fig = make_subplots(
            rows=2, cols=3,
            specs=[
                [{'type': 'surface'}, {'type': 'surface'}, {'type': 'surface'}],
                [{'type': 'heatmap'}, {'type': 'heatmap'}, {'type': 'heatmap'}]
            ],
            subplot_titles=(
                'L1: Individual Fit (3D)',
                'L2: Cumulative Fit (3D)',
                'L3: Exclusion Fit (3D)',
                'L1 Heatmap',
                'L2 Heatmap',
                'L3 Heatmap'
            ),
            vertical_spacing=0.1,
            horizontal_spacing=0.05
        )
        
        # Add 3D surfaces
        for idx, (data, name) in enumerate([(L1_avg, 'L1'), (L2_avg, 'L2'), (L3_avg, 'L3')], 1):
            fig.add_trace(
                go.Surface(
                    z=data,
                    x=λ_values,
                    y=ψ_values,
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title='L-score', x=idx/3 - 0.05),
                    name=name,
                    contours={
                        "x": {"show": True, "color": "white"},
                        "y": {"show": True, "color": "white"},
                        "z": {"show": True}
                    }
                ),
                row=1, col=idx
            )
        
        # Add 2D heatmaps
        for idx, (data, name) in enumerate([(L1_avg, 'L1'), (L2_avg, 'L2'), (L3_avg, 'L3')], 1):
            fig.add_trace(
                go.Heatmap(
                    z=data,
                    x=λ_values,
                    y=ψ_values,
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title='L-score', x=idx/3 - 0.05),
                    name=f'{name}_heatmap'
                ),
                row=2, col=idx
            )
        
        title = f"Fourier Mode: {dist_type.upper()} Distribution"
        if results['scaling_factor'] != 1.0:
            title += f" (S={results['scaling_factor']})"
        
        fig.update_layout(
            title=title,
            height=900,
            width=1600,
            scene1=dict(xaxis_title='λ', yaxis_title='ψ', zaxis_title='L1'),
            scene2=dict(xaxis_title='λ', yaxis_title='ψ', zaxis_title='L2'),
            scene3=dict(xaxis_title='λ', yaxis_title='ψ', zaxis_title='L3'),
            showlegend=False
        )
        
        # Update heatmap axes
        for i in range(1, 4):
            fig.update_xaxes(title_text="λ", row=2, col=i)
            fig.update_yaxes(title_text="ψ", row=2, col=i)
        
        # Save visualization
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"fourier_sweep_{results['distribution_type']}_{timestamp}.html"
        
        with open(filename, 'w') as f:
            f.write(f'''
            <html>
            <head><title>Fourier Mode Analysis</title></head>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2>{title}</h2>
                <p><b>Mode:</b> Fourier (λ-ψ bivariate testing)</p>
                <p><b>Distribution:</b> {dist_type.upper()}</p>
                <p><b>Parameters:</b> λ ∈ [{λ_values[0]:.3f}, {λ_values[-1]:.3f}], ψ ∈ [{ψ_values[0]:.3f}, {ψ_values[-1]:.3f}]</p>
                <p><b>Groups:</b> {len(groups)} elements</p>
                <p><b>Scaling factor:</b> S = {results['scaling_factor']}</p>
                
                <h3>3D Surfaces & 2D Heatmaps</h3>
                {fig.to_html(full_html=False, include_plotlyjs='cdn')}
                
                <h3>Optimal Parameters</h3>
                <table border="1" style="border-collapse: collapse; margin: 20px 0;">
                    <tr>
                        <th>Method</th><th>Optimal λ</th><th>Optimal ψ</th><th>Max L-score</th>
                    </tr>
            ''')
            
            # Add optimal parameters table
            if 'optimal_params' in results:
                for method_name, params in results['optimal_params'].items():
                    if method_name in ['L1 - Individual', 'L2 - Cumulative', 'L3 - Exclusion']:
                        f.write(f'''
                        <tr>
                            <td>{method_name}</td>
                            <td>{params.get('λ', 'N/A'):.4f}</td>
                            <td>{params.get('ψ', 'N/A'):.4f}</td>
                            <td>{params.get('max_score', 'N/A'):.4f}</td>
                        </tr>
                        ''')
            
            f.write('''
                </table>
            </body>
            </html>
            ''')
        
        console.print(f"[green]✓ Fourier visualization saved to: {filename}[/green]")
        
        import webbrowser
        import os
        webbrowser.open(f'file://{os.path.abspath(filename)}')
    
    def save_fourier_matrices(self, results):
        """Save Fourier mode matrices for cross-experiment analysis"""
        import pickle
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dist_type = results['distribution_type']
        
        # Create data package
        data_package = {
            'timestamp': timestamp,
            'mode': 'fourier',
            'distribution_type': dist_type,
            'λ_values': results['λ_values'],
            'ψ_values': results['ψ_values'],
            'groups': results['groups'],
            'actual_depths': results['actual_depths'],
            'observed_stats': results['observed_stats'],
            'L1_matrices': np.array(results['L1_matrices']),
            'L2_matrices': np.array(results['L2_matrices']),
            'L3_matrices': np.array(results['L3_matrices']),
            'partition': results['partition'],
            'scaling_factor': results['scaling_factor'],
            'optimal_params': results.get('optimal_params', {}),
            'analysis_parameters': {
                'λ_range': [results['λ_values'][0], results['λ_values'][-1]],
                'ψ_range': [results['ψ_values'][0], results['ψ_values'][-1]],
                'λ_step': results['λ_values'][1] - results['λ_values'][0] if len(results['λ_values']) > 1 else 0,
                'ψ_step': results['ψ_values'][1] - results['ψ_values'][0] if len(results['ψ_values']) > 1 else 0,
                'n_groups': len(results['groups']),
                'matrix_shape': np.array(results['L1_matrices']).shape if results['L1_matrices'] else None
            }
        }
        
        # Save as pickle
        filename = f"fourier_matrices_{dist_type}_{timestamp}.pkl"
        with open(filename, 'wb') as f:
            pickle.dump(data_package, f)
        
        console.print(f"[green]✓ Saved Fourier matrices to: {filename}[/green]")
        
        return filename



# ============================================================================
# L1, L2, L3 λ-SWEEP ANALYSIS - CORRECTED VERSION
# ============================================================================

def calculate_aggregated_variance_for_group(df, group_key, group_value):
    """
    Calculate aggregated variance for a specific group across experiments.
    Returns: (weighted_mean, aggregated_variance, n_experiments, total_observations)
    """
    group_data = df[df[group_key] == group_value]
    
    if len(group_data) == 0:
        return 0, 0, 0, 0
    
    # Calculate experiment-wise statistics
    experiment_stats = []
    for exp in group_data['experiment'].unique():
        exp_data = group_data[group_data['experiment'] == exp]
        if len(exp_data) > 0:
            exp_mean = exp_data['tau1'].mean()
            exp_var = exp_data['tau1'].var(ddof=1) if len(exp_data) > 1 else 0
            experiment_stats.append({
                'mean': exp_mean,
                'var': exp_var,
                'n': len(exp_data)
            })
    
    if not experiment_stats:
        return 0, 0, 0, 0
    
    # Weight by number of observations
    weights = [stat['n'] for stat in experiment_stats]
    total_weight = sum(weights)
    
    # Weighted mean across experiments
    weighted_mean = sum(stat['mean'] * w for stat, w in zip(experiment_stats, weights)) / total_weight
    
    # Aggregated variance: weighted average of experiment variances + between-experiment variance
    # Total variance = within-experiment variance + between-experiment variance
    within_var = sum(stat['var'] * w for stat, w in zip(experiment_stats, weights)) / total_weight
    
    # Between-experiment variance
    between_var = sum(w * (stat['mean'] - weighted_mean)**2 for stat, w in zip(experiment_stats, weights)) / total_weight
    
    # Total aggregated variance
    aggregated_variance = within_var + between_var
    
    return weighted_mean, aggregated_variance, len(experiment_stats), total_weight


def calculate_theoretical_variance_corrected(depth, λ, distribution_type, scaling_factor=1.0):
    """Calculate theoretical variance for corrected λ-sweep"""
    scaled_depth = depth / scaling_factor if scaling_factor != 1.0 else depth
    
    if distribution_type == 'poisson':
        # Poisson: variance = mean = depth + λ
        return max(scaled_depth + λ, 1e-10)
    
    elif distribution_type == 'normal':
        # Normal: λ represents the variance parameter
        # Variance = depth^2 * λ^2 (scaled by depth)
        return max(scaled_depth**2 * λ**2, 1e-10) if λ != 0 else 1e-10
    
    elif distribution_type == 'exponential':
        # Exponential: variance = 1/(depth + λ)^2
        rate = scaled_depth + λ
        return 1.0 / (rate**2) if rate > 0 else 1e10
    
    elif distribution_type == 'geometric':
        # Geometric: p = 1/(1 + depth + λ), variance = (1-p)/p^2
        mean_param = scaled_depth + λ
        p = 1.0 / (1 + mean_param) if mean_param > 0 else 1e-10
        return max((1 - p) / (p ** 2), 1e-10)
    
    elif distribution_type == 'binomial':
        # Binomial: variance = n*p*(1-p) where p = λ
        n = scaled_depth
        p = np.clip(λ, 0, 1)
        return max(n * p * (1 - p), 1e-10)
    
    else:
        return 1.0


def calculate_variance_alignment_score_corrected(observed_var, expected_var, n_experiments, total_observations):
    """
    Calculate variance alignment score using exponential approximation.
    
    Score = exp(-|log(observed_var / expected_var)| * sqrt(n_experiments))
    Higher score = better alignment.
    """
    if expected_var <= 0 or observed_var <= 0:
        return 0.0
    
    # Avoid division by zero
    expected_var = max(expected_var, 1e-10)
    observed_var = max(observed_var, 1e-10)
    
    # Variance ratio
    variance_ratio = observed_var / expected_var
    
    # Logarithmic distance (symmetric)
    log_distance = abs(np.log(variance_ratio))
    
    # Adjust by number of experiments for statistical power
    if n_experiments >= 2:
        effective_n = np.sqrt(n_experiments)
    else:
        effective_n = 1.0
    
    # Also adjust by total observations
    if total_observations >= 10:
        observation_factor = np.log10(total_observations) / 2.0
        effective_n *= min(observation_factor, 2.0)
    
    # Exponential decay score (0 to 1)
    score = np.exp(-log_distance * effective_n)
    
    return min(1.0, max(0.0, score))


class HierarchicalDistributionTester:
    """Test distributions with corrected L1, L2, L3 λ-sweep analysis"""
    
    def __init__(self, df, group_key='group_key'):
        self.df = df
        self.group_key = group_key
        self.results = {}
    
    def run_λ_sweep(self, partition, distribution_type='poisson',
                    λ_start=0.01, λ_end=15.0, λ_step=0.01, 
                    save_matrices=True, scaling_factor=1.0):
        """
        CORRECTED L1, L2, L3 λ-sweep analysis:
        
        L1: Independent variance alignment for each group k
             - Uses aggregated variance across experiments
             - Tests alignment with theoretical variance
        
        L2: Cumulative joint variance alignment
             - For K = 1 to n, calculate joint variance of first K groups
             - Tests alignment of cumulative joint variance
        
        L3: Exclusion variance alignment  
             - For each group k, calculate joint variance of K-1 other groups
             - Tests robustness to exclusion
        """
        
        # Set scaling factor
        if scaling_factor == 1.0:
            total_groups = sum(len(chunk) for chunk in partition)
            scaling_factor = total_groups
            console.print(f"[yellow]Using automatic scaling: S = {scaling_factor} (K-set cardinality)[/yellow]")
        
        title = f"🔍 HIERARCHICAL λ-SWEEP - {distribution_type.upper()}"
        if scaling_factor != 1.0:
            title += f" (S={scaling_factor})"
        
        console.print(Panel.fit(title, border_style="cyan"))
        console.print(f"[yellow]λ range:[/yellow] {λ_start:.3f} to {λ_end:.3f}, step: {λ_step:.3f}")
        console.print(f"[yellow]Partition:[/yellow] {len(partition)} chunks")
        
        # Get all unique groups
        all_groups = []
        for chunk in partition:
            all_groups.extend(chunk)
        all_groups = sorted(set(all_groups))
        
        # Pre-calculate aggregated statistics for all groups
        console.print("[cyan]📊 Pre-calculating aggregated statistics...[/cyan]")
        
        aggregated_stats = {}
        for group in all_groups:
            weighted_mean, agg_var, n_exp, total_obs = calculate_aggregated_variance_for_group(
                self.df, self.group_key, group
            )
            
            # Get depth for this group
            group_data = self.df[self.df[self.group_key] == group]
            depth = group_data['depth'].iloc[0] if len(group_data) > 0 else 0
            
            aggregated_stats[group] = {
                'depth': depth,
                'weighted_mean': weighted_mean,
                'aggregated_variance': agg_var,
                'n_experiments': n_exp,
                'total_observations': total_obs
            }
        
        λ_values = np.arange(λ_start, λ_end + λ_step/2, λ_step)
        n_λ = len(λ_values)
        
        # Initialize results
        results = {
            'distribution_type': distribution_type,
            'partition': partition,
            'λ_values': λ_values.tolist(),
            'groups': all_groups,
            'aggregated_stats': aggregated_stats,
            'scaling_factor': scaling_factor,
            'L1_matrix': None,
            'L2_matrix': None,
            'L3_matrix': None,
            'chunks': []
        }
        
        # Process each chunk
        with Progress() as progress:
            task = progress.add_task("[cyan]Running hierarchical sweep...", total=len(partition))
            
            for chunk_idx, chunk_groups in enumerate(partition):
                n_chunk = len(chunk_groups)
                
                # Get aggregated stats for this chunk
                chunk_stats = [aggregated_stats[g] for g in chunk_groups]
                chunk_depths = [stats['depth'] for stats in chunk_stats]
                chunk_observed_vars = [stats['aggregated_variance'] for stats in chunk_stats]
                chunk_n_exps = [stats['n_experiments'] for stats in chunk_stats]
                chunk_total_obs = [stats['total_observations'] for stats in chunk_stats]
                
                # Initialize matrices for this chunk
                L1_chunk = np.zeros((n_chunk, n_λ))
                L2_chunk = np.zeros((n_chunk, n_λ))
                L3_chunk = np.zeros((n_chunk, n_λ))
                
                # For each λ value
                for λ_idx, λ in enumerate(λ_values):
                    
                    # ===== L1: INDEPENDENT VARIANCE ALIGNMENT =====
                    # Each group independently
                    for i, group in enumerate(chunk_groups):
                        stats = aggregated_stats[group]
                        depth = stats['depth']
                        
                        # Theoretical variance for this group
                        theoretical_var = calculate_theoretical_variance_corrected(
                            depth, λ, distribution_type, scaling_factor
                        )
                        
                        # Alignment score
                        L1_chunk[i, λ_idx] = calculate_variance_alignment_score_corrected(
                            stats['aggregated_variance'],
                            theoretical_var,
                            stats['n_experiments'],
                            stats['total_observations']
                        )
                    
                    # ===== L2: CUMULATIVE JOINT VARIANCE ALIGNMENT =====
                    # For K = 1 to n_chunk (cumulative up to K groups)
                    for K in range(1, n_chunk + 1):
                        # Calculate joint variance of first K groups
                        # Joint variance = average of individual variances (assuming independence)
                        joint_observed_var = np.mean(chunk_observed_vars[:K]) if K > 0 else 0
                        
                        # Joint theoretical variance = average of theoretical variances
                        joint_theoretical_vars = []
                        for j in range(K):
                            depth_j = chunk_depths[j]
                            theoretical_var_j = calculate_theoretical_variance_corrected(
                                depth_j, λ, distribution_type, scaling_factor
                            )
                            joint_theoretical_vars.append(theoretical_var_j)
                        
                        joint_theoretical_var = np.mean(joint_theoretical_vars) if joint_theoretical_vars else 0
                        
                        # Average number of experiments and observations
                        avg_n_exp = np.mean(chunk_n_exps[:K]) if K > 0 else 0
                        avg_total_obs = np.mean(chunk_total_obs[:K]) if K > 0 else 0
                        
                        # Alignment score for cumulative joint
                        L2_chunk[K-1, λ_idx] = calculate_variance_alignment_score_corrected(
                            joint_observed_var,
                            joint_theoretical_var,
                            avg_n_exp,
                            avg_total_obs
                        )
                    
                    # ===== L3: EXCLUSION VARIANCE ALIGNMENT =====
                    # For each group, calculate joint variance of K-1 other groups
                    for i in range(n_chunk):
                        if n_chunk > 1:
                            # Indices of other groups
                            other_indices = [j for j in range(n_chunk) if j != i]
                            
                            # Joint variance of other groups
                            other_observed_vars = [chunk_observed_vars[j] for j in other_indices]
                            excl_observed_var = np.mean(other_observed_vars) if other_observed_vars else 0
                            
                            # Joint theoretical variance of other groups
                            other_theoretical_vars = []
                            for j in other_indices:
                                depth_j = chunk_depths[j]
                                theoretical_var_j = calculate_theoretical_variance_corrected(
                                    depth_j, λ, distribution_type, scaling_factor
                                )
                                other_theoretical_vars.append(theoretical_var_j)
                            
                            excl_theoretical_var = np.mean(other_theoretical_vars) if other_theoretical_vars else 0
                            
                            # Average number of experiments and observations for other groups
                            other_n_exps = [chunk_n_exps[j] for j in other_indices]
                            other_total_obs = [chunk_total_obs[j] for j in other_indices]
                            avg_n_exp_excl = np.mean(other_n_exps) if other_n_exps else 0
                            avg_total_obs_excl = np.mean(other_total_obs) if other_total_obs else 0
                            
                            # Alignment score for exclusion
                            L3_chunk[i, λ_idx] = calculate_variance_alignment_score_corrected(
                                excl_observed_var,
                                excl_theoretical_var,
                                avg_n_exp_excl,
                                avg_total_obs_excl
                            )
                        else:
                            L3_chunk[i, λ_idx] = 0.0
                
                # Store chunk results
                chunk_results = {
                    'groups': chunk_groups,
                    'depths': chunk_depths,
                    'observed_vars': chunk_observed_vars,
                    'L1_matrix': L1_chunk.tolist(),
                    'L2_matrix': L2_chunk.tolist(),
                    'L3_matrix': L3_chunk.tolist()
                }
                results['chunks'].append(chunk_results)
                
                progress.update(task, advance=1)
        
        # Combine matrices
        L1_matrices = []
        L2_matrices = []
        L3_matrices = []
        
        for chunk in results['chunks']:
            L1_matrices.append(np.array(chunk['L1_matrix']))
            L2_matrices.append(np.array(chunk['L2_matrix']))
            L3_matrices.append(np.array(chunk['L3_matrix']))
        
        if L1_matrices:
            L1_full = np.vstack(L1_matrices)
            L2_full = np.vstack(L2_matrices)
            L3_full = np.vstack(L3_matrices)
            
            results['L1_matrix'] = L1_full.tolist()
            results['L2_matrix'] = L2_full.tolist()
            results['L3_matrix'] = L3_full.tolist()
            
            # Analyze results
            self._analyze_hierarchical_results(results, λ_values)
        else:
            console.print("[red]❌ No valid matrices created[/red]")
        
        # Store results
        key = f"hierarchical_{distribution_type}_{len(partition)}chunks"
        if scaling_factor != 1.0:
            key += f"_S{scaling_factor}"
        
        self.results[key] = results
        
        # Create visualization
        if results['L1_matrix']:
            console.print("\n[cyan]🎨 Creating visualization...[/cyan]")
            self.create_visualization(results)
        
        # Save matrices if requested
        if save_matrices and results['L1_matrix']:
            self.save_matrices(results)
        
        return results
    
    def _analyze_hierarchical_results(self, results, λ_values):
        """Analyze hierarchical results with aggregated variance interpretation"""
        
        L1_full = np.array(results['L1_matrix'])
        L2_full = np.array(results['L2_matrix'])
        L3_full = np.array(results['L3_matrix'])
        
        console.print("\n[bold cyan]📊 AGGREGATED VARIANCE ALIGNMENT RESULTS[/bold cyan]")
        
        # Calculate optimal λ for each method
        table = Table(title="Optimal λ Values", box=box.ROUNDED)
        table.add_column("Method", style="cyan", width=20)
        table.add_column("Best λ", style="green", width=15)
        table.add_column("Max Score", style="yellow", width=15)
        table.add_column("Variance Alignment", style="magenta", width=30)
        
        methods = [
            ('L1 - Independent', L1_full, 'Tests each group independently'),
            ('L2 - Cumulative', L2_full, 'Tests cumulative joint variance'),
            ('L3 - Exclusion', L3_full, 'Tests robustness to exclusion')
        ]
        
        optimal_params = {}
        
        for name, matrix, description in methods:
            if matrix.size > 0:
                # Find optimal λ (column with maximum average score)
                avg_scores = np.nanmean(matrix, axis=0)
                if len(avg_scores) > 0:
                    max_idx = np.nanargmax(avg_scores)
                    opt_λ = λ_values[max_idx]
                    max_score = avg_scores[max_idx]
                    
                    table.add_row(
                        name,
                        f"{opt_λ:.6f}",
                        f"{max_score:.4f}",
                        description
                    )
                    
                    optimal_params[name] = {
                        'optimal_λ': float(opt_λ),
                        'max_score': float(max_score),
                        'avg_scores': avg_scores.tolist()
                    }
                else:
                    table.add_row(name, "N/A", "N/A", description)
            else:
                table.add_row(name, "N/A", "N/A", description)
        
        console.print(table)
        
        # Consistency analysis
        if 'L1 - Independent' in optimal_params and 'L2 - Cumulative' in optimal_params:
            λ1 = optimal_params['L1 - Independent']['optimal_λ']
            λ2 = optimal_params['L2 - Cumulative']['optimal_λ']
            λ_diff = abs(λ1 - λ2)
            
            if λ_diff < 0.1:
                console.print(f"[green]✓ Consistent hierarchy (Δλ={λ_diff:.4f})[/green]")
                console.print(f"[dim]  Independent and joint analyses agree on optimal λ[/dim]")
            else:
                console.print(f"[yellow]⚠ Hierarchical inconsistency (Δλ={λ_diff:.4f})[/yellow]")
                console.print(f"[dim]  Groups behave differently individually vs jointly[/dim]")
        
        # Robustness analysis
        if 'L3 - Exclusion' in optimal_params:
            excl_scores = L3_full.flatten()
            robustness = np.mean(excl_scores > 0.5) if len(excl_scores) > 0 else 0
            
            if robustness > 0.7:
                console.print(f"[green]✓ System robust to exclusion ({robustness:.1%})[/green]")
            elif robustness > 0.3:
                console.print(f"[yellow]✓ Moderate robustness ({robustness:.1%})[/yellow]")
            else:
                console.print(f"[red]⚠ Fragile system ({robustness:.1%})[/red]")
        
        results['optimal_params'] = optimal_params
    
    def create_visualization(self, results):
        """Create visualization for corrected analysis"""
        λ_values = np.array(results['λ_values'])
        groups = results['groups']
        dist_type = results['distribution_type']
        scaling_factor = results.get('scaling_factor', 1.0)
        
        # Get aggregated stats
        aggregated_stats = results.get('aggregated_stats', {})
        
        # Calculate scaled y-values (using aggregated variance)
        y_values = []
        for group in groups:
            if group in aggregated_stats:
                # Use log of aggregated variance for y-axis (makes patterns clearer)
                var = aggregated_stats[group]['aggregated_variance']
                y_values.append(np.log10(var) if var > 0 else 0)
            else:
                y_values.append(0)
        
        # Get matrices
        L1 = np.array(results['L1_matrix'])
        L2 = np.array(results['L2_matrix'])
        L3 = np.array(results['L3_matrix'])
        
        # Create equation text
        if scaling_factor != 1.0:
            if dist_type == 'poisson':
                equation = f"Var = depth/{scaling_factor} + λ"
            elif dist_type == 'normal':
                equation = f"Var = (depth/{scaling_factor})² × λ²"
            else:
                equation = f"Distribution: {dist_type.upper()}, S={scaling_factor}"
        else:
            if dist_type == 'poisson':
                equation = "Var = depth + λ"
            elif dist_type == 'normal':
                equation = "Var = depth² × λ²"
            else:
                equation = f"Distribution: {dist_type.upper()}"
        
        # Create 3D plots
        fig = make_subplots(
            rows=1, cols=3,
            specs=[[{'type': 'surface'}, {'type': 'surface'}, {'type': 'surface'}]],
            subplot_titles=(
                f'L1: Independent Variance Alignment<br><span style="font-size:10px">{equation}</span>',
                'L2: Cumulative Joint Variance',
                'L3: Exclusion Robustness'
            ),
            horizontal_spacing=0.05,
        )
        
        # Add surfaces
        if L1.size > 0:
            fig.add_trace(
                go.Surface(
                    z=L1,
                    x=λ_values,
                    y=y_values,
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title='Alignment Score', x=0.28),
                    name='L1',
                    contours={"z": {"show": True}},
                    hovertemplate='λ=%{x:.3f}<br>log10(Var)=%{y:.3f}<br>L1=%{z:.4f}<extra></extra>'
                ),
                row=1, col=1
            )
        
        if L2.size > 0:
            fig.add_trace(
                go.Surface(
                    z=L2,
                    x=λ_values,
                    y=y_values,
                    colorscale='Plasma',
                    showscale=True,
                    colorbar=dict(title='Alignment Score', x=0.62),
                    name='L2',
                    contours={"z": {"show": True}},
                    hovertemplate='λ=%{x:.3f}<br>log10(Var)=%{y:.3f}<br>L2=%{z:.4f}<extra></extra>'
                ),
                row=1, col=2
            )
        
        if L3.size > 0:
            fig.add_trace(
                go.Surface(
                    z=L3,
                    x=λ_values,
                    y=y_values,
                    colorscale='Cividis',
                    showscale=True,
                    colorbar=dict(title='Alignment Score', x=0.95),
                    name='L3',
                    contours={"z": {"show": True}},
                    hovertemplate='λ=%{x:.3f}<br>log10(Var)=%{y:.3f}<br>L3=%{z:.4f}<extra></extra>'
                ),
                row=1, col=3
            )
        
        title = f'{dist_type.upper()} - Aggregated Variance Alignment'
        if scaling_factor != 1.0:
            title += f' (S={scaling_factor})'
        
        fig.update_layout(
            title=title,
            scene1=dict(
                xaxis_title='λ',
                yaxis_title='log10(Aggregated Variance)',
                zaxis_title='L1 Score'
            ),
            scene2=dict(
                xaxis_title='λ', 
                yaxis_title='log10(Aggregated Variance)',
                zaxis_title='L2 Score'
            ),
            scene3=dict(
                xaxis_title='λ',
                yaxis_title='log10(Aggregated Variance)', 
                zaxis_title='L3 Score'
            ),
            height=600,
            width=1600,
            showlegend=False
        )
        
        # Save visualization
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"variance_alignment_{dist_type}_{timestamp}.html"
        
        scaling_info = ""
        if scaling_factor != 1.0:
            scaling_info = f"<p><b>Scaling factor:</b> S = {scaling_factor}</p>"
        
        with open(filename, 'w') as f:
            f.write(f'''
            <html>
            <head><title>Variance Alignment Analysis</title></head>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2>{title}</h2>
                <p><b>Analysis Type:</b> Aggregated Variance Alignment (L1, L2, L3)</p>
                <p><b>Distribution:</b> {dist_type.upper()}</p>
                {scaling_info}
                <p><b>Groups:</b> {len(groups)} | <b>λ range:</b> {λ_values[0]:.3f} to {λ_values[-1]:.3f}</p>
                
                <h3>3D Variance Alignment Surfaces</h3>
                {fig.to_html(full_html=False, include_plotlyjs='cdn')}
                
                <h3>Summary Statistics</h3>
                <table border="1" style="border-collapse: collapse;">
                    <tr><th>Group</th><th>Depth</th><th>Aggregated Variance</th><th>Experiments</th><th>Observations</th></tr>
            ''')
            
            # Add group statistics
            for i, group in enumerate(groups[:20]):  # Show first 20
                if group in aggregated_stats:
                    stats = aggregated_stats[group]
                    f.write(f'''
                    <tr>
                        <td>{group}</td>
                        <td>{stats['depth']}</td>
                        <td>{stats['aggregated_variance']:.4f}</td>
                        <td>{stats['n_experiments']}</td>
                        <td>{stats['total_observations']}</td>
                    </tr>
                    ''')
            
            if len(groups) > 20:
                f.write(f'<tr><td colspan="5">... and {len(groups)-20} more groups</td></tr>')
            
            f.write('''
                </table>
            </body>
            </html>
            ''')
        
        console.print(f"[green]✓ Visualization saved to: {filename}[/green]")
        
        import webbrowser
        import os
        webbrowser.open(f'file://{os.path.abspath(filename)}')


def show_available_groups(current_df, current_key_label):
    """Show all available groups in a formatted table"""
    
    groups = sorted(current_df['group_key'].unique())
    
    console.print(Panel.fit(f"📋 AVAILABLE {current_key_label.upper()}S", border_style="cyan"))
    
    # Show statistics
    console.print(f"[yellow]Total {current_key_label.lower()}s:[/yellow] {len(groups)}")
    console.print(f"[yellow]Total measurements:[/yellow] {len(current_df):,}")
    console.print(f"[yellow]Measurements per {current_key_label.lower()} (avg):[/yellow] {len(current_df)/len(groups):.0f}")
    
    # Create paginated view
    page_size = 50
    total_pages = (len(groups) + page_size - 1) // page_size
    
    for page in range(total_pages):
        start_idx = page * page_size
        end_idx = min(start_idx + page_size, len(groups))
        
        table = Table(
            title=f"{current_key_label}s {start_idx+1}-{end_idx} of {len(groups)} (Page {page+1}/{total_pages})",
            box=box.SIMPLE,
            show_header=True,
            header_style="bold magenta"
        )
        
        # Create columns
        cols = 4
        for i in range(cols):
            table.add_column(f"{current_key_label} {i+1}", style="cyan", width=15)
        
        # Add rows
        for i in range(start_idx, end_idx, cols):
            row = []
            for j in range(cols):
                idx = i + j
                if idx < len(groups):
                    group = groups[idx]
                    # Count measurements for this group
                    count = len(current_df[current_df['group_key'] == group])
                    row.append(f"{group}\n({count:,})")
                else:
                    row.append("")
            table.add_row(*row)
        
        console.print(table)
        
        if page < total_pages - 1:
            console.print("\n[yellow]Press Enter for next page...[/yellow]", end="")
            input()


# ============================================================================
# CROSS-CORRELATION ANALYSIS FUNCTIONS
# ============================================================================

def list_saved_matrix_files():
    """List all saved matrix files with Rich formatting"""
    pkl_files = sorted(glob.glob("lambda_matrices_*.pkl"))
    json_files = sorted(glob.glob("lambda_matrices_*.json"))
    all_files = pkl_files + json_files
    
    if not all_files:
        console.print("[red]❌ No saved matrix files found![/red]")
        console.print("[yellow]Run λ-sweep analysis first with 'save_matrices=True'[/yellow]")
        return None
    
    # Display files in a beautiful table
    console.print(Panel.fit("💾 SAVED MATRIX FILES", border_style="cyan"))
    
    table = Table(title="Available Matrix Files", box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("#", style="cyan", width=4)
    table.add_column("Filename", style="green", width=35)
    table.add_column("Type", style="yellow", width=8)
    table.add_column("Size", style="blue", width=10)
    table.add_column("Modified", style="white", width=15)
    table.add_column("Distribution", style="cyan", width=12)
    
    for i, filename in enumerate(all_files):
        try:
            file_type = "PKL" if filename.endswith('.pkl') else "JSON"
            size = os.path.getsize(filename)
            mtime = datetime.fromtimestamp(os.path.getmtime(filename))
            
            # Extract distribution type from filename
            basename = os.path.basename(filename)
            if 'poisson' in basename.lower():
                dist = "Poisson"
            elif 'normal' in basename.lower():
                dist = "Normal"
            elif 'exponential' in basename.lower():
                dist = "Exponential"
            elif 'geometric' in basename.lower():
                dist = "Geometric"
            elif 'binomial' in basename.lower():
                dist = "Binomial"
            else:
                dist = "Unknown"
            
            table.add_row(
                str(i),
                os.path.basename(filename)[:35],
                file_type,
                f"{size:,}",
                mtime.strftime("%m/%d %H:%M"),
                dist
            )
        except Exception as e:
            table.add_row(str(i), f"[red]{os.path.basename(filename)}[/red]", "Error", "", "", "")
    
    console.print(table)
    return all_files

def create_correlation_visualization(data1, data2, result, timestamp):
    """Create visualization for cross-correlation results"""
    try:
        matrix_type = result['matrix_type']
        
        # Get matrices
        matrix1 = data1[f'{matrix_type}_matrix']
        matrix2 = data2[f'{matrix_type}_matrix']
        
        # Create side-by-side comparison
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                f'Matrix 1: {result["dist1"]}',
                f'Matrix 2: {result["dist2"]}',
                'Correlation Scatter Plot',
                'Correlation Profile by Group'
            ),
            specs=[
                [{'type': 'heatmap'}, {'type': 'heatmap'}],
                [{'type': 'scatter'}, {'type': 'scatter'}]
            ]
        )
        
        # Heatmap 1
        fig.add_trace(
            go.Heatmap(
                z=matrix1,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(x=0.45, y=0.5, len=0.4),
                name='Matrix 1'
            ),
            row=1, col=1
        )
        
        # Heatmap 2
        fig.add_trace(
            go.Heatmap(
                z=matrix2,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(x=1.0, y=0.5, len=0.4),
                name='Matrix 2'
            ),
            row=1, col=2
        )
        
        # Scatter plot of correlations
        if len(matrix1.shape) == 2 and len(matrix2.shape) == 2:
            # Flatten matrices
            flat1 = matrix1.flatten()
            flat2 = matrix2.flatten()
            
            fig.add_trace(
                go.Scatter(
                    x=flat1,
                    y=flat2,
                    mode='markers',
                    marker=dict(size=3, opacity=0.5),
                    name='Data Points',
                    hovertemplate='M1=%{x:.3f}<br>M2=%{y:.3f}<extra></extra>'
                ),
                row=2, col=1
            )
            
            # Add correlation line
            m, b = np.polyfit(flat1, flat2, 1)
            x_range = np.array([flat1.min(), flat1.max()])
            fig.add_trace(
                go.Scatter(
                    x=x_range,
                    y=m * x_range + b,
                    mode='lines',
                    line=dict(color='red', width=2),
                    name=f'Correlation: {result["correlation"]:.3f}'
                ),
                row=2, col=1
            )
        
        # Group-wise correlations
        if len(matrix1.shape) == 2 and len(matrix2.shape) == 2:
            group_corrs = []
            n_groups = min(matrix1.shape[0], matrix2.shape[0])
            
            for i in range(n_groups):
                if i < matrix1.shape[0] and i < matrix2.shape[0]:
                    corr = np.corrcoef(matrix1[i, :], matrix2[i, :])[0, 1]
                    if not np.isnan(corr):
                        group_corrs.append(corr)
            
            if group_corrs:
                fig.add_trace(
                    go.Scatter(
                        x=list(range(len(group_corrs))),
                        y=group_corrs,
                        mode='lines+markers',
                        line=dict(color='blue', width=2),
                        marker=dict(size=6),
                        name='Group Correlations',
                        hovertemplate='Group=%{x}<br>Correlation=%{y:.3f}<extra></extra>'
                    ),
                    row=2, col=2
                )
                
                # Add average line
                fig.add_hline(
                    y=np.mean(group_corrs),
                    line_dash="dash",
                    line_color="red",
                    annotation_text=f"Mean: {np.mean(group_corrs):.3f}",
                    row=2, col=2
                )
        
        fig.update_layout(
            title=f"Cross-Correlation Analysis: {matrix_type} Matrices",
            height=800,
            width=1200,
            showlegend=True
        )
        
        # Save visualization
        viz_filename = f"correlation_visualization_{timestamp}.html"
        fig.write_html(viz_filename)
        
        console.print(f"[green]✓ Visualization saved to: {viz_filename}[/green]")
        
        # Open in browser
        import webbrowser
        webbrowser.open(f'file://{os.path.abspath(viz_filename)}')
        
    except Exception as e:
        console.print(f"[yellow]⚠ Could not create visualization: {e}[/yellow]")

def run_cross_correlation_analysis():
    """Complete cross-correlation analysis workflow"""
    console.clear()
    console.print(Panel.fit("🔄 CROSS-CORRELATION ANALYSIS", border_style="cyan"))
    
    # Step 1: List saved files
    all_files = list_saved_matrix_files()
    if not all_files:
        return None
    
    # Step 2: Select first file
    console.print("\n[bold cyan]📥 SELECT FIRST MATRIX FILE[/bold cyan]")
    console.print("[yellow]Enter the number of the first file to compare[/yellow]")
    
    try:
        file1_idx = IntPrompt.ask("[bright_white]Enter file number[/bright_white]", 
                                 choices=[str(i) for i in range(len(all_files))])
        file1 = all_files[int(file1_idx)]
        console.print(f"[green]✓ Selected: {os.path.basename(file1)}[/green]")
    except Exception as e:
        console.print(f"[red]❌ Invalid selection: {e}[/red]")
        return None
    
    # Step 3: Select second file
    console.print("\n[bold cyan]📥 SELECT SECOND MATRIX FILE[/bold cyan]")
    console.print("[yellow]Enter the number of the second file to compare[/yellow]")
    console.print("[yellow]Note: Can be the same distribution type or different[/yellow]")
    
    try:
        file2_idx = IntPrompt.ask("[bright_white]Enter file number[/bright_white]", 
                                 choices=[str(i) for i in range(len(all_files))])
        file2 = all_files[int(file2_idx)]
        
        if file1 == file2:
            console.print("[yellow]⚠ Comparing file with itself (self-correlation)[/yellow]")
        
        console.print(f"[green]✓ Selected: {os.path.basename(file2)}[/green]")
    except Exception as e:
        console.print(f"[red]❌ Invalid selection: {e}[/red]")
        return None
    
    # Step 4: Choose matrix type (L1, L2, or L3)
    console.print("\n[bold cyan]📊 SELECT MATRIX TYPE[/bold cyan]")
    console.print("[yellow]1. L1 Matrix (Individual Fit)[/yellow]")
    console.print("[yellow]2. L2 Matrix (Cumulative Fit)[/yellow]")
    console.print("[yellow]3. L3 Matrix (Exclusion Fit)[/yellow]")
    
    try:
        matrix_choice = IntPrompt.ask("[bright_white]Select matrix type (1-3)[/bright_white]", 
                                     default=1, choices=["1", "2", "3"])
        matrix_map = {1: 'L1', 2: 'L2', 3: 'L3'}
        matrix_type = matrix_map[matrix_choice]
        console.print(f"[green]✓ Selected: {matrix_type} matrix[/green]")
    except Exception as e:
        console.print(f"[red]❌ Invalid selection: {e}[/red]")
        return None
    
    # Step 5: Load matrices and run correlation
    console.print("\n[cyan]🔗 Loading matrices and calculating correlations...[/cyan]")
    
    try:
        tester = HierarchicalDistributionTester(pd.DataFrame())  # Dummy tester for loading
        
        # Load both matrices
        data1 = tester.load_matrices(file1)
        data2 = tester.load_matrices(file2)
        
        # Run cross-correlation
        result = HierarchicalDistributionTester.cross_correlate_matrices(
            data1, data2, matrix_type=matrix_type
        )
        
        # Display results
        console.print(Panel.fit("📈 CROSS-CORRELATION RESULTS", border_style="green"))
        
        # Create results table
        results_table = Table(title="Correlation Results", box=box.ROUNDED, show_header=True)
        results_table.add_column("Metric", style="cyan", width=25)
        results_table.add_column("Value", style="green", width=15)
        results_table.add_column("Interpretation", style="yellow", width=30)
        
        # Overall correlation
        corr_value = result['correlation']
        if abs(corr_value) > 0.7:
            interpretation = "Strong correlation"
            style = "bold green"
        elif abs(corr_value) > 0.3:
            interpretation = "Moderate correlation"
            style = "yellow"
        else:
            interpretation = "Weak correlation"
            style = "dim"
        
        results_table.add_row(
            f"Overall {matrix_type} Correlation",
            f"{corr_value:.4f}",
            f"[{style}]{interpretation}[/{style}]"
        )
        
        # Average group correlation
        if 'avg_group_correlation' in result:
            group_corr = result['avg_group_correlation']
            if abs(group_corr) > 0.7:
                group_interp = "Strong group-wise correlation"
                group_style = "bold green"
            elif abs(group_corr) > 0.3:
                group_interp = "Moderate group-wise correlation"
                group_style = "yellow"
            else:
                group_interp = "Weak group-wise correlation"
                group_style = "dim"
            
            results_table.add_row(
                f"Average Group Correlation",
                f"{group_corr:.4f}",
                f"[{group_style}]{group_interp}[/{group_style}]"
            )
        
        # File info
        results_table.add_row(
            "First File Distribution",
            result['dist1'],
            f"Shape: {result['matrix1_shape']}"
        )
        
        results_table.add_row(
            "Second File Distribution",
            result['dist2'],
            f"Shape: {result['matrix2_shape']}"
        )
        
        console.print(results_table)
        
        # Interpretation
        console.print(f"\n[bold cyan]📝 INTERPRETATION[/bold cyan]")
        
        if corr_value > 0.8:
            console.print(f"[green]✓ Excellent consistency between experiments[/green]")
            console.print(f"[dim]  The λ-sweep patterns are nearly identical[/dim]")
        elif corr_value > 0.5:
            console.print(f"[yellow]✓ Good consistency between experiments[/yellow]")
            console.print(f"[dim]  The λ-sweep patterns show similar trends[/dim]")
        elif corr_value > 0:
            console.print(f"[yellow]✓ Some consistency detected[/yellow]")
            console.print(f"[dim]  Partial similarity in λ-sweep patterns[/dim]")
        elif corr_value < 0:
            console.print(f"[red]⚠ Inverse relationship detected[/red]")
            console.print(f"[dim]  Experiments show opposite patterns[/dim]")
        else:
            console.print(f"[dim]No correlation detected[/dim]")
        
        # Save results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        result_filename = f"cross_correlation_{timestamp}.txt"
        
        with open(result_filename, 'w') as f:
            f.write(f"CROSS-CORRELATION ANALYSIS REPORT\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"File 1: {os.path.basename(file1)}\n")
            f.write(f"  Distribution: {result['dist1']}\n")
            f.write(f"  Matrix shape: {result['matrix1_shape']}\n\n")
            
            f.write(f"File 2: {os.path.basename(file2)}\n")
            f.write(f"  Distribution: {result['dist2']}\n")
            f.write(f"  Matrix shape: {result['matrix2_shape']}\n\n")
            
            f.write(f"Matrix Type: {result['matrix_type']}\n\n")
            
            f.write("RESULTS:\n")
            f.write("-" * 40 + "\n")
            f.write(f"Overall correlation: {corr_value:.6f}\n")
            if 'avg_group_correlation' in result:
                f.write(f"Average group correlation: {result['avg_group_correlation']:.6f}\n")
            
            f.write("\nINTERPRETATION:\n")
            f.write("-" * 40 + "\n")
            if corr_value > 0.8:
                f.write("Excellent consistency: λ-sweep patterns are nearly identical\n")
            elif corr_value > 0.5:
                f.write("Good consistency: λ-sweep patterns show similar trends\n")
            elif corr_value > 0:
                f.write("Some consistency: Partial similarity in patterns\n")
            elif corr_value < 0:
                f.write("Inverse relationship: Experiments show opposite patterns\n")
            else:
                f.write("No correlation detected\n")
        
        console.print(f"\n[green]✓ Results saved to: {result_filename}[/green]")
        
        # Visualize correlation
        create_correlation_visualization(data1, data2, result, timestamp)
        
        return result
        
    except Exception as e:
        console.print(f"[red]❌ Error during cross-correlation: {e}[/red]")
        import traceback
        traceback.print_exc()
        return None


# ============================================================================
# MAIN INTERACTIVE MENU
# ============================================================================

# ============================================================================
# NEW: GENERAL STATISTICS CHECK FUNCTION
# ============================================================================

def show_experiment_general_stats(df, group_by='depth', phase_filter=None):
    """Show general statistics for experiments with phase analysis"""
    
    console.clear()
    
    if phase_filter:
        title = f"📊 GENERAL STATISTICS - {group_by.upper()} GROUPING - '{phase_filter.upper()}' PHASE"
        filtered_df = df[df['phase'] == phase_filter]
    else:
        title = f"📊 GENERAL STATISTICS - {group_by.upper()} GROUPING - ALL PHASES"
        filtered_df = df
    
    console.print(Panel.fit(title, border_style="cyan"))
    
    if filtered_df.empty:
        console.print("[red]❌ No data available after filtering[/red]")
        return
    
    # Prepare grouping key
    if group_by == 'depth':
        filtered_df['group_key'] = filtered_df['depth'].astype(str)
    elif group_by == 'element':
        # Need to calculate element indices within depth
        filtered_df = filtered_df.copy()
        filtered_df['element_index'] = 0
        
        for depth in filtered_df['depth'].unique():
            depth_mask = filtered_df['depth'] == depth
            depth_df = filtered_df[depth_mask]
            unique_coords = sorted(depth_df['element_coord'].apply(str).unique())
            
            # Map coordinates to indices
            coord_to_index = {coord: idx for idx, coord in enumerate(unique_coords)}
            filtered_df.loc[depth_mask, 'element_index'] = filtered_df.loc[depth_mask, 'element_coord'].apply(str).map(coord_to_index)
        
        filtered_df['group_key'] = filtered_df.apply(lambda row: f"{row['depth']}.{row['element_index']}", axis=1)
    
    # Overall statistics
    console.print(f"\n[bold cyan]📈 OVERALL STATISTICS[/bold cyan]")
    console.print(f"[yellow]Total measurements:[/yellow] {len(filtered_df):,}")
    console.print(f"[yellow]Experiments:[/yellow] {filtered_df['experiment'].nunique()}")
    console.print(f"[yellow]Unique {group_by}s:[/yellow] {filtered_df['group_key'].nunique()}")
    
    # τ₁ statistics
    tau1_mean = filtered_df['tau1'].mean()
    tau1_std = filtered_df['tau1'].std()
    tau1_min = filtered_df['tau1'].min()
    tau1_max = filtered_df['tau1'].max()
    
    console.print(f"\n[bold cyan]τ₁ STATISTICS (ms)[/bold cyan]")
    console.print(f"[yellow]Mean:[/yellow] {tau1_mean:.3f}")
    console.print(f"[yellow]Std Dev:[/yellow] {tau1_std:.3f}")
    console.print(f"[yellow]Min:[/yellow] {tau1_min:.3f}")
    console.print(f"[yellow]Max:[/yellow] {tau1_max:.3f}")
    console.print(f"[yellow]CV (Std/Mean):[/yellow] {(tau1_std/tau1_mean*100):.1f}%" if tau1_mean > 0 else "[yellow]CV:[/yellow] N/A")
    
    # Cycle rate statistics
    cycle_rates = filtered_df['cycle_rate']
    cycle_mean = cycle_rates.mean()
    cycle_std = cycle_rates.std()
    
    console.print(f"\n[bold cyan]CYCLE RATE STATISTICS (1/s)[/bold cyan]")
    console.print(f"[yellow]Mean:[/yellow] {cycle_mean:.1f}")
    console.print(f"[yellow]Std Dev:[/yellow] {cycle_std:.1f}")
    console.print(f"[yellow]Min:[/yellow] {cycle_rates.min():.1f}")
    console.print(f"[yellow]Max:[/yellow] {cycle_rates.max():.1f}")
    
    # Group-wise statistics
    console.print(f"\n[bold cyan]📊 {group_by.upper()}-WISE STATISTICS[/bold cyan]")
    
    groups = sorted(filtered_df['group_key'].unique())
    
    # Create tables for different statistics
    stats_table = Table(title=f"{group_by.upper()} Statistics", box=box.ROUNDED, show_header=True)
    stats_table.add_column(f"{group_by.capitalize()}", style="cyan", width=10)
    stats_table.add_column("N", style="blue", width=6)
    stats_table.add_column("τ₁ Mean", style="green", width=12)
    stats_table.add_column("τ₁ Std", style="yellow", width=12)
    stats_table.add_column("τ₁ CV%", style="magenta", width=10)
    stats_table.add_column("Cycle Mean", style="green", width=12)
    
    variance_table = Table(title="Variance Analysis", box=box.ROUNDED, show_header=True)
    variance_table.add_column(f"{group_by.capitalize()}", style="cyan", width=10)
    variance_table.add_column("Within-Var", style="blue", width=12)
    variance_table.add_column("Between-Exp Var", style="yellow", width=15)
    variance_table.add_column("Total Var", style="green", width=12)
    variance_table.add_column("F-stat", style="magenta", width=10)
    
    for group in groups[:30]:  # Show first 30 groups to avoid overwhelming
        group_data = filtered_df[filtered_df['group_key'] == group]
        
        if len(group_data) > 1:
            # Basic statistics
            n_obs = len(group_data)
            tau1_mean_group = group_data['tau1'].mean()
            tau1_std_group = group_data['tau1'].std()
            tau1_cv = (tau1_std_group / tau1_mean_group * 100) if tau1_mean_group > 0 else 0
            cycle_mean_group = group_data['cycle_rate'].mean()
            
            stats_table.add_row(
                group,
                str(n_obs),
                f"{tau1_mean_group:.3f}",
                f"{tau1_std_group:.3f}",
                f"{tau1_cv:.1f}%" if tau1_mean_group > 0 else "N/A",
                f"{cycle_mean_group:.1f}"
            )
            
            # Variance decomposition (if multiple experiments)
            experiments = group_data['experiment'].unique()
            if len(experiments) > 1:
                # Within-experiment variance
                within_var = 0
                total_obs = 0
                
                for exp in experiments:
                    exp_data = group_data[group_data['experiment'] == exp]
                    if len(exp_data) > 1:
                        within_var += exp_data['tau1'].var(ddof=1) * len(exp_data)
                        total_obs += len(exp_data)
                
                within_var = within_var / total_obs if total_obs > 0 else 0
                
                # Between-experiment variance
                exp_means = []
                exp_counts = []
                for exp in experiments:
                    exp_data = group_data[group_data['experiment'] == exp]
                    if len(exp_data) > 0:
                        exp_means.append(exp_data['tau1'].mean())
                        exp_counts.append(len(exp_data))
                
                if len(exp_means) > 1:
                    overall_mean = np.average(exp_means, weights=exp_counts)
                    between_var = np.average([(m - overall_mean)**2 for m in exp_means], weights=exp_counts)
                    
                    # F-statistic for variance ratio
                    if within_var > 0:
                        f_stat = between_var / within_var
                    else:
                        f_stat = float('inf') if between_var > 0 else 0
                    
                    variance_table.add_row(
                        group,
                        f"{within_var:.4f}",
                        f"{between_var:.4f}",
                        f"{(within_var + between_var):.4f}",
                        f"{f_stat:.2f}"
                    )
                else:
                    variance_table.add_row(
                        group,
                        f"{within_var:.4f}",
                        "N/A",
                        f"{within_var:.4f}",
                        "N/A"
                    )
            else:
                variance_table.add_row(
                    group,
                    f"{tau1_std_group**2:.4f}",
                    "N/A",
                    f"{tau1_std_group**2:.4f}",
                    "N/A"
                )
    
    console.print(stats_table)
    
    if len(groups) > 30:
        console.print(f"[dim]... and {len(groups)-30} more {group_by}s[/dim]")
    
    console.print(f"\n[bold cyan]📊 VARIANCE DECOMPOSITION[/bold cyan]")
    console.print(variance_table)
    
    # Phase comparison (if not already filtered by phase)
    if not phase_filter:
        console.print(f"\n[bold cyan]🎭 PHASE COMPARISON[/bold cyan]")
        
        phase_table = Table(title="Phase Statistics", box=box.ROUNDED, show_header=True)
        phase_table.add_column("Phase", style="cyan", width=12)
        phase_table.add_column("N", style="blue", width=8)
        phase_table.add_column("τ₁ Mean", style="green", width=12)
        phase_table.add_column("τ₁ Std", style="yellow", width=12)
        phase_table.add_column("Cycle Mean", style="magenta", width=12)
        phase_table.add_column("F-stat vs Baseline", style="white", width=15)
        
        phases = ['baseline', 'active', 'deactivate']
        phase_stats = {}
        
        for phase in phases:
            phase_data = df[df['phase'] == phase]
            if len(phase_data) > 0:
                phase_stats[phase] = {
                    'n': len(phase_data),
                    'tau1_mean': phase_data['tau1'].mean(),
                    'tau1_std': phase_data['tau1'].std(),
                    'cycle_mean': phase_data['cycle_rate'].mean()
                }
        
        # Calculate F-statistics comparing each phase to baseline
        baseline_data = df[df['phase'] == 'baseline']['tau1'].values if 'baseline' in df['phase'].values else []
        
        for phase in phases:
            if phase in phase_stats:
                stats = phase_stats[phase]
                phase_data = df[df['phase'] == phase]['tau1'].values
                
                if len(baseline_data) > 1 and len(phase_data) > 1 and phase != 'baseline':
                    # One-way ANOVA F-test
                    try:
                        f_stat, p_value = stats.f_oneway(baseline_data, phase_data)
                        sig = "***" if p_value < 0.001 else "**" if p_value < 0.01 else "*" if p_value < 0.05 else ""
                        f_display = f"{f_stat:.2f}{sig}"
                    except:
                        f_display = "N/A"
                else:
                    f_display = "N/A" if phase != 'baseline' else "—"
                
                phase_table.add_row(
                    phase,
                    f"{stats['n']:,}",
                    f"{stats['tau1_mean']:.3f}",
                    f"{stats['tau1_std']:.3f}",
                    f"{stats['cycle_mean']:.1f}",
                    f_display
                )
        
        console.print(phase_table)
    
    # Depth distribution (if grouping by element)
    if group_by == 'element':
        console.print(f"\n[bold cyan]📊 DEPTH DISTRIBUTION OF ELEMENTS[/bold cyan]")
        
        depth_table = Table(title="Elements per Depth", box=box.SIMPLE, show_header=True)
        depth_table.add_column("Depth", style="cyan", width=8)
        depth_table.add_column("Elements", style="blue", width=10)
        depth_table.add_column("Avg τ₁", style="green", width=12)
        depth_table.add_column("τ₁ Var", style="yellow", width=12)
        depth_table.add_column("F-stat", style="magenta", width=10)
        
        depths = sorted(df['depth'].unique())
        depth_means = []
        
        for depth in depths:
            depth_data = filtered_df[filtered_df['depth'] == depth]
            if len(depth_data) > 0:
                n_elements = depth_data['group_key'].nunique()
                tau1_mean_depth = depth_data['tau1'].mean()
                tau1_var_depth = depth_data['tau1'].var(ddof=1) if len(depth_data) > 1 else 0
                depth_means.append(tau1_mean_depth)
                
                # Calculate F-statistic for depth vs overall
                if len(depth_data) > 1 and len(filtered_df) > len(depth_data):
                    try:
                        f_stat = (tau1_var_depth * len(depth_data)) / (filtered_df['tau1'].var(ddof=1) * len(filtered_df))
                        f_display = f"{f_stat:.2f}"
                    except:
                        f_display = "N/A"
                else:
                    f_display = "N/A"
                
                depth_table.add_row(
                    str(depth),
                    str(n_elements),
                    f"{tau1_mean_depth:.3f}",
                    f"{tau1_var_depth:.4f}",
                    f_display
                )
        
        console.print(depth_table)
        
        # Test for depth trend
        if len(depth_means) > 1:
            try:
                depth_nums = [int(d) for d in depths[:len(depth_means)]]
                slope, intercept = np.polyfit(depth_nums, depth_means, 1)
                r_value = np.corrcoef(depth_nums, depth_means)[0, 1]
                console.print(f"\n[yellow]Depth trend:[/yellow] τ₁ = {slope:.3f}×depth + {intercept:.3f}")
                console.print(f"[yellow]Correlation (r):[/yellow] {r_value:.3f}")
                
                if abs(r_value) > 0.7:
                    console.print(f"[green]✓ Strong depth correlation[/green]")
                elif abs(r_value) > 0.3:
                    console.print(f"[yellow]✓ Moderate depth correlation[/yellow]")
                else:
                    console.print(f"[dim]Weak depth correlation[/dim]")
            except:
                pass
    
    # Summary recommendations
    console.print(f"\n[bold cyan]💡 ANALYSIS RECOMMENDATIONS[/bold cyan]")
    
    # Check variance homogeneity for ANOVA
    group_variances = []
    for group in groups:
        group_data = filtered_df[filtered_df['group_key'] == group]
        if len(group_data) > 1:
            group_variances.append(group_data['tau1'].var(ddof=1))
    
    if group_variances:
        cv_var = np.std(group_variances) / np.mean(group_variances) if np.mean(group_variances) > 0 else 0
        if cv_var < 0.3:
            console.print(f"  [green]✓ Variance homogeneity OK for ANOVA (CV={cv_var:.2f})[/green]")
        else:
            console.print(f"  [yellow]⚠ Variance heterogeneity detected (CV={cv_var:.2f})[/yellow]")
            console.print(f"  [dim]  Consider using Welch's ANOVA or variance-stabilizing transformation[/dim]")
    
    # Check sample size adequacy
    avg_n_per_group = len(filtered_df) / len(groups) if groups else 0
    if avg_n_per_group >= 30:
        console.print(f"  [green]✓ Adequate sample size (n̄={avg_n_per_group:.0f})[/green]")
    elif avg_n_per_group >= 10:
        console.print(f"  [yellow]✓ Moderate sample size (n̄={avg_n_per_group:.0f})[/yellow]")
    else:
        console.print(f"  [red]⚠ Low sample size (n̄={avg_n_per_group:.0f})[/red]")
        console.print(f"  [dim]  Consider collecting more data or using non-parametric tests[/dim]")
    
    # Check for outliers
    q1 = filtered_df['tau1'].quantile(0.25)
    q3 = filtered_df['tau1'].quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    outliers = filtered_df[(filtered_df['tau1'] < lower_bound) | (filtered_df['tau1'] > upper_bound)]
    
    if len(outliers) > 0:
        outlier_pct = (len(outliers) / len(filtered_df)) * 100
        console.print(f"  [yellow]⚠ Outliers detected: {len(outliers):,} ({outlier_pct:.1f}%)[/yellow]")
        console.print(f"  [dim]  Consider robust statistical methods[/dim]")
    else:
        console.print(f"  [green]✓ No significant outliers detected[/green]")


# ============================================================================
# UPDATED MAIN MENU WITH NEW OPTION
# ============================================================================

def main():
    """Main interactive analysis menu - MODIFIED to include Fourier option"""
    
    console.clear()
    console.print(Panel.fit("🧠 HIERARCHICAL COMBINATORIAL DISTRIBUTION TESTER", border_style="cyan", padding=(1, 2)))
    
    # Load experiments
    experiments = load_all_experiments()
    
    current_df = None
    current_filter = None
    current_key_label = None
    tester = None
    fourier_tester = None  # Add Fourier tester
    current_min_obs = None
    
    while True:
        console.print("\n" + "="*80)
        console.print("[bold cyan]MAIN MENU[/bold cyan]")
        console.print("="*80)
        console.print("1. [bold]Select Experiments & Configure Analysis[/bold]")
        console.print("2. [bold]Check General Statistics & Variance[/bold]")  # NEW OPTION
        console.print("3. [bold]Run Variance Analysis & ANOVA[/bold]")
        console.print("4. [bold]Run λ-Sweep Analysis (Standard L1, L2, L3)[/bold]")
        console.print("5. [bold]Run Fourier Mode λ-ψ Sweep (Bivariate)[/bold]")
        console.print("6. [bold]Show Available Groups[/bold]")
        console.print("7. [bold]View Current Data Summary[/bold]")
        console.print("8. [bold]Cross-correlate saved matrices[/bold]")
        console.print("9. [bold]File Management[/bold]")
        console.print("0. [bold]Quit[/bold]")

        choice = IntPrompt.ask("\n[bright_white]Select option (0-9)[/bright_w/hite]", 
                             default=1, choices=[str(i) for i in range(10)])
        
        if choice == 0:
            console.print("[cyan]👋 Goodbye![/cyan]")
            break
        
        elif choice == 1:
            # Step 1: Select experiments
            selected_indices = show_experiment_selection(experiments)
            
            if selected_indices is None:
                continue
            
            # Step 2: Create DataFrame
            console.print("\n[cyan]📊 Creating DataFrame...[/cyan]")
            current_df = create_experiment_dataframe(experiments, selected_indices)
            
            if current_df.empty:
                console.print("[red]❌ No data available[/red]")
                continue
            
            # Step 3: Choose filter type
            console.print("\n[bold cyan]🔧 ANALYSIS CONFIGURATION[/bold cyan]")
            console.print("[yellow]1. Group by Depth[/yellow]")
            console.print("[yellow]2. Group by Element Index[/yellow]")
            filter_choice = IntPrompt.ask("[bright_white]Select grouping method (1-2)[/bright_white]", default=1, choices=["1", "2"])
            filter_type = 'depth' if filter_choice == 1 else 'element'
            
            # Step 4: Phase filtering
            console.print("\n[bold cyan]🎭 PHASE FILTERING[/bold cyan]")
            console.print("[yellow]1. All phases (baseline + active + deactivate)[/yellow]")
            console.print("[yellow]2. Baseline phase only[/yellow]")
            console.print("[yellow]3. Active phase only[/yellow]")
            console.print("[yellow]4. Deactivate phase only[/yellow]")
            
            # Show phase distribution before selection
            phase_counts = current_df['phase'].value_counts()
            console.print(f"\n[cyan]Current phase distribution:[/cyan]")
            for phase, count in phase_counts.items():
                percent = (count / len(current_df)) * 100
                console.print(f"  [yellow]{phase}:[/yellow] {count:,} measurements ({percent:.1f}%)")
            
            phase_choice = IntPrompt.ask("[bright_white]Select phase filter (1-4)[/bright_white]", default=1, choices=["1", "2", "3", "4"])
            phase_map = {1: None, 2: 'baseline', 3: 'active', 4: 'deactivate'}
            phase_filter = phase_map[phase_choice]
            
            # Show what was selected
            if phase_filter:
                console.print(f"[green]✓ Selected: '{phase_filter}' phase only[/green]")
            else:
                console.print(f"[green]✓ Selected: All phases[/green]")
            
            # Step 5: Show data distribution
            min_obs, avg_obs, processed_df = show_data_distribution(current_df, filter_type, phase_filter)
            current_df = processed_df
            
            # Step 6: Ask about minimum filter
            console.print(f"\n[bold cyan]⚙️  DATA FILTERING OPTIONS[/bold cyan]")
            console.print(f"[yellow]Smallest group has {min_obs:,} observations[/yellow]")
            console.print(f"[yellow]Average group has {avg_obs:,.0f} observations[/yellow]")
            
            console.print("[yellow]1. Use automatic minimum filter (uses smallest group size)[/yellow]")
            console.print("[yellow]2. Use all data (no minimum filter)[/yellow]")
            min_choice = IntPrompt.ask("[bright_white]Select filtering method (1-2)[/bright_white]", default=1, choices=["1", "2"])
            use_min = True if min_choice == 1 else False
            
            # Apply filters
            filtered_df, key_label, actual_min = filter_data_automatically(
                current_df, 
                filter_type=filter_type,
                phase_filter=phase_filter,
                use_minimum=use_min
            )
            
            if filtered_df.empty:
                console.print("[red]❌ No data after filtering[/red]")
                continue
            
            current_df = filtered_df
            current_filter = filter_type
            current_key_label = key_label
            current_min_obs = actual_min
            
            # Initialize tester
            tester = HierarchicalDistributionTester(current_df)
            
            console.print(f"\n[green]✅ Data ready for analysis![/green]")
            console.print(f"  [yellow]Measurements:[/yellow] {len(current_df):,}")
            console.print(f"  [yellow]{key_label}s:[/yellow] {current_df['group_key'].nunique()}")
            console.print(f"  [yellow]Experiments:[/yellow] {current_df['experiment'].nunique()}")
            if current_min_obs > 0:
                console.print(f"  [yellow]Minimum per group:[/yellow] ≥{current_min_obs:,}")
            if phase_filter:
                console.print(f"  [yellow]Phase:[/yellow] {phase_filter} only")
            else:
                console.print(f"  [yellow]Phase:[/yellow] All phases")
        
        elif choice == 2:  # NEW OPTION: General Statistics Check
            if current_df is None or current_df.empty:
                console.print("[red]❌ No data loaded. Please select experiments first.[/red]")
                continue
            
            console.print("\n[bold cyan]📊 GENERAL STATISTICS CHECK[/bold cyan]")
            console.print("[yellow]Quick statistical overview before detailed analysis[/yellow]")
            
            # Choose grouping method
            console.print("\n[bold cyan]📈 GROUPING METHOD[/bold cyan]")
            console.print("[yellow]1. Group by Depth (λ)[/yellow]")
            console.print("[yellow]2. Group by Element Index (depth.element)[/yellow]")
            group_choice = IntPrompt.ask("[bright_white]Select grouping (1-2)[/bright_white]", default=1, choices=["1", "2"])
            group_by = 'depth' if group_choice == 1 else 'element'
            
            # Choose phase filter
            console.print("\n[bold cyan]🎭 PHASE FILTER[/bold cyan]")
            console.print("[yellow]1. All phases[/yellow]")
            console.print("[yellow]2. Baseline only[/yellow]")
            console.print("[yellow]3. Active only[/yellow]")
            console.print("[yellow]4. Deactivate only[/yellow]")
            phase_choice = IntPrompt.ask("[bright_white]Select phase (1-4)[/bright_white]", default=1, choices=["1", "2", "3", "4"])
            phase_map = {1: None, 2: 'baseline', 3: 'active', 4: 'deactivate'}
            phase_filter = phase_map[phase_choice]
            
            # Show statistics
            show_experiment_general_stats(current_df, group_by=group_by, phase_filter=phase_filter)
            
            input("\n[dim]Press Enter to continue...[/dim]")
        
        elif choice == 3:
            if current_df is None or current_df.empty:
                console.print("[red]❌ No data loaded. Please select experiments first.[/red]")
                continue
            
            analyze_variance_across_experiments(current_df, current_key_label)
        
        elif choice == 4:
            if tester is None or current_df is None:
                console.print("[red]❌ No data loaded. Please select experiments first.[/red]")
                continue
            
            # Show available groups first
            groups = sorted(current_df['group_key'].unique())
            
            console.print(f"\n[cyan]Available {current_key_label.lower()}s: {len(groups)} total[/cyan]")
            console.print("[yellow]Type 'show' to see all available groups, or enter partition ranges[/yellow]")
            
            # Create partition
            console.print("\n[bold cyan]📋 CREATE PARTITION FOR λ-SWEEP[/bold cyan]")
            console.print("[yellow]Format options:[/yellow]")
            console.print("  1. [cyan]Single range[/cyan]: '1-20' or '10.0-10.9'")
            console.print("  2. [cyan]Multiple ranges[/cyan]: '1-5 10-15' (use space between ranges)")
            console.print("  3. [cyan]Single groups[/cyan]: '10.0,10.1,10.2' (comma separated)")
            console.print("  4. [cyan]Mixed[/cyan]: '1-3 10.0-10.2 15'")
            console.print("\n[yellow]Type 'show' to see all groups first[/yellow]")
            
            partition_input = Prompt.ask("\n[bright_white]Enter partition ranges or 'show'[/bright_white]")
            
            if partition_input.lower() == 'show':
                show_available_groups(current_df, current_key_label)
                partition_input = Prompt.ask("\n[bright_white]Now enter partition ranges[/bright_white]")
            
            if not partition_input:
                console.print("[red]❌ No partition entered[/red]")
                continue
            
            # Parse partition ranges
            partition = []
            # First try to split by spaces (for multiple ranges)
            parts = partition_input.split()
            
            if len(parts) == 1:
                # Might be comma-separated single groups
                if ',' in parts[0]:
                    parts = parts[0].split(',')
            
            for part in parts:
                part = part.strip()
                if not part:
                    continue
                
                if '-' in part:
                    # Range format
                    start_str, end_str = part.split('-')
                    
                    # Check if it's element format (depth.element)
                    if '.' in start_str and '.' in end_str:
                        # Parse element ranges
                        start_depth, start_elem = start_str.split('.')
                        end_depth, end_elem = end_str.split('.')
                        
                        try:
                            start_depth = int(start_depth)
                            start_elem = int(start_elem)
                            end_depth = int(end_depth)
                            end_elem = int(end_elem)
                            
                            chunk_groups = []
                            for depth in range(start_depth, end_depth + 1):
                                elem_start = start_elem if depth == start_depth else 0
                                elem_end = end_elem if depth == end_depth else 999  # Large number
                                
                                for elem in range(elem_start, elem_end + 1):
                                    group = f"{depth}.{elem}"
                                    if group in groups:
                                        chunk_groups.append(group)
                                    else:
                                        # Try to find the closest group
                                        available_at_depth = [g for g in groups if g.startswith(f"{depth}.")]
                                        if elem < len(available_at_depth):
                                            chunk_groups.append(available_at_depth[elem])
                            
                            if chunk_groups:
                                partition.append(chunk_groups)
                                console.print(f"[green]✓ Added element range: {part} → {len(chunk_groups)} groups[/green]")
                            
                        except ValueError:
                            console.print(f"[red]❌ Invalid element range: {part}[/red]")
                            continue
                    
                    else:
                        # Depth range
                        try:
                            start_depth = int(start_str)
                            end_depth = int(end_str)
                            
                            chunk_groups = []
                            for depth in range(start_depth, end_depth + 1):
                                # Find all groups at this depth
                                depth_groups = [g for g in groups if ('.' in g and g.split('.')[0] == str(depth)) or (g == str(depth))]
                                chunk_groups.extend(depth_groups)
                            
                            if chunk_groups:
                                partition.append(chunk_groups)
                                console.print(f"[green]✓ Added depth range: {part} → {len(chunk_groups)} groups[/green]")
                            else:
                                console.print(f"[yellow]⚠️ No groups found in range: {part}[/yellow]")
                                
                        except ValueError:
                            console.print(f"[red]❌ Invalid depth range: {part}[/red]")
                            continue
                else:
                    # Single group
                    if part in groups:
                        partition.append([part])
                        console.print(f"[green]✓ Added single group: {part}[/green]")
                    else:
                        console.print(f"[yellow]⚠️ Group not found: {part}[/yellow]")
            
            if not partition:
                console.print("[red]❌ No valid groups in partition[/red]")
                continue
            
            console.print(f"[green]✓ Parsed partition with {len(partition)} chunks[/green]")
            total_groups = sum(len(chunk) for chunk in partition)
            console.print(f"[green]✓ Total groups in partition: {total_groups}[/green]")
            
            # Choose distribution
            console.print("\n[bold cyan]📊 DISTRIBUTION TYPE[/bold cyan]")
            console.print("[yellow]1. Poisson[/yellow]")
            console.print("[yellow]2. Normal[/yellow]")
            console.print("[yellow]3. Exponential[/yellow]")
            console.print("[yellow]4. Geometric[/yellow]")
            console.print("[yellow]5. Binomial[/yellow]")
            
            console.print("\n[bold cyan]📐 SCALING FACTOR[/bold cyan]")
            console.print("[yellow]Divide depth values by this scaling factor[/yellow]")
            console.print("[yellow]Example: S=5 → depths 1,2,3 become 0.2,0.4,0.6[/yellow]")
            scaling_factor = FloatPrompt.ask(
                "[bright_white]Enter scaling factor S (default=1.0)[/bright_white]", 
                default=1.0
            )

            if scaling_factor != 1.0:
                console.print(f"[green]✓ Using scaling factor S={scaling_factor}[/green]")

            dist_choice = IntPrompt.ask("[bright_white]Select distribution (1-5)[/bright_white]", default=1, choices=["1", "2", "3", "4", "5"])
            dist_map = {1: 'poisson', 2: 'normal', 3: 'exponential', 4: 'geometric', 5: 'binomial'}
            dist_type = dist_map[dist_choice]
            
            # λ parameters
            console.print("\n[bold cyan]λ PARAMETERS[/bold cyan]")
            console.print("[yellow]Default values shown in brackets[/yellow]")
            
            λ_start = FloatPrompt.ask("[bright_white]Start λ[/bright_white]", default=0.01)
            λ_end = FloatPrompt.ask("[bright_white]End λ[/bright_white]", default=15.0)
            λ_step = FloatPrompt.ask("[bright_white]Step size[/bright_white]", default=0.01)
            
            # Ask about saving matrices
            save_choice = Prompt.ask("[bright_white]Save matrices for cross-experiment analysis?[/bright_white]", 
                                choices=["y", "n"], default="y")
            save_matrices = (save_choice.lower() == 'y')
            
            if save_matrices:
                console.print("[green]✓ Matrices will be saved for cross-correlation analysis[/green]")
            
            # Run analysis
            results = tester.run_λ_sweep(
                partition=partition,
                distribution_type=dist_type,
                λ_start=λ_start,
                λ_end=λ_end,
                λ_step=λ_step,
                save_matrices=save_matrices, scaling_factor=scaling_factor
            )
        
        elif choice == 5:
            # Fourier mode analysis (your existing code)
            # ... keep your existing Fourier mode code here ...
            pass
        
        elif choice == 6:
            if current_df is None:
                console.print("[red]❌ No data loaded[/red]")
            else:
                console.print(Panel.fit("📈 CURRENT DATA SUMMARY", border_style="cyan"))
                console.print(f"[yellow]Total measurements:[/yellow] {len(current_df):,}")
                console.print(f"[yellow]Experiments:[/yellow] {current_df['experiment'].nunique()}")
                console.print(f"[yellow]{current_key_label}s:[/yellow] {current_df['group_key'].nunique()}")
                
                # Phase summary
                phase_counts = current_df['phase'].value_counts()
                console.print(f"\n[yellow]Phase distribution:[/yellow]")
                for phase, count in phase_counts.items():
                    percent = (count / len(current_df)) * 100
                    console.print(f"  [cyan]{phase}:[/cyan] {count:,} measurements ({percent:.1f}%)")
                
                if current_min_obs:
                    console.print(f"[yellow]Minimum observations per group:[/yellow] ≥{current_min_obs:,}")
                
                console.print(f"\n[yellow]Experiment distribution:[/yellow]")
                for exp in sorted(current_df['experiment'].unique()):
                    exp_count = len(current_df[current_df['experiment'] == exp])
                    percent = (exp_count / len(current_df)) * 100
                    console.print(f"  [cyan]{exp}:[/cyan] {exp_count:,} measurements ({percent:.1f}%)")
        
        elif choice == 7:  # Cross-correlate saved matrices
            run_cross_correlation_analysis()
        
        elif choice == 8:  # File Management
            file_management_menu()
            # Reload experiments after file management operations
            experiments = load_all_experiments()
        
        else:
            console.print(f"[red]❌ Invalid option: {choice}[/red]")


if __name__ == '__main__':
    main()
