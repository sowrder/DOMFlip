"""
🔬 BITFLIP UNIVERSAL CLOCK - COMPLETE TRAVERSAL PHYSICS FRAMEWORK
τ Waveform Fingerprinting + DOM Traversal Structural Analysis + Complete Covariance Analysis
Three Covariance Matrices: C_τ₁, C_τ₂, C_εσ
Universal z constant estimation with cross-validation
"""

import asyncio
import time
import json
import hashlib
import random
import os
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any, Callable
from datetime import datetime
from scipy import stats
from scipy.optimize import curve_fit
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from playwright.async_api import async_playwright, Page, Browser

console = Console()


# ============================================================================
# RAW DATA EXPORTER - MINIMAL ADDITION
# ============================================================================

def export_raw_experiment_data(experiment_label, observations, condition, alpha, T_ms, 
                              interaction_timeline, discovered_changes):
    """
    Export ALL raw experiment data to JSON.
    Handles empty/missing fields gracefully.
    """
    import json
    import re
    from datetime import datetime
    
    # Helper: safely get attribute or return default
    def safe_get(obj, attr, default=None):
        return getattr(obj, attr, default) if hasattr(obj, attr) else default
    
    # Build experiment data
    experiment_data = {
        'metadata': {
            'experiment_label': experiment_label,
            'condition': condition,
            'alpha': alpha,
            'T_ms': T_ms,
            'timestamp': datetime.now().isoformat(),
            'observation_count': len(observations),
            'interaction_count': len(interaction_timeline) if interaction_timeline else 0,
            'epsilon_changes': discovered_changes.get('epsilon_changes', 0),
            'sigma_changes': discovered_changes.get('sigma_changes', 0)
        },
        'interaction_timeline': interaction_timeline or [],
        'observations': []
    }
    
    # Export all observations with safe field access
    for obs in observations:
        obs_data = {
            # Required fields (should always exist)
            'observation_id': obs.observation_id,
            'element_coord': obs.element_coord,
            'element_depth': obs.element_depth,
            'tau1_raw': obs.tau1_raw,
            'timestamps': obs.timestamps,
            
            # Optional fields (use safe_get)
            'tau2_raw': safe_get(obs, 'tau2_raw', []),
            'epsilon_changes': safe_get(obs, 'epsilon_changes', []),
            'sigma_changes': safe_get(obs, 'sigma_changes', []),
            'epsilon_cumulative': safe_get(obs, 'epsilon_cumulative', []),
            'sigma_cumulative': safe_get(obs, 'sigma_cumulative', []),
            'discovered_coords': safe_get(obs, 'discovered_coords', []),
            'discovery_times': safe_get(obs, 'discovery_times', []),
            'discovery_depths': safe_get(obs, 'discovery_depths', []),
            'undiscovered_counts': safe_get(obs, 'undiscovered_counts', []),
            'tau1_mean': safe_get(obs, 'tau1_mean', 0.0),
            'depth_groups': safe_get(obs, 'depth_groups', {})
        }
        
        # Handle τ₂ by σ states if it exists
        tau2_by_sigma = safe_get(obs, 'tau2_by_sigma')
        if tau2_by_sigma:
            obs_data['tau2_by_sigma'] = {str(k): v for k, v in tau2_by_sigma.items()}
        
        experiment_data['observations'].append(obs_data)
    
    # Save to file
    safe_label = re.sub(r'[^\w\-_]', '', experiment_label.replace(' ', '_'))
    filename = f"experiments_{safe_label}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(experiment_data, f, indent=2, default=str)
    
    console.print(f"[green]✓ Raw experiment data saved to: {filename}[/green]")
    return filename


# ============================================================================
# 1. DOM CAPTURE & BINARY ENCODING (UNCHANGED)
# ============================================================================

class PropertyRegistry:
    def __init__(self):
        self.name_to_idx: Dict[str, int] = {}
        self.idx_to_name: Dict[int, str] = {}
        self.next_idx = 0
    
    def get_or_create_index(self, property_name: str) -> int:
        if property_name not in self.name_to_idx:
            self.name_to_idx[property_name] = self.next_idx
            self.idx_to_name[self.next_idx] = property_name
            self.next_idx += 1
        return self.name_to_idx[property_name]
    
    def size(self) -> int:
        return self.next_idx
    
    def get_name(self, idx: int) -> Optional[str]:
        return self.idx_to_name.get(idx)

def string_to_binary(s: str, max_length: int = 500) -> int:
    """Convert string to binary integer representation"""
    if not isinstance(s, str):
        s = str(s) if s is not None else ""
    
    if len(s) > max_length:
        s = s[:max_length]
    
    val = 0
    for char in s:
        val = (val << 8) | ord(char)
        if val > 10**50:
            hashed = int(hashlib.sha256(s.encode()).hexdigest()[:16], 16)
            return hashed
    
    return val

def binary_to_string(b: int) -> str:
    """Convert binary integer back to string"""
    if b == 0:
        return ""
    
    chars = []
    temp = b
    while temp > 0:
        chars.append(chr(temp & 0xFF))
        temp >>= 8
    
    return ''.join(reversed(chars))


@dataclass
class CanonicalElement:
    """Binary representation of DOM element"""
    coordinate: Tuple[int, ...]
    exists: List[int]  # Binary existence flags (0/1)
    values: List[int]  # Binary property values
    access_path: Optional[str] = None  # NEW: Exact JavaScript to access this element
    
    def __init__(self, coord: Tuple[int, ...], registry_size: int, access_path: str = None):
        self.coordinate = coord
        self.exists = [0] * registry_size
        self.values = [0] * registry_size
        self.access_path = access_path  # NEW
    
    def set_property(self, prop_idx: int, value: str):
        """Set property with binary encoding"""
        if prop_idx >= len(self.exists):
            extend_by = prop_idx + 1 - len(self.exists)
            self.exists.extend([0] * extend_by)
            self.values.extend([0] * extend_by)
        
        self.exists[prop_idx] = 1
        binary_val = string_to_binary(value)
        self.values[prop_idx] = binary_val
    
    def get_property_value(self, prop_idx: int) -> Optional[str]:
        """Get property from binary encoding"""
        if prop_idx < len(self.exists) and self.exists[prop_idx] == 1:
            return binary_to_string(self.values[prop_idx])
        return None

class ExperimentGenerator:
    """User-controlled experimental design system"""
    
    def __init__(self, alpha: float = 0.3):
        self.coordinate_grid = {}  # {depth: {x_idx: template_id}}
        self.interaction_counts = {'a': 0, 'b': 0, 'c': 0, 'd': 0, 'e': 0}
        self.template_assignments = {}  # {(depth, x): template_id}
        self.interaction_timeline = []  # List of (time_ms, coord, template_id)
        self.alpha = alpha
        self.baseline_buffer_ms = 100 * alpha  # α×100ms - ADDED
        self.post_buffer_ms = 100 * alpha      # α×100ms - ADDED
        self.alpha_time = 100  
        self.max_depth = 50
        self.max_width = 50
        
        # Initialize empty 50×50 grid
        self._initialize_grid()
    
    def _initialize_grid(self):
        """Initialize empty coordinate grid"""
        for depth in range(self.max_depth):
            self.coordinate_grid[depth] = {}
            for x in range(self.max_width):
                self.coordinate_grid[depth][x] = '0'  # Empty
    
    def set_alpha(self, alpha: float):
        """Update α value and recalculate buffers"""
        self.alpha = alpha
        self.baseline_buffer_ms = 100 * alpha
        self.post_buffer_ms = 100 * alpha
        self.alpha_time = 100 * alpha  # Update alpha_time for compatibility
    
    def extend_coordinate(self, d: int, x: int, template_id: str):
        """Extend coordinate at depth d, position x with padding if needed"""
        # Add padding elements if depth > current max
        current_max_depth = max(self.coordinate_grid.keys())
        
        if d > current_max_depth:
            for new_depth in range(current_max_depth + 1, d):
                if new_depth not in self.coordinate_grid:
                    self.coordinate_grid[new_depth] = {}
                for pad_x in range(self.max_width):
                    self.coordinate_grid[new_depth][pad_x] = 'e'  # Traversal pad
        
        # Place the element
        if d not in self.coordinate_grid:
            self.coordinate_grid[d] = {}
        
        self.coordinate_grid[d][x] = template_id
        self.template_assignments[(d, x)] = template_id
        self.interaction_counts[template_id] += 1
    
    def generate_timeline(self):
        """Generate interaction timeline with proper α buffer consideration"""
        self.interaction_timeline = []
        
        # Build list with template time costs
        interactions = []
        for (depth, x), template_id in self.template_assignments.items():
            if template_id in ['a', 'b', 'c', 'd']:
                time_cost = self._get_time_cost(template_id)
                interactions.append({
                    'time_cost': time_cost,
                    'coord': (depth, x),
                    'template_id': template_id
                })
        
        # Sort by depth for realistic traversal
        interactions.sort(key=lambda x: (x['coord'][0], x['coord'][1]))
        
        current_offset = 0
        for interaction in interactions:
            self.interaction_timeline.append({
                'time_ms': current_offset,  # Offset from baseline_buffer_ms
                'coord': interaction['coord'],
                'template_id': interaction['template_id'],
                'time_cost': interaction['time_cost']
            })
            current_offset += interaction['time_cost']
        
        total_interaction_time = current_offset
        
        # Calculate required observation time
        required_T_ms = self.baseline_buffer_ms + total_interaction_time + self.post_buffer_ms
        
        console.print(f"[dim]  Timeline: {len(self.interaction_timeline)} interactions, {total_interaction_time}ms total[/dim]")
        console.print(f"[dim]  α={self.alpha}: Baseline buffer={self.baseline_buffer_ms}ms, Post buffer={self.post_buffer_ms}ms[/dim]")
        console.print(f"[dim]  Required T ≥ {required_T_ms:.1f}ms[/dim]")
        console.print(f"[dim]  Interaction offsets: {[e['time_ms'] for e in self.interaction_timeline[:5]]}ms..." + 
                     (f" +{len(self.interaction_timeline)-5} more" if len(self.interaction_timeline) > 5 else "") + "[/dim]")
        
        return self.interaction_timeline
    
    def _get_time_cost(self, template_id: str) -> int:
        """Get time cost based on interaction type"""
        time_costs = {
            'a': 30,    # Simple clicks
            'b': 100,   # Coordinate generation
            'c': 30,    # Coupled bitflips
            'd': 100,   # Coordinate removal
        }
        return time_costs.get(template_id, 0)
    
    def shuffle_placements(self):
        """Randomly shuffle all element placements"""
        # Clear current placements (keep counts)
        self.coordinate_grid = {}
        self.template_assignments = {}
        self._initialize_grid()
        
        # Get all elements to place
        elements_to_place = []
        for template_id, count in self.interaction_counts.items():
            if template_id in ['a', 'b', 'c', 'd'] and count > 0:
                elements_to_place.extend([template_id] * count)
        
        # Random placement
        random.shuffle(elements_to_place)
        
        placed = 0
        for template_id in elements_to_place:
            while True:
                depth = random.randint(0, self.max_depth - 1)
                x = random.randint(0, self.max_width - 1)
                if self.coordinate_grid[depth].get(x, '0') == '0':
                    self.coordinate_grid[depth][x] = template_id
                    self.template_assignments[(depth, x)] = template_id
                    placed += 1
                    break
        
        return placed

    def generate_realistic_html(self, pattern_type: str) -> str:
        """Generate HTML test page with ACTUAL hierarchical structure based on depth"""
        
        # Build hierarchical structure
        hierarchical_structure = self._build_hierarchical_structure()
        
        html = """<!DOCTYPE html>
        <html>
        <head>
            <title>DOM Physics Test Page - Hierarchical</title>
            <style>
                body { font-family: monospace; padding: 20px; }
                .element { margin: 5px; padding: 10px; border: 1px solid #ccc; }
                .clicked { background-color: #3498db; color: white; }
                .bitflip { color: red; font-weight: bold; }
                .generated { background-color: #e8f4f8; }
                .removed { opacity: 0.3; text-decoration: line-through; }
                .depth-container { margin-left: 20px; border-left: 1px dashed #ccc; padding-left: 10px; }
            </style>
        </head>
        <body>
            <h1>DOM Physics Test Page - Hierarchical Structure</h1>
            <div id="root-container">
                <!-- Hierarchical structure will be built here -->
            </div>
            <div id="new-elements-container"></div>
            <script>
                // Hierarchical structure data
                const structure = %s;
                
                function createElement(coord, type, depth) {
                    const div = document.createElement('div');
                    div.className = 'element';
                    div.id = 'element-' + coord.join('-');
                    div.textContent = 'Type: ' + type + ' at depth ' + depth + ' coord ' + coord;
                    div.dataset.coord = JSON.stringify(coord);
                    div.dataset.type = type;
                    div.dataset.depth = depth;
                    div.dataset.originalText = div.textContent;
                    
                    // ADD CLICK HANDLERS FOR ALL TYPES
                    if (type === 'a') {
                        // Simple click - change style
                        div.onclick = function() {
                            this.classList.toggle('clicked');
                            this.textContent = this.dataset.originalText + ' (clicked at ' + Date.now() + ')';
                            console.log('Type A clicked:', coord, 'depth:', depth);
                        };
                    } else if (type === 'b') {
                        // Coordinate generation - create new element
                        div.onclick = function() {
                            const newDiv = document.createElement('div');
                            newDiv.className = 'element generated';
                            newDiv.textContent = 'New element from B at ' + Date.now();
                            newDiv.dataset.coord = JSON.stringify([parseInt(coord[0]) + 1, parseInt(coord[1]) + 1]);
                            newDiv.dataset.type = 'generated';
                            document.getElementById('new-elements-container').appendChild(newDiv);
                            console.log('Type B: Generated new element');
                        };
                    } else if (type === 'c') {
                        // Coupled bitflips - change multiple properties
                        div.onclick = function() {
                            this.classList.toggle('bitflip');
                            this.style.backgroundColor = this.classList.contains('bitflip') ? '#ffcccc' : '';
                            this.style.fontSize = this.classList.contains('bitflip') ? '18px' : '14px';
                            this.textContent = this.dataset.originalText + ' [BITFLIP ' + Date.now() + ']';
                            this.dataset.bitflipCount = (parseInt(this.dataset.bitflipCount) || 0) + 1;
                            console.log('Type C: Coupled bitflip triggered', coord, 'depth:', depth);
                        };
                    } else if (type === 'd') {
                        // Coordinate removal - hide/remove element
                        div.onclick = function() {
                            this.classList.toggle('removed');
                            if (this.classList.contains('removed')) {
                                this.textContent = this.dataset.originalText + ' (removed at ' + Date.now() + ')';
                                console.log('Type D: Element marked as removed', coord, 'depth:', depth);
                            } else {
                                this.textContent = this.dataset.originalText;
                            }
                        };
                    } else if (type === 'e') {
                        // Traversal pad - minimal change
                        div.onclick = function() {
                            this.textContent = this.dataset.originalText + ' [traversed]';
                            setTimeout(() => {
                                this.textContent = this.dataset.originalText;
                            }, 100);
                            console.log('Type E: Traversal pad clicked', coord, 'depth:', depth);
                        };
                    }
                    
                    return div;
                }
                
                function buildHierarchy(structure, parentElement, currentDepth) {
                    if (!structure[currentDepth]) return;
                    
                    const elements = structure[currentDepth];
                    
                    // Create container for this depth level
                    const container = document.createElement('div');
                    container.className = 'depth-container';
                    container.dataset.depth = currentDepth;
                    parentElement.appendChild(container);
                    
                    // Add elements at this depth
                    for (const elem of elements) {
                        const element = createElement(elem.coord, elem.type, currentDepth);
                        container.appendChild(element);
                    }
                    
                    // Recursively build next depth level
                    buildHierarchy(structure, container, currentDepth + 1);
                }
                
                // Build the hierarchical DOM
                buildHierarchy(structure, document.getElementById('root-container'), 0);
                
                console.log('Hierarchical DOM built with structure:', structure);
            </script>
        </body>
        </html>""" % json.dumps(hierarchical_structure)
        return html

    def _build_hierarchical_structure(self):
        """Build proper hierarchical structure based on depth"""
        structure = {}
        
        # Group elements by depth
        for (depth, x), template_id in self.template_assignments.items():
            if depth not in structure:
                structure[depth] = []
            
            structure[depth].append({
                'coord': [depth, x],
                'type': template_id,
                'x': x
            })
        
        # Sort each depth level by x position
        for depth in structure:
            structure[depth].sort(key=lambda e: e['x'])
        
        # Ensure all depths from 0 to max_depth exist (for traversal padding)
        max_depth = max(structure.keys()) if structure else 0
        for depth in range(max_depth + 1):
            if depth not in structure:
                structure[depth] = []
        
        # Sort depth levels
        sorted_structure = {}
        for depth in sorted(structure.keys()):
            sorted_structure[depth] = structure[depth]
        
        return sorted_structure
        


class DOMCapture:
    """Capture DOM and convert to binary canonical representation"""
    
    def __init__(self, registry: PropertyRegistry):
        self.registry = registry
    
    async def capture_single_element(self, page: Page, coord: Tuple[int, ...], 
                                element_with_access_path: Optional[CanonicalElement] = None) -> Optional[CanonicalElement]:
        """Capture SINGLE element using EXACT access path from initial capture"""
        
        # If we have an access path from the original capture, USE IT!
        if element_with_access_path and element_with_access_path.access_path:
            access_path = element_with_access_path.access_path

            
            js_code = f"""
            (accessPath) => {{
                
                try {{
                    // EXACT SAME ACCESS AS ORIGINAL CAPTURE
                    const element = eval(accessPath);
                    
                    // Verify this is the right element by checking data-coord if available
                    let expectedElement = null;
                    try {{
                        const selector = '[data-coord="' + JSON.stringify({list(coord)}) + '"]';
                        expectedElement = document.querySelector(selector);
                    }} catch(e) {{}}
                    
                    if (expectedElement && expectedElement !== element) {{
                        console.warn('⚠ Access path returned different element than data-coord selector');
                        console.log('  Access path element:', element.tagName, element.id);
                        console.log('  Selector element:', expectedElement.tagName, expectedElement.id);
                    }}
                    
                    // Capture properties (SAME AS capture())
                    const props = {{}};
                    
                    // Capture ALL properties (same as full capture)
                    for (let key in element) {{
                        try {{
                            const value = element[key];
                            if (value === null || value === undefined) {{
                                props[key] = String(value);
                            }} else if (typeof value === 'string') {{
                                if (value.length <= 500) {{
                                    props[key] = value;
                                }}
                            }} else if (typeof value === 'number' || typeof value === 'boolean') {{
                                props[key] = String(value);
                            }}
                        }} catch(e) {{}}
                    }}
                    
                    // Capture ALL attributes
                    for (let attr of element.attributes) {{
                        try {{
                            if (attr.value.length <= 500) {{
                                props['attr:' + attr.name] = attr.value;
                            }}
                        }} catch(e) {{}}
                    }}
                    return {{
                        coord: {list(coord)},
                        props: props,
                        accessPath: accessPath
                    }};
                    
                }} catch (e) {{
                    console.error('❌ capture_single_element FAILED with access path:', e.message);
                    
                    // Fallback to coordinate navigation for debugging
                    console.log('Attempting fallback navigation...');
                    try {{
                        let element = document.documentElement;
                        for (let i = 1; i < {list(coord)}.length; i++) {{
                            let idx = {list(coord)}[i];
                            if (!element.children || element.children.length <= idx) {{
                                console.error('Fallback failed at step', i, 'idx', idx);
                                return null;
                            }}
                            element = element.children[idx];
                        }}
                        console.log('Fallback found element:', element.tagName);
                        return null; // Still return null to trigger debug below
                    }} catch (e2) {{
                        console.error('Fallback also failed:', e2.message);
                        return null;
                    }}
                }}
            }}
            """
            
            try:
                js_result = await page.evaluate(js_code, access_path)
                if js_result:
                    canon_elem = CanonicalElement(coord, self.registry.size(), access_path)
                    
                    for prop_name, value in js_result['props'].items():
                        if value is not None:
                            idx = self.registry.get_or_create_index(prop_name)
                            canon_elem.set_property(idx, str(value))
                    
                    return canon_elem
                    
            except Exception as e:
                console.print(f"[red]capture_single_element with access path failed: {e}[/red]")
       
            
    async def capture(self, page: Page) -> Dict[Tuple[int, ...], CanonicalElement]:
        """Capture DOM and convert to binary canonical representation WITH ACCESS PATHS"""
        js_code = """
        () => {
            const results = [];
            const stack = [{element: document.documentElement, path: [0], accessPath: 'document.documentElement'}];
            
            while (stack.length > 0) {
                const {element, path, accessPath} = stack.pop();
                
                const props = {};
                
                // Capture all properties
                for (let key in element) {
                    try {
                        const value = element[key];
                        if (value === null || value === undefined) {
                            props[key] = String(value);
                        } else if (typeof value === 'string') {
                            if (value.length <= 500) {
                                props[key] = value;
                            }
                        } else if (typeof value === 'number' || typeof value === 'boolean') {
                            props[key] = String(value);
                        }
                    } catch(e) {}
                }
                
                // Capture attributes
                for (let attr of element.attributes) {
                    try {
                        if (attr.value.length <= 500) {
                            props['attr:' + attr.name] = attr.value;
                        }
                    } catch(e) {}
                }
                
                // Standard properties
                try { props['tagName'] = element.tagName; } catch(e) {}
                try { props['nodeType'] = String(element.nodeType); } catch(e) {}
                try { props['nodeName'] = element.nodeName; } catch(e) {}
                
                // DEBUG: Verify access path works
                try {
                    const testElement = eval(accessPath);
                    const matches = testElement === element;
                    if (!matches) {
                        console.warn('⚠ Access path mismatch for', path, 'expected', element.tagName, 'got', testElement.tagName);
                    }
                } catch(e) {
                    console.error('❌ Access path invalid for', path, ':', accessPath, 'error:', e.message);
                }
                
                results.push({
                    coord: path,
                    props: props,
                    accessPath: accessPath  // Store exact access path
                });
                
                // Traverse children
                try {
                    const children = element.children;
                    for (let i = children.length - 1; i >= 0; i--) {
                        const childAccessPath = accessPath + '.children[' + i + ']';
                        stack.push({
                            element: children[i],
                            path: [...path, i],
                            accessPath: childAccessPath
                        });
                    }
                } catch(e) {}
            }
            
            console.log('📊 capture() complete:', results.length, 'elements with access paths');
            return results;
        }
        """
        
        # Keep the fallback simpleTraverse but also add access paths
        fallback_js = """
        () => {
            const results = [];
            
            function simpleTraverse(el, path, accessPath) {
                const props = {};
                try { props.tagName = el.tagName; } catch(e) {}
                try { props.nodeType = String(el.nodeType); } catch(e) {}
                
                for (let attr of el.attributes) {
                    try {
                        props['attr:' + attr.name] = attr.value;
                    } catch(e) {}
                }
                
                // DEBUG
                try {
                    const testElement = eval(accessPath);
                    const matches = testElement === el;
                    if (!matches) {
                        console.warn('⚠ Fallback access path mismatch for', path);
                    }
                } catch(e) {
                    console.error('❌ Fallback access path invalid:', accessPath);
                }
                
                results.push({
                    coord: path,
                    props: props,
                    accessPath: accessPath
                });
                
                const children = el.children;
                for (let i = 0; i < children.length; i++) {
                    const childAccessPath = accessPath + '.children[' + i + ']';
                    simpleTraverse(children[i], [...path, i], childAccessPath);
                }
            }
            
            simpleTraverse(document.documentElement, [0], 'document.documentElement');
            console.log('📊 capture() fallback complete:', results.length, 'elements');
            return results;
        }
        """
        
        try:
            js_result = await page.evaluate(js_code)
        except Exception as e:
            console.print(f"[yellow]Primary capture failed, using fallback: {e}[/yellow]")
            js_result = await page.evaluate(fallback_js)
        
        elements = {}
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task(
                "[cyan]Encoding to binary with access paths...[/cyan]",
                total=len(js_result)
            )
            
            for item in js_result:
                try:
                    coord = tuple(item['coord'])
                    props = item['props']
                    access_path = item.get('accessPath', None)  # NEW
                    
                    # DEBUG: Log first few access paths
                    if len(elements) < 3:
                        console.print(f"[dim]  Element {coord}: access_path='{access_path}'[/dim]")
                    
                    canon_elem = CanonicalElement(coord, self.registry.size(), access_path)  # UPDATED
                    
                    for prop_name, value in props.items():
                        if value is not None:
                            idx = self.registry.get_or_create_index(prop_name)
                            canon_elem.set_property(idx, str(value))
                    
                    elements[coord] = canon_elem
                    progress.update(task, advance=1)
                    
                except Exception as e:
                    console.print(f"[red]Error processing element {item.get('coord', 'unknown')}: {e}[/red]")
                    progress.update(task, advance=1)
        
        console.print(f"[green]✓ capture() complete: {len(elements)} elements with access paths[/green]")
        return elements

def compute_diff(S_before, S_after, registry):
    """Compare binary canonical representations to detect ε and σ changes"""
    all_coords = set(S_before.keys()) | set(S_after.keys())
    results = []
    
    for coord in sorted(all_coords, key=lambda c: (len(c), c)):
        before = S_before.get(coord)
        after = S_after.get(coord)
        
        if not before and after:
            # New element (σ change)
            results.append({
                'coordinate': coord,
                'change_type': 'ELEMENT_ADDED'
            })
        elif before and not after:
            # Removed element (σ change)
            results.append({
                'coordinate': coord,
                'change_type': 'ELEMENT_REMOVED'
            })
        elif before and after:
            # Check for property changes (ε changes)
            changed = False
            max_idx = max(len(before.exists), len(after.exists))
            
            for i in range(max_idx):
                exists_before = before.exists[i] if i < len(before.exists) else 0
                exists_after = after.exists[i] if i < len(after.exists) else 0
                
                if exists_before != exists_after:
                    changed = True
                    break
                
                if exists_before == 1 and exists_after == 1:
                    val_before = before.values[i] if i < len(before.values) else 0
                    val_after = after.values[i] if i < len(after.values) else 0
                    if val_before != val_after:
                        changed = True
                        break
            
            if changed:
                results.append({
                    'coordinate': coord,
                    'change_type': 'PROPERTIES_CHANGED'
                })
    
    k1 = [r['coordinate'] for r in results if r['change_type'] == 'ELEMENT_ADDED']
    k2 = [r['coordinate'] for r in results if r['change_type'] == 'ELEMENT_REMOVED']
    k3 = [r['coordinate'] for r in results if r['change_type'] == 'PROPERTIES_CHANGED']
    
    return {
        'k1_added': k1,
        'k2_removed': k2,
        'k3_changed': k3,
        'K_total': len(results),
        'total_coords': len(all_coords),
        'epsilon_changes': len(k3),  # ε count
        'sigma_changes': len(k1)     # σ count (new coordinates)
    }


def count_bitflips(elem_before: Optional[CanonicalElement], 
                   elem_after: Optional[CanonicalElement]) -> int:
    """
    Count ALL property changes between two binary element states.
    Each property change (existence or value) counts as 1 bitflip.
    
    Uses GLOBAL REGISTRY indices - assumes both elements use same registry!
    Implicitly pads with zeros for properties not present in either element.
    
    Example subtraction with padding to global registry size N:
      Before: [(1,v1),(0,0),(1,v3),...,(0,0)] (size N, some entries 0)
      After:  [(1,w1),(1,v2),(0,0),...,(1,vN)] (size N, some entries 0)
      Diff:   [(0,w1-v1),(1,v2),(-1,-v3),...,(1,vN)]
      Bitflips: 3 (value change + property add + property remove)
    """
    if not elem_before and not elem_after:
        return 0
    
    bitflip_count = 0
    
    if not elem_before and elem_after:
        # Entire element appeared - count ALL its properties
        for i in range(len(elem_after.exists)):
            if elem_after.exists[i] == 1:
                bitflip_count += 1
        return bitflip_count
    
    if elem_before and not elem_after:
        # Entire element disappeared - count ALL its previous properties
        for i in range(len(elem_before.exists)):
            if elem_before.exists[i] == 1:
                bitflip_count += 1
        return bitflip_count
    
    # Both exist - compare property by property with implicit zero-padding
    max_idx = max(len(elem_before.exists), len(elem_after.exists))
    
    for i in range(max_idx):
        # Get existence flags with zero-padding for missing indices
        exists_before = elem_before.exists[i] if i < len(elem_before.exists) else 0
        exists_after = elem_after.exists[i] if i < len(elem_after.exists) else 0
        
        # Get values (0 if property doesn't exist)
        val_before = (elem_before.values[i] 
                     if (i < len(elem_before.values) and exists_before == 1) 
                     else 0)
        val_after = (elem_after.values[i] 
                    if (i < len(elem_after.values) and exists_after == 1) 
                    else 0)
        
        # Check for changes: ANY non-(0,0) difference = 1 bitflip
        if exists_before != exists_after:
            # Property added or removed = 1 bitflip
            bitflip_count += 1
        elif exists_before == 1 and exists_after == 1:
            # Property exists in both, check if value changed
            if val_before != val_after:
                # Value changed = 1 bitflip
                bitflip_count += 1
        # else: both (0,0) = no change = no bitflip
    
    return bitflip_count

# ============================================================================
# 3. COMPLETE TRAVERSAL OBSERVATION FRAMEWORK
# ============================================================================


@dataclass
class CompleteTraversalObservation:
    """Complete observation for traversal physics analysis"""
    
    observation_id: str
    element_coord: Tuple[int, ...]
    element_depth: int
    timestamps: List[float] = field(default_factory=list)
    tau1_raw: List[float] = field(default_factory=list)
    tau2_raw: List[float] = field(default_factory=list)
    epsilon_changes: List[int] = field(default_factory=list)
    sigma_changes: List[int] = field(default_factory=list)
    epsilon_cumulative: List[int] = field(default_factory=list)
    sigma_cumulative: List[int] = field(default_factory=list)
    discovered_coords: List[Tuple[int, ...]] = field(default_factory=list)
    discovery_times: List[float] = field(default_factory=list)
    discovery_depths: List[int] = field(default_factory=list)
    depth_groups: Dict[int, List[Tuple[int, ...]]] = field(default_factory=dict)
    undiscovered_counts: List[Dict[int, int]] = field(default_factory=list)
    tau1_mean: float = 0.0
    tau2_by_sigma: Dict[int, List[float]] = field(default_factory=dict)
    sigma_states: List[int] = field(default_factory=list)

# ============================================================================
# 3. COMPLETE TRAVERSAL OBSERVATION FRAMEWORK - FIXED
# ============================================================================

class ComprehensiveTraversalObserver:
    """Observer for complete traversal physics analysis - FIXED"""
    
    def __init__(self, page_factory: Callable, T_ms: float = 200.0, 
                 alpha: float = 1, generator=None, registry=None):  # ADD registry parameter
        self.page_factory = page_factory
        self.T = T_ms / 1000.0
        self.alpha = alpha
        self.baseline_buffer_ms = 100 * alpha
        self.post_buffer_ms = 100 * alpha
        self.generator = generator
        self.registry = registry
    
    def calculate_depth(self, coord: Tuple[int, ...]) -> int:
        #λ = depth starting at 1 
        return len(coord) 
            
    def create_depth_groups(self, k1_coords: List[Tuple[int, ...]]) -> Dict[int, List[Tuple[int, ...]]]:
        """Group K₁ coordinates by depth λ"""
        groups = {}
        for coord in k1_coords:
            depth = self.calculate_depth(coord)
            if depth not in groups:
                groups[depth] = []
            groups[depth].append(coord)
        return groups
    
    async def observe_traversal(self,observation_id: str, element_coord: Tuple[int, ...], k1_coords: List[Tuple[int, ...]], interaction_func: Callable,
    original_element: Optional[CanonicalElement] = None) -> CompleteTraversalObservation:
                        
        """
        FIXED: τ loops with ONE-TIME interaction scheduling
        Schedule interactions ONCE at α×100ms, then measure τ₁/τ₂ loops independently
        """
        element_depth = self.calculate_depth(element_coord)
        
        # Create depth groups for structural analysis
        depth_groups = self.create_depth_groups(k1_coords)
        
        # Initialize observation
        obs = CompleteTraversalObservation(
            observation_id=observation_id,
            element_coord=element_coord,
            element_depth=element_depth,
            depth_groups=depth_groups
        )
        
        # Get fresh page and create DOMCapture instance
        page = await self.page_factory()
        dom_capture = DOMCapture(self.registry)
        test_element = await dom_capture.capture_single_element(
            page, 
            element_coord,
            element_with_access_path=original_element)
   
        # JavaScript for fast coordinate existence check (τ₂)
        check_coordinates_with_timing_js = """
        (coordsToCheck) => {
            const start = performance.now();
            const results = {
                discovered: [],
                checkTime: 0,
                timestamp: performance.now()
            };
            
            try {
                for (const coord of coordsToCheck) {
                    let element = document.documentElement;
                    let exists = true;
                    
                    // FIXED: Skip first index (0 = root itself) - SAME AS capture_single_element
                    for (let i = 1; i < coord.length; i++) {
                        let idx = coord[i];
                        if (!element.children || element.children.length <= idx) {
                            exists = false;
                            break;
                        }
                        element = element.children[idx];
                    }
                    
                    if (exists) {
                        results.discovered.push(coord);
                    }
                }
                
                results.checkTime = performance.now() - start;
                results.timestamp = performance.now();
                
            } catch (e) {
                results.checkTime = performance.now() - start;
                results.timestamp = performance.now();
                results.error = e.message;
            }
            
            return results;
        }
        """

        
        # Initialize tracking
        observation_start = time.perf_counter()
        interaction_triggered = False
        
        # Track discovered coordinates
        discovered_set = set()
        
        # Track previous element state for ε detection
        prev_element = None
        
        # Calculate total interaction duration from generator
        total_interaction_duration_ms = 0
        if self.generator and hasattr(self.generator, 'interaction_timeline'):
            total_interaction_duration_ms = sum(event.get('time_cost', 0) 
                                              for event in self.generator.interaction_timeline)
        
        # Calculate total observation time needed
        total_observation_needed_ms = (self.baseline_buffer_ms + 
                                     total_interaction_duration_ms + 
                                     self.post_buffer_ms)
        
        # Convert to seconds for comparison with self.T
        total_observation_needed_seconds = total_observation_needed_ms / 1000.0
    
        
        # Main observation loop
        loop_count = 0
        
        while (time.perf_counter() - observation_start) < self.T:
            loop_count += 1
            loop_start = time.perf_counter()
            current_time_seconds = (loop_start - observation_start)
            current_time_ms = current_time_seconds * 1000  # Convert to ms
            
            # Check for interaction time - SCHEDULE ONCE at α×100ms
            if not interaction_triggered and current_time_ms >= self.baseline_buffer_ms:
                
                # Schedule ALL interactions via JavaScript setTimeout - ONCE
                js_code = """
                (data) => {
                    const baseline_buffer_ms = data.baseline_buffer_ms;
                    const timeline = data.timeline;
                    console.log('Scheduling interactions in hierarchical DOM...');
                    
                    // Schedule each interaction
                    timeline.forEach(event => {
                        setTimeout(() => {
                            try {
                                const coord = event.coord;
                                // Try multiple selectors for robustness
                                const selectors = [
                                    '[data-coord="' + JSON.stringify(coord) + '"]',
                                    '#element-' + coord.join('-'),
                                    '[data-coord*="' + coord[0] + '"][data-coord*="' + coord[1] + '"]'
                                ];
                                
                                let element = null;
                                for (const selector of selectors) {
                                    element = document.querySelector(selector);
                                    if (element) break;
                                }
                                
                                if (element && element.onclick) {
                                    element.click();
                                    console.log('✓ Executed scheduled interaction:', event.template_id, 
                                            'at coord', coord, 'depth', element.dataset.depth,
                                            'at time', baseline_buffer_ms + event.time_ms, 'ms');
                                } else {
                                    console.warn('✗ Could not execute:', event.template_id, 'at', coord,
                                            'selectors tried:', selectors);
                                }
                            } catch(e) {
                                console.error('Error scheduling interaction:', e);
                            }
                        }, baseline_buffer_ms + event.time_ms);
                    });
                    
                    return timeline.length;
                }
                """

                
                # Use generator timeline DIRECTLY (no transformation)
                if self.generator and hasattr(self.generator, 'interaction_timeline'):
                    scheduled = await page.evaluate(js_code,{'baseline_buffer_ms': self.baseline_buffer_ms,'timeline': self.generator.interaction_timeline})
                else:
                    console.print(f"[yellow]      No interactions to schedule[/yellow]")
                
                interaction_triggered = True
              
            
            # --- τ₁ measurement: Time to capture element with binary engine ---
            capture_start = time.perf_counter()
            current_element = await dom_capture.capture_single_element(
                page, 
                element_coord,
                element_with_access_path=original_element  # NEW
            )
            tau1 = (time.perf_counter() - capture_start) * 1000  # Convert to ms
            
            # Record τ₁
            obs.tau1_raw.append(tau1)
            
            # --- ε measurement: Count bitflips using binary engine ---
            epsilon_change = 0
            if prev_element is not None:
                # ALWAYS count bitflips between prev and current (even if current is None)
                epsilon_change = count_bitflips(prev_element, current_element)
            prev_element = current_element
            
            # Get timestamp
            timestamp = current_time_ms + tau1
            obs.timestamps.append(timestamp)
            
            # --- τ₂ measurement: Time to check undiscovered coordinates ---
            undiscovered_coords = [coord for coord in k1_coords if coord not in discovered_set]
            
            if undiscovered_coords:
                # Convert coordinates to list of lists for JavaScript
                coords_list = [list(coord) for coord in undiscovered_coords]
                sigma_result = await page.evaluate(check_coordinates_with_timing_js, coords_list)
                tau2 = sigma_result['checkTime']
                
                # Count how many NEW coordinates were discovered (0, 1, 2, 3...)
                new_discoveries = []
                for coord in undiscovered_coords:
                    # Check if this coordinate was discovered
                    coord_list = list(coord)
                    if any(list(disc) == coord_list for disc in sigma_result.get('discovered', [])):
                        new_discoveries.append(coord)
                
                sigma_change = len(new_discoveries)  # Could be 0, 1, 2, 3...
                
                # Update discovered set
                for coord in new_discoveries:
                    discovered_set.add(coord)
                    obs.discovered_coords.append(coord)
                    obs.discovery_times.append(timestamp)
                    obs.discovery_depths.append(self.calculate_depth(coord))
            else:
                # All coordinates already discovered
                tau2 = 0
                sigma_change = 0
            
            obs.tau2_raw.append(tau2)
            
            # Record ε/σ changes (as COUNTS, not binary)
            obs.epsilon_changes.append(epsilon_change)  # 0, 1, 2, 3...
            obs.sigma_changes.append(sigma_change)      # 0, 1, 2, 3...
            
            # Update cumulative counts
            epsilon_cumulative = sum(obs.epsilon_changes)
            sigma_cumulative = len(discovered_set)
            
            obs.epsilon_cumulative.append(epsilon_cumulative)
            obs.sigma_cumulative.append(sigma_cumulative)
            
            # Record current undiscovered counts by depth
            current_counts = {}
            for depth, coords in depth_groups.items():
                undiscovered_count = sum(1 for coord in coords if coord not in discovered_set)
                current_counts[depth] = undiscovered_count
            obs.undiscovered_counts.append(current_counts)
            
            # Calculate loop time and warn if too slow
            loop_time = (time.perf_counter() - loop_start) * 1000
            

        # Calculate τ₁ mean
        obs.tau1_mean = np.mean(obs.tau1_raw) if obs.tau1_raw else 0
        
        # Filter τ₂ by σ states
        obs.tau2_by_sigma = self._filter_tau2_by_sigma(obs)
        obs.sigma_states = list(obs.tau2_by_sigma.keys())
        
        console.print(f"[green]✅ {observation_id}: {len(obs.timestamps)} measurements in {loop_count} loops, "
                    f"λ={element_depth}, τ₁={obs.tau1_mean:.3f}ms, "
                    f"ε_total={sum(obs.epsilon_changes)}, σ_total={sigma_cumulative}, "
                    f"Timeline: [{self.baseline_buffer_ms}ms baseline][{total_interaction_duration_ms}ms interactions][{self.post_buffer_ms}ms post][/green]")
        
        await page.close()
        return obs
        
    def _filter_tau2_by_sigma(self, obs: CompleteTraversalObservation) -> Dict[int, List[float]]:
        """Group τ₂ measurements by σ value"""
        tau2_by_sigma = {}
        
        for i, sigma in enumerate(obs.sigma_cumulative):
            if i < len(obs.tau2_raw):
                if sigma not in tau2_by_sigma:
                    tau2_by_sigma[sigma] = []
                tau2_by_sigma[sigma].append(obs.tau2_raw[i])
        
        return tau2_by_sigma



# ============================================================================
# 4. COMPLETE COVARIANCE ANALYSIS FRAMEWORK
# ============================================================================

class UniversalTraversalAnalyzer:
    """
    Complete mathematical analysis of traversal physics:
    1. C_τ₁: τ₁ depth scaling covariance
    2. C_τ₂: τ₂ state equality covariance (filtered by σ)
    3. C_εσ: ε-σ temporal correlation
    4. Universal z constant estimation
    """
    
    @staticmethod
    def compute_tau1_covariance(observations: List[CompleteTraversalObservation]) -> Dict[str, Any]:
        """
        Compute C_τ₁: Covariance of τ₁ means across elements
        Tests: τ₁_i / τ₁_j = λ_i / λ_j
        """
        
        # Extract τ₁ means and depths
        tau1_means = []
        depths = []
        obs_ids = []
        
        for obs in observations:
            if obs.tau1_raw:
                tau1_means.append(np.mean(obs.tau1_raw))
                depths.append(obs.element_depth)
                obs_ids.append(obs.observation_id)
        
        if len(tau1_means) < 2:
            return {"error": "Insufficient observations for C_τ₁"}
        
        # Compute covariance matrix
        tau1_matrix = np.array(tau1_means).reshape(-1, 1)
        C_tau1 = np.cov(tau1_matrix, rowvar=False)
        
        # Compute depth ratios and τ₁ ratios
        depth_ratios = []
        tau1_ratios = []
        
        for i in range(len(depths)):
            for j in range(i + 1, len(depths)):
                depth_ratio = depths[i] / depths[j]
                tau1_ratio = tau1_means[i] / tau1_means[j] if tau1_means[j] != 0 else 0
                
                depth_ratios.append(depth_ratio)
                tau1_ratios.append(tau1_ratio)
        
        # Test Prediction 1: τ₁_i / τ₁_j = λ_i / λ_j
        correlation = 0
        if depth_ratios and tau1_ratios:
            correlation = np.corrcoef(depth_ratios, tau1_ratios)[0, 1]
        
        # Estimate universal z from τ₁ = z × λ
        z_estimates = []
        for tau1, depth in zip(tau1_means, depths):
            if depth > 0:
                z_estimates.append(tau1 / depth)
        
        z_estimate = np.mean(z_estimates) if z_estimates else 0
        z_std = np.std(z_estimates) if z_estimates else 0
        
        return {
            "covariance_matrix": C_tau1.tolist(),
            "tau1_means": tau1_means,
            "depths": depths,
            "observation_ids": obs_ids,
            "depth_ratios": depth_ratios,
            "tau1_ratios": tau1_ratios,
            "prediction_1_correlation": correlation,
            "prediction_1_passed": abs(correlation) > 0.95,
            "z_estimate_from_tau1": z_estimate,
            "z_std_from_tau1": z_std,
            "z_confidence": f"{z_estimate:.3f} ± {z_std:.3f} ms/λ"
        }
    
    @staticmethod
    def compute_tau2_covariance(observations: List[CompleteTraversalObservation]) -> Dict[str, Any]:
        """
        Compute C_τ₂: Covariance of τ₂ measurements filtered by σ-states
        Tests: τ₂_i[t] = τ₂_j[t] when σ_i[t] = σ_j[t] = σ
        """
        
        # Collect τ₂ measurements grouped by σ
        sigma_states = set()
        tau2_by_sigma_obs = {}  # {obs_id: {sigma: [tau2_values]}}
        
        for obs in observations:
            if obs.tau2_by_sigma:
                tau2_by_sigma_obs[obs.observation_id] = obs.tau2_by_sigma
                sigma_states.update(obs.tau2_by_sigma.keys())
        
        if not sigma_states:
            return {"error": "No σ states available for C_τ₂"}
        
        # Prepare data matrix: rows = observations, columns = σ states
        sigma_states_sorted = sorted(sigma_states)
        obs_ids = list(tau2_by_sigma_obs.keys())
        
        # Create matrix with mean τ₂ for each σ state
        tau2_matrix = []
        valid_obs = []
        
        for obs_id in obs_ids:
            row = []
            valid_row = True
            
            for sigma in sigma_states_sorted:
                if sigma in tau2_by_sigma_obs[obs_id]:
                    mean_tau2 = np.mean(tau2_by_sigma_obs[obs_id][sigma])
                    row.append(mean_tau2)
                else:
                    # Missing data for this σ state
                    row.append(np.nan)
            
            # Only include rows with sufficient data
            if sum(~np.isnan(row)) >= 2:  # At least 2 non-NaN values
                tau2_matrix.append(row)
                valid_obs.append(obs_id)
        
        if len(tau2_matrix) < 2:
            return {"error": "Insufficient data for C_τ₂"}
        
        # Convert to numpy array and handle missing values
        tau2_array = np.array(tau2_matrix)
        
        # Compute pairwise covariance (handling NaNs)
        n_obs, n_sigma = tau2_array.shape
        C_tau2 = np.full((n_sigma, n_sigma), np.nan)
        
        for i in range(n_sigma):
            for j in range(i, n_sigma):
                # Get valid pairs (non-NaN in both columns)
                valid_idx = ~np.isnan(tau2_array[:, i]) & ~np.isnan(tau2_array[:, j])
                if np.sum(valid_idx) >= 2:
                    cov_ij = np.cov(tau2_array[valid_idx, i], tau2_array[valid_idx, j])[0, 1]
                    C_tau2[i, j] = cov_ij
                    C_tau2[j, i] = cov_ij
        
        # Test Prediction 2: Diagonal should be ~0 (τ₂ equality at same σ)
        diagonal_variances = []
        for i in range(n_sigma):
            valid_idx = ~np.isnan(tau2_array[:, i])
            if np.sum(valid_idx) >= 2:
                variance = np.var(tau2_array[valid_idx, i])
                diagonal_variances.append(variance)
        
        mean_diag_variance = np.mean(diagonal_variances) if diagonal_variances else np.nan
        
        return {
            "covariance_matrix": C_tau2.tolist(),
            "sigma_states": sigma_states_sorted,
            "observation_ids": valid_obs,
            "tau2_matrix": tau2_matrix,
            "diagonal_variances": diagonal_variances,
            "mean_diagonal_variance": mean_diag_variance,
            "prediction_2_passed": mean_diag_variance < 0.1 if not np.isnan(mean_diag_variance) else False,
            "n_observations": n_obs,
            "n_sigma_states": n_sigma
        }
    
    @staticmethod
    def compute_epsilon_sigma_correlation(observations: List[CompleteTraversalObservation]) -> Dict[str, Any]:
        """
        Compute C_εσ: Cross-correlation between ε and σ over time
        ε[t] = count of bitflips at time t (0, 1, 2, 3...)
        σ[t] = count of new coordinates at time t (0, 1, 2, 3...)
        """
        
        # Collect ε and σ time series
        all_correlations = []
        max_lag = 10  # Maximum lag to compute
        
        for obs in observations:
            if len(obs.epsilon_changes) > max_lag and len(obs.sigma_changes) > max_lag:
                epsilon_series = np.array(obs.epsilon_changes)
                sigma_series = np.array(obs.sigma_changes)
                
                # Compute cross-correlation
                correlations = []
                for lag in range(-max_lag, max_lag + 1):
                    if lag <= 0:
                        eps_shifted = epsilon_series[-lag:] if lag < 0 else epsilon_series
                        sig_shifted = sigma_series[:len(eps_shifted)] if lag < 0 else sigma_series
                    else:
                        sig_shifted = sigma_series[lag:]
                        eps_shifted = epsilon_series[:len(sig_shifted)]
                    
                    if len(eps_shifted) > 1 and len(sig_shifted) > 1:
                        corr = np.corrcoef(eps_shifted, sig_shifted)[0, 1]
                        correlations.append((lag, corr))
                    else:
                        correlations.append((lag, 0))
                
                all_correlations.append(correlations)
        
        if not all_correlations:
            return {"error": "Insufficient data for C_εσ"}
        
        # Average correlations across observations
        lags = list(range(-max_lag, max_lag + 1))
        avg_correlations = []
        
        for lag_idx, lag in enumerate(lags):
            lag_correlations = []
            for obs_corrs in all_correlations:
                if lag_idx < len(obs_corrs):
                    lag_correlations.append(obs_corrs[lag_idx][1])
            
            if lag_correlations:
                avg_corr = np.mean(lag_correlations)
                avg_correlations.append((lag, avg_corr))
        
        # Find peak correlation and lag
        peak_lag = 0
        peak_correlation = 0
        for lag, corr in avg_correlations:
            if abs(corr) > abs(peak_correlation):
                peak_correlation = corr
                peak_lag = lag
        
        return {
            "cross_correlations": avg_correlations,
            "peak_lag": peak_lag,
            "peak_correlation": peak_correlation,
            "suggests_causality": abs(peak_correlation) > 0.5 and peak_lag != 0,
            "max_lag_computed": max_lag,
            "n_observations": len(all_correlations)
        }
    
    @staticmethod
    def analyze_cost_decomposition(observations: List[CompleteTraversalObservation]) -> Dict[str, Any]:
        """
        Analyze cost decomposition: Δτ₂ = -z × Σ_λ (k_λ × λ)
        and cross-validation: (τ₁_i - τ₁_j) / (Δτ₂/k_λ) = (λ_i - λ_j) / (-λ)
        """
        
        results = {
            "single_depth_discoveries": [],
            "z_estimates_from_tau2": [],
            "cross_validation_tests": []
        }
        
        # Find single-depth discovery events
        for obs in observations:
            if len(obs.discovery_depths) >= 2:
                # Look for periods where discoveries happen at only one depth
                discovery_times = obs.discovery_times
                discovery_depths = obs.discovery_depths
                
                # Group consecutive discoveries
                current_group = []
                single_depth_groups = []
                
                for i in range(len(discovery_times)):
                    if not current_group:
                        current_group.append(i)
                    else:
                        # Check if same depth and within time window
                        last_idx = current_group[-1]
                        if (discovery_depths[i] == discovery_depths[last_idx] and
                            discovery_times[i] - discovery_times[last_idx] < 50):  # 50ms window
                            current_group.append(i)
                        else:
                            if len(current_group) >= 2:  # At least 2 discoveries
                                single_depth_groups.append({
                                    'depth': discovery_depths[current_group[0]],
                                    'indices': current_group.copy(),
                                    'k_lambda': len(current_group),
                                    'start_time': discovery_times[current_group[0]],
                                    'end_time': discovery_times[current_group[-1]]
                                })
                            current_group = [i]
                
                # Check last group
                if len(current_group) >= 2:
                    single_depth_groups.append({
                        'depth': discovery_depths[current_group[0]],
                        'indices': current_group.copy(),
                        'k_lambda': len(current_group),
                        'start_time': discovery_times[current_group[0]],
                        'end_time': discovery_times[current_group[-1]]
                    })
                
                # Analyze each single-depth discovery group
                for group in single_depth_groups:
                    depth = group['depth']
                    k_lambda = group['k_lambda']
                    
                    # Find τ₂ before and after the group
                    time_before = group['start_time'] - 10
                    time_after = group['end_time'] + 10
                    
                    # Find closest τ₂ measurements
                    idx_before = min(range(len(obs.timestamps)), 
                                    key=lambda i: abs(obs.timestamps[i] - time_before))
                    idx_after = min(range(len(obs.timestamps)), 
                                   key=lambda i: abs(obs.timestamps[i] - time_after))
                    
                    if idx_before < len(obs.tau2_raw) and idx_after < len(obs.tau2_raw):
                        tau2_before = obs.tau2_raw[idx_before]
                        tau2_after = obs.tau2_raw[idx_after]
                        delta_tau2 = tau2_after - tau2_before
                        
                        # Estimate z from Δτ₂ = -z × k_λ × λ
                        if k_lambda > 0 and depth > 0:
                            z_estimate = -delta_tau2 / (k_lambda * depth)
                            results["z_estimates_from_tau2"].append(z_estimate)
                            
                            results["single_depth_discoveries"].append({
                                "observation_id": obs.observation_id,
                                "depth": depth,
                                "k_lambda": k_lambda,
                                "delta_tau2": delta_tau2,
                                "z_estimate": z_estimate,
                                "tau2_before": tau2_before,
                                "tau2_after": tau2_after
                            })
        
        # Cross-validation tests
        if len(observations) >= 2:
            # Get z estimate from τ₁
            z_from_tau1 = UniversalTraversalAnalyzer.compute_tau1_covariance(observations)
            z_estimate_tau1 = z_from_tau1.get("z_estimate_from_tau1", 0)
            
            # Compare with z from τ₂
            if results["z_estimates_from_tau2"]:
                z_estimate_tau2 = np.mean(results["z_estimates_from_tau2"])
                z_std_tau2 = np.std(results["z_estimates_from_tau2"])
                
                # Test cross-validation formula for each single-depth discovery
                for discovery in results["single_depth_discoveries"]:
                    depth = discovery["depth"]
                    k_lambda = discovery["k_lambda"]
                    delta_tau2 = discovery["delta_tau2"]
                    
                    # Compare with τ₁ differences
                    for i in range(len(observations)):
                        for j in range(i + 1, len(observations)):
                            obs_i = observations[i]
                            obs_j = observations[j]
                            
                            tau1_i = np.mean(obs_i.tau1_raw) if obs_i.tau1_raw else 0
                            tau1_j = np.mean(obs_j.tau1_raw) if obs_j.tau1_raw else 0
                            
                            if tau1_j != 0:
                                # Left side: (τ₁_i - τ₁_j) / (Δτ₂/k_λ)
                                left_side = (tau1_i - tau1_j) / (delta_tau2 / k_lambda) if delta_tau2 != 0 else 0
                                
                                # Right side: (λ_i - λ_j) / (-λ)
                                right_side = (obs_i.element_depth - obs_j.element_depth) / (-depth)
                                
                                results["cross_validation_tests"].append({
                                    "observation_pair": f"{obs_i.observation_id}-{obs_j.observation_id}",
                                    "discovery_depth": depth,
                                    "left_side": left_side,
                                    "right_side": right_side,
                                    "absolute_error": abs(left_side - right_side),
                                    "relative_error": abs(left_side - right_side) / abs(right_side) if right_side != 0 else 0,
                                    "tau1_i": tau1_i,
                                    "tau1_j": tau1_j,
                                    "lambda_i": obs_i.element_depth,
                                    "lambda_j": obs_j.element_depth
                                })
        
        # Summary statistics
        if results["z_estimates_from_tau2"]:
            results["z_mean_tau2"] = np.mean(results["z_estimates_from_tau2"])
            results["z_std_tau2"] = np.std(results["z_estimates_from_tau2"])
            results["n_tau2_estimates"] = len(results["z_estimates_from_tau2"])
        
        if results["cross_validation_tests"]:
            errors = [test["relative_error"] for test in results["cross_validation_tests"]]
            results["cross_validation_mean_error"] = np.mean(errors)
            results["cross_validation_std_error"] = np.std(errors)
            results["n_cross_validation_tests"] = len(results["cross_validation_tests"])
        
        return results


# ============================================================================
# 6. COMPREHENSIVE EXPERIMENTAL FRAMEWORK - FIXED VERSION
# ============================================================================

def analyze_epsilon_waves(observations):
    """
    Analyze ε waves using the state transition algorithm:
    
    States:
    1. delta = 0: Inactivity (in_N)
    2. delta > 0: Positive activity (ac_pN) 
    3. delta < 0: Negative activity (ac_nN)
    
    For delta > 0: Further classify:
      - 0 < delta < z: Small positive (ac_spN)
      - delta >= z: Large positive (ac_lpN)
    
    Where z is the previous ε value (d_ep)
    """
    
    def get_state_groups(epsilon_values):
        """Convert ε values to state groups"""
        groups = []
        current_state = None
        state_start = 0
        d_ep = 0
        state_counters = {
            'in': 0,      # inactivity (delta = 0)
            'ac_p': 0,    # positive (delta > 0)
            'ac_n': 0,    # negative (delta < 0)
            'ac_sp': 0,   # small positive (0 < delta < d_ep)
            'ac_lp': 0    # large positive (delta >= d_ep)
        }
        
        for i, ep_t in enumerate(epsilon_values):
            delta = ep_t - d_ep
            
            # Determine state
            if delta == 0:
                new_state = 'in'
            elif delta > 0:
                if d_ep > 0 and 0 < delta < d_ep:
                    new_state = 'ac_sp'  # Small positive
                else:
                    new_state = 'ac_lp'  # Large positive
                # Also count as general positive
                state_counters['ac_p'] += 1
                new_state_display = 'ac_p'  # For general positive tracking
            else:  # delta < 0
                new_state = 'ac_n'
            
            # Check if state changed
            if new_state != current_state:
                # End previous group if exists
                if current_state is not None:
                    groups.append({
                        'state': current_state,
                        'start': state_start,
                        'end': i-1,
                        'duration': i - state_start,
                        'epsilon_start': epsilon_values[state_start] if state_start < len(epsilon_values) else 0,
                        'epsilon_end': epsilon_values[i-1] if i-1 >= 0 else 0,
                        'd_ep_at_start': d_ep
                    })
                
                # Start new group
                current_state = new_state
                state_start = i
                
                # Increment counter for this state type
                if new_state in state_counters:
                    state_counters[new_state] += 1
                elif new_state.startswith('ac_'):
                    state_counters['ac_p'] += 1
            
            # Update d_ep for next iteration
            d_ep = ep_t
        
        # Add final group
        if current_state is not None:
            groups.append({
                'state': current_state,
                'start': state_start,
                'end': len(epsilon_values)-1,
                'duration': len(epsilon_values) - state_start,
                'epsilon_start': epsilon_values[state_start] if state_start < len(epsilon_values) else 0,
                'epsilon_end': epsilon_values[-1],
                'd_ep_at_start': d_ep
            })
        
        return groups, state_counters
    
    # Analyze all observations
    all_analyses = {}
    
    for obs in observations:
        # Get ε values
        epsilon_values = obs.epsilon_changes
        
        # Get groups using our algorithm
        groups, state_counters = get_state_groups(epsilon_values)
        
        # Store analysis
        all_analyses[obs.observation_id] = {
            'coord': obs.element_coord,
            'depth': obs.element_depth,
            'groups': groups,
            'state_counters': state_counters,
            'total_epsilon': sum(epsilon_values),
            'epsilon_values': epsilon_values
        }
    
    return all_analyses


def print_activation_timeline(analyses):
    """Print activation timeline for all observations"""
    
    print("\n" + "="*80)
    print("ACTIVATION TIMELINE ANALYSIS")
    print("="*80)
    
    # Get all unique observation IDs
    obs_ids = list(analyses.keys())
    
    # Find all state change points across all observations
    all_change_points = set()
    
    for obs_id, analysis in analyses.items():
        for group in analysis['groups']:
            if group['state'].startswith('ac_'):  # Only activity states
                all_change_points.add(group['start'])
    
    # Sort change points
    sorted_changes = sorted(all_change_points)
    
    # Print header
    header = f"{'Time Index':<12}"
    for obs_id in obs_ids:
        depth = analyses[obs_id]['depth']
        header += f"{obs_id} (λ={depth}):<15"
    print(header)
    print("-"*80)
    
    # Print timeline for each change point
    for change_point in sorted_changes:
        row = f"{change_point:<12}"
        
        for obs_id in analyses.keys():
            analysis = analyses[obs_id]
            state_at_point = None
            
            # Find which state this observation is in at this point
            for group in analysis['groups']:
                if group['start'] <= change_point <= group['end']:
                    state_at_point = group['state']
                    break
            
            if state_at_point:
                # Color code based on state
                if state_at_point == 'in':
                    display = "in"
                elif state_at_point.startswith('ac_'):
                    display = "ACT"
                    if state_at_point == 'ac_sp':
                        display = "ac+"
                    elif state_at_point == 'ac_lp':
                        display = "AC++"
                    elif state_at_point == 'ac_n':
                        display = "ac-"
                else:
                    display = state_at_point
                
                # Check if this is exactly when activity started
                for group in analysis['groups']:
                    if group['state'].startswith('ac_') and group['start'] == change_point:
                        display = f"[{display}]"
                        break
                
                row += f"{display:<15}"
            else:
                row += f"{'':<15}"
        
        print(row)
    
    # Print state statistics
    print("\n" + "="*80)
    print("STATE STATISTICS BY DEPTH")
    print("="*80)
    
    # Group by depth
    depth_groups = {}
    for obs_id, analysis in analyses.items():
        depth = analysis['depth']
        if depth not in depth_groups:
            depth_groups[depth] = []
        depth_groups[depth].append(analysis)
    
    for depth in sorted(depth_groups.keys()):
        print(f"\nDepth λ={depth}:")
        print(f"  {'Element':<20} {'in':<6} {'ac_p':<6} {'ac_n':<6} {'ac_sp':<6} {'ac_lp':<6} {'Total ε':<8}")
        print(f"  {'-'*20} {'-'*6} {'-'*6} {'-'*6} {'-'*6} {'-'*6} {'-'*8}")
        
        total_in = total_ac_p = total_ac_n = total_ac_sp = total_ac_lp = 0
        
        for analysis in depth_groups[depth]:
            sc = analysis['state_counters']
            coord_str = str(analysis['coord'])
            if len(coord_str) > 18:
                coord_str = coord_str[:15] + "..."
            
            print(f"  {coord_str:<20} "
                  f"{sc.get('in',0):<6} "
                  f"{sc.get('ac_p',0):<6} "
                  f"{sc.get('ac_n',0):<6} "
                  f"{sc.get('ac_sp',0):<6} "
                  f"{sc.get('ac_lp',0):<6} "
                  f"{analysis['total_epsilon']:<8}")
            
            total_in += sc.get('in', 0)
            total_ac_p += sc.get('ac_p', 0)
            total_ac_n += sc.get('ac_n', 0)
            total_ac_sp += sc.get('ac_sp', 0)
            total_ac_lp += sc.get('ac_lp', 0)
        
        # Print depth totals
        print(f"  {'TOTAL (λ=' + str(depth) + ')':<20} "
              f"{total_in:<6} "
              f"{total_ac_p:<6} "
              f"{total_ac_n:<6} "
              f"{total_ac_sp:<6} "
              f"{total_ac_lp:<6} "
              f"{sum(a['total_epsilon'] for a in depth_groups[depth]):<8}")
    
    # Print wave analysis
    print("\n" + "="*80)
    print("WAVE ANALYSIS")
    print("="*80)
    
    # Find waves (clusters of activity across multiple depths)
    waves = []
    current_wave = []
    
    for change_point in sorted_changes:
        # Count how many elements have activity at this point
        active_count = 0
        for obs_id, analysis in analyses.items():
            for group in analysis['groups']:
                if (group['state'].startswith('ac_') and 
                    group['start'] <= change_point <= group['end']):
                    active_count += 1
                    break
        
        if active_count >= 2:  # At least 2 elements active = potential wave
            if not current_wave or change_point - current_wave[-1] <= 3:
                # Continue current wave
                current_wave.append(change_point)
            else:
                # Start new wave
                if current_wave:
                    waves.append(current_wave)
                current_wave = [change_point]
        else:
            # End current wave
            if current_wave:
                waves.append(current_wave)
                current_wave = []
    
    # Add last wave if exists
    if current_wave:
        waves.append(current_wave)
    
    # Print wave summary
    print(f"\nFound {len(waves)} waves:")
    for i, wave in enumerate(waves):
        if wave:
            avg_time = sum(wave) / len(wave)
            print(f"  Wave {i+1}: Time indices {wave[0]}-{wave[-1]} "
                  f"(avg: {avg_time:.1f}, duration: {wave[-1]-wave[0]})")
            
            # Show which elements are active in this wave
            active_elements = []
            for obs_id, analysis in analyses.items():
                for group in analysis['groups']:
                    if (group['state'].startswith('ac_') and
                        any(group['start'] <= t <= group['end'] for t in wave)):
                        active_elements.append(obs_id)
                        break
            
            print(f"    Active elements: {', '.join(sorted(set(active_elements)))}")

class GeneralPlotGenerator:
    """General plot generator that isolates errors - WILL WORK"""
    
    @staticmethod
    def create_normalized_eeg_plot(epsilon_series_list, element_info_list, 
                                  max_series_length=None):
        """Create normalized EEG plot with offset by turns"""
        fig = go.Figure()
        
        if not epsilon_series_list:
            return fig
        
        # Find max length
        if max_series_length is None:
            max_series_length = max(len(s) for s in epsilon_series_list)
        
        for i, (epsilon_series, elem_info) in enumerate(zip(epsilon_series_list, element_info_list)):
            # Normalize
            series_array = np.array(epsilon_series)
            if len(series_array) > 1:
                norm_series = (series_array - np.mean(series_array)) / np.std(series_array)
            else:
                norm_series = series_array
            
            # Pad
            if len(norm_series) < max_series_length:
                norm_series = np.pad(norm_series, (0, max_series_length - len(norm_series)), 'constant')
            
            # Offset by turns
            y_offset = elem_info.get('turns', 0) * 2
            y_values = norm_series + y_offset
            x_values = np.arange(len(y_values))
            
            fig.add_trace(go.Scatter(
                x=x_values,
                y=y_values,
                mode='lines',
                line=dict(width=1.5),
                name=f"{elem_info.get('id', f'Elem_{i}')} (λ={elem_info.get('depth', 0)}, ψ={elem_info.get('turns', 0)})",
                showlegend=True
            ))
        
        return fig
    
    @staticmethod
    def create_phase_separated_plot(timestamps, values, 
                                  interaction_times=None, 
                                  buffer_times=None):
        """Create phase-separated plot with markers"""
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=timestamps,
            y=values,
            mode='markers',
            marker=dict(size=6, color='blue', opacity=0.6),
            name='Observations',
            showlegend=True
        ))
        
        # Add interaction markers
        if interaction_times:
            for i, t in enumerate(interaction_times):
                fig.add_vline(x=t, line_dash="dot", line_color="red", 
                            annotation_text=f"Int {i+1}")
        
        # Add buffer markers
        if buffer_times:
            for i, t in enumerate(buffer_times):
                fig.add_vline(x=t, line_dash="dash", line_color="green",
                            annotation_text=f"Buffer {i+1}")
        
        return fig
    
    @staticmethod
    def create_state_correlation_heatmap(observations):
        """Create heatmap using state algorithm from terminal code"""
        # Use the state grouping algorithm from analyze_epsilon_waves
        analyses = analyze_epsilon_waves(observations)
        
        # Extract state time series for each observation
        state_series = []
        labels = []
        
        for obs_id, analysis in analyses.items():
            epsilon_values = analysis['epsilon_values']
            state_vector = []
            
            # Convert to state representation
            d_ep = 0
            for ep_t in epsilon_values:
                delta = ep_t - d_ep
                
                # Map to state codes
                if delta == 0:
                    state_code = 0  # in
                elif delta > 0:
                    if d_ep > 0 and 0 < delta < d_ep:
                        state_code = 1  # ac_sp
                    else:
                        state_code = 2  # ac_lp
                else:  # delta < 0
                    state_code = -1  # ac_n
                
                state_vector.append(state_code)
                d_ep = ep_t
            
            state_series.append(state_vector)
            labels.append(obs_id)
        
        # Pad to same length
        max_len = max(len(s) for s in state_series)
        padded_series = []
        for series in state_series:
            if len(series) < max_len:
                padded = series + [0] * (max_len - len(series))
            else:
                padded = series
            padded_series.append(padded)
        
        # Create correlation matrix with std adjustment
        n = len(padded_series)
        corr_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i == j:
                    corr_matrix[i, j] = 1.0
                else:
                    # Get std ratio
                    std_i = np.std(padded_series[i]) if len(padded_series[i]) > 1 else 1
                    std_j = np.std(padded_series[j]) if len(padded_series[j]) > 1 else 1
                    
                    # Avoid division by zero
                    if std_j == 0:
                        std_ratio = 1
                    else:
                        std_ratio = std_i / std_j
                    
                    # Calculate correlation
                    if len(padded_series[i]) == len(padded_series[j]):
                        corr = np.corrcoef(padded_series[i], padded_series[j])[0, 1]
                        if not np.isnan(corr):
                            corr_matrix[i, j] = corr * std_ratio
        
        # Create heatmap
        fig = go.Figure()
        fig.add_trace(go.Heatmap(
            z=corr_matrix,
            x=labels,
            y=labels,
            colorscale='RdBu',
            zmid=0,
            text=[[f"{val:.3f}" for val in row] for row in corr_matrix],
            texttemplate="%{text}",
            hovertemplate='Row: %{y}<br>Col: %{x}<br>Correlation: %{z:.3f}<extra></extra>'
        ))
        
        return fig
    
    @staticmethod
    def create_cycle_rate_analysis(element_data):
        """Create cycle rate analysis plot (NOT 3D)"""
        fig = go.Figure()
        
        depths = [e['depth'] for e in element_data]
        turns = [e['turns'] for e in element_data]
        cycle_counts = [e['cycle_count'] for e in element_data]
        
        # Calculate cycle rates (cycles per second)
        cycle_rates = []
        variances = []
        for elem in element_data:
            if elem['tau1_mean'] > 0:
                rate = 1000 / elem['tau1_mean']  # cycles per second
            else:
                rate = 0
            cycle_rates.append(rate)
            variances.append(elem['tau1_variance'])
        
        # Plot cycle rates vs depth
        fig.add_trace(go.Scatter(
            x=depths,
            y=cycle_rates,
            mode='markers',
            marker=dict(
                size=10,
                color=variances,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(
    title="Variance",
    x=0.85,
    y=0.5,
    len=0.4,
    thickness=15
)
            ),
            text=[e['id'] for e in element_data],
            hovertemplate='Element: %{text}<br>Depth: %{x}<br>Cycle Rate: %{y:.1f}/s<br>Variance: %{marker.color:.2f}<extra></extra>',
            name='Cycle Rates',
            showlegend=True
        ))
        
        fit_lines = {}
        
        # +λ correlation
        if len(depths) > 1:
            try:
                slope, intercept = np.polyfit(depths, cycle_rates, 1)
                predictions = slope * np.array(depths) + intercept
                ss_res = np.sum((cycle_rates - predictions) ** 2)
                ss_tot = np.sum((cycle_rates - np.mean(cycle_rates)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                fit_lines['+λ'] = (slope, intercept, r2)
                
                x_fit = np.array([min(depths), max(depths)])
                y_fit = slope * x_fit + intercept
                fig.add_trace(go.Scatter(
                    x=x_fit, y=y_fit, mode='lines',
                    line=dict(color='red', width=2, dash='solid'),
                    name=f'+λ (R²={r2:.3f})',
                    showlegend=True
                ))
            except:
                pass
        
        # -λ correlation
        if len(depths) > 1:
            try:
                slope, intercept = np.polyfit(depths, -np.array(cycle_rates), 1)
                predictions = slope * np.array(depths) + intercept
                ss_res = np.sum((-cycle_rates - predictions) ** 2)
                ss_tot = np.sum((-cycle_rates - np.mean(-cycle_rates)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                fit_lines['-λ'] = (slope, intercept, r2)
                
                x_fit = np.array([min(depths), max(depths)])
                y_fit = slope * x_fit + intercept
                fig.add_trace(go.Scatter(
                    x=x_fit, y=y_fit, mode='lines',
                    line=dict(color='blue', width=2, dash='dash'),
                    name=f'-λ (R²={r2:.3f})',
                    showlegend=True
                ))
            except:
                pass
        
        return fig, fit_lines
    
    @staticmethod
    def create_variance_plane_plot(depths, turns, variances, element_ids):
        """Create variance plane plot (3D) as specified"""
        fig = go.Figure()
        
        # Plot variance points
        fig.add_trace(go.Scatter3d(
            x=depths,
            y=turns,
            z=variances,
            mode='markers',
            marker=dict(
                size=8,
                color=variances,
                colorscale='RdPu',  # Purple to red
                cmin=-1,
                cmax=1,
                colorbar=dict(title="Error Rate"),
                showscale=True
            ),
            text=element_ids,
            hovertemplate='Element: %{text}<br>λ: %{x}<br>ψ: %{y}<br>Variance: %{z:.2f}<extra></extra>',
            name='Variance Data',
            showlegend=True
        ))
        
        # Try 4 combinations: +λ -t, -λ -t, -λ +t, λ -t
        combinations = [
            ('+λ -t', 1, -1),
            ('-λ -t', -1, -1),
            ('-λ +t', -1, 1),
            ('λ -t', 1, -1)  # Same as first, but keeping as requested
        ]
        
        best_r2 = -1
        best_plane = None
        
        for name, depth_coef, turn_coef in combinations:
            try:
                # Create combined variable
                combined = depth_coef * np.array(depths) + turn_coef * np.array(turns)
                
                # Fit plane
                X = np.column_stack([combined, np.ones_like(combined)])
                beta = np.linalg.lstsq(X, variances, rcond=None)[0]
                a, c = beta
                
                # Calculate R²
                predictions = a * combined + c
                ss_res = np.sum((variances - predictions) ** 2)
                ss_tot = np.sum((variances - np.mean(variances)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                
                if r2 > best_r2:
                    best_r2 = r2
                    best_plane = (a, c, r2)
                    
                    # Create plane
                    depth_range = np.linspace(min(depths), max(depths), 10)
                    turn_range = np.linspace(min(turns), max(turns), 10)
                    depth_grid, turn_grid = np.meshgrid(depth_range, turn_range)
                    combined_grid = depth_coef * depth_grid + turn_coef * turn_grid
                    var_grid = a * combined_grid + c
                    
                    fig.add_trace(go.Surface(
                        x=depth_range,
                        y=turn_range,
                        z=var_grid,
                        opacity=0.3,
                        colorscale='Blues',
                        showscale=False,
                        name=f'{name}: var = {a:.3f}({depth_coef}λ+{turn_coef}ψ) + {c:.3f}'
                    ))
                    
                    # Add residuals
                    residuals = variances - predictions
                    
                    # Add projection points
                    fig.add_trace(go.Scatter3d(
                        x=depths,
                        y=turns,
                        z=predictions,
                        mode='markers',
                        marker=dict(
                            size=6,
                            color=residuals,
                            colorscale='RdYlBu_r',
                            symbol='circle-open',
                            line=dict(width=2)
                        ),
                        name=f'{name} Projections',
                        showlegend=True
                    ))
                    
                    # Add residual lines
                    for x, y, z_actual, z_proj in zip(depths, turns, variances, predictions):
                        fig.add_trace(go.Scatter3d(
                            x=[x, x],
                            y=[y, y],
                            z=[z_actual, z_proj],
                            mode='lines',
                            line=dict(color='gray', width=1, dash='dot'),
                            showlegend=False,
                            hoverinfo='skip'
                        ))
                        
            except:
                continue
        
        return fig, best_plane
    
    @staticmethod
    def create_f_test_table(element_data):
        """Create F-test results table"""
        # Run F-tests
        test_results = {}
        
        depths = np.array([e['depth'] for e in element_data])
        turns = np.array([e['turns'] for e in element_data])
        variances = np.array([e['tau1_variance'] for e in element_data])
        cycle_counts = np.array([e['cycle_count'] for e in element_data])
        
        # Test 1: Depth groups
        if len(set(depths)) > 1:
            try:
                groups = [variances[depths == d] for d in set(depths) 
                         if len(variances[depths == d]) > 1]
                if len(groups) >= 2:
                    f_stat, p_value = stats.f_oneway(*groups)
                    test_results['Depth Groups'] = {'F': f_stat, 'p': p_value}
            except:
                test_results['Depth Groups'] = {'F': 'N/A', 'p': 'N/A'}
        
        # Test 2: Turns groups  
        if len(set(turns)) > 1:
            try:
                groups = [variances[turns == t] for t in set(turns)
                         if len(variances[turns == t]) > 1]
                if len(groups) >= 2:
                    f_stat, p_value = stats.f_oneway(*groups)
                    test_results['Turns Groups'] = {'F': f_stat, 'p': p_value}
            except:
                test_results['Turns Groups'] = {'F': 'N/A', 'p': 'N/A'}
        
        # Test 3: Cycle count correlation
        if len(variances) > 2:
            try:
                correlation = np.corrcoef(cycle_counts, variances)[0, 1]
                test_results['Cycle-Variance Correlation'] = {'r': correlation}
            except:
                test_results['Cycle-Variance Correlation'] = {'r': 'N/A'}
        
        # Create table
        fig = go.Figure()
        
        if test_results:
            headers = ['Test', 'Statistic', 'Value', 'p-value', 'Significant']
            test_names = list(test_results.keys())
            stats_type = []
            values = []
            p_values = []
            significant = []
            
            for test_name, result in test_results.items():
                if 'F' in result:
                    stats_type.append('F')
                    values.append(f"{result['F']:.3f}" if result['F'] != 'N/A' else 'N/A')
                    p_val = result.get('p')
                    p_values.append(f"{p_val:.4f}" if p_val is not None else 'N/A')
                    significant.append('✓' if p_val is not None and p_val < 0.05 else '✗')
                elif 'r' in result:
                    stats_type.append('r')
                    values.append(f"{result['r']:.3f}" if result['r'] != 'N/A' else 'N/A')
                    p_values.append('N/A')
                    significant.append('N/A')
                else:
                    stats_type.append('N/A')
                    values.append('N/A')
                    p_values.append('N/A')
                    significant.append('N/A')
            
            cells = [test_names, stats_type, values, p_values, significant]
        else:
            headers = ['Test', 'Result']
            cells = [['No tests run'], ['No results']]
        
        fig.add_trace(go.Table(
            header=dict(values=headers, fill_color='lightgray'),
            cells=dict(values=cells, fill_color='white')
        ))
        
        return fig


# ============================================================================
# UPDATED TRAVERSAL PHYSICS VISUALIZER WITH YOUR SPECIFIC CHANGES
# ============================================================================

class TraversalPhysicsVisualizer:
    """Complete visualization of traversal physics analysis - USING SAME PATTERN AS WaveformVisualizer"""
    
    @staticmethod
    def create_comprehensive_dashboard(observations: List[CompleteTraversalObservation],
                                      condition: str,
                                      epsilon_wave_analyses: Dict = None) -> go.Figure:
        """Create dashboard USING SAME PATTERN AS WaveformVisualizer - NO 3D IN SUBPLOTS"""
        
        if not observations:
            return go.Figure()
        
        # Create 3x2 layout with SPECS EXACTLY LIKE WaveformVisualizer
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                '1. τ₁ vs Depth Scaling',
                '2. Cycle Rate Analysis',
                '3. ε-σ Correlation',
                '4. Statistical Summary',
                '5. Depth Group Analysis',
                '6. Element Distribution'
            ),
            vertical_spacing=0.15,
            horizontal_spacing=0.12
        )
        
        # Extract basic statistics
        element_data = []
        for obs in observations:
            if obs.tau1_raw and len(obs.tau1_raw) > 0:
                tau1_mean = np.mean(obs.tau1_raw)
                cycle_rate = 1000 / tau1_mean if tau1_mean > 0 else 0
                
                element_data.append({
                    'id': obs.observation_id,
                    'depth': obs.element_depth,
                    'tau1_mean': tau1_mean,
                    'tau1_var': np.var(obs.tau1_raw) if len(obs.tau1_raw) > 1 else 0,
                    'cycle_rate': cycle_rate,
                    'epsilon_total': sum(obs.epsilon_changes) if obs.epsilon_changes else 0,
                    'sigma_total': len(obs.discovered_coords) if obs.discovered_coords else 0
                })
        
        if not element_data:
            empty_fig = go.Figure()
            empty_fig.add_annotation(text="No data", x=0.5, y=0.5, showarrow=False)
            return empty_fig
        
        # PLOT 1: τ₁ vs Depth
        depths = [e['depth'] for e in element_data]
        tau1_means = [e['tau1_mean'] for e in element_data]
        
        fig.add_trace(go.Scatter(
            x=depths,
            y=tau1_means,
            mode='markers+lines',
            marker=dict(size=10, color='blue'),
            line=dict(color='blue', width=2),
            name='τ₁ mean'
        ), row=1, col=1)
        
        # PLOT 2: Cycle Rate Analysis
        cycle_rates = [e['cycle_rate'] for e in element_data]
        
        fig.add_trace(go.Scatter(
            x=depths,
            y=cycle_rates,
            mode='markers',
            marker=dict(
                size=10,
                color=cycle_rates,
                colorscale='Viridis',
                showscale=True
            ),
            name='Cycle Rate'
        ), row=1, col=2)
        
        # PLOT 3: ε-σ Correlation
        epsilon_totals = [e['epsilon_total'] for e in element_data]
        sigma_totals = [e['sigma_total'] for e in element_data]
        
        fig.add_trace(go.Scatter(
            x=epsilon_totals,
            y=sigma_totals,
            mode='markers',
            marker=dict(
                size=10,
                color=depths,
                colorscale='Plasma',
                showscale=True
            ),
            name='ε vs σ'
        ), row=2, col=1)
        
        # PLOT 4: Statistical Summary (as text)
        stats_text = f"""
        Experiment: {condition}
        Observations: {len(observations)}
        Elements: {len(element_data)}
        Mean τ₁: {np.mean(tau1_means):.3f} ms
        Mean Cycle Rate: {np.mean(cycle_rates):.1f}/s
        """
        
        fig.add_trace(go.Scatter(
            x=[0], y=[0],
            mode='text',
            text=[stats_text],
            textposition="middle center",
            showlegend=False
        ), row=2, col=2)
        
        # PLOT 5: Depth Group Analysis
        depth_counts = {}
        for depth in depths:
            depth_counts[depth] = depth_counts.get(depth, 0) + 1
        
        fig.add_trace(go.Bar(
            x=list(depth_counts.keys()),
            y=list(depth_counts.values()),
            name='Elements per Depth'
        ), row=3, col=1)
        
        # PLOT 6: Element Distribution
        fig.add_trace(go.Histogram(
            x=tau1_means,
            name='τ₁ Distribution',
            nbinsx=20
        ), row=3, col=2)
        
        # Update layout - KEEPING IT SIMPLE
        fig.update_layout(
            height=1200,
            width=1600,
            title_text=f"TRAVERSAL PHYSICS: {condition}",
            showlegend=True
        )
        
        # Hide axes for stats text
        fig.update_xaxes(showticklabels=False, showgrid=False, row=2, col=2)
        fig.update_yaxes(showticklabels=False, showgrid=False, row=2, col=2)
        
        return fig
    
    # ============================================================================
    # ADD THE 3D PLOTS AS SEPARATE METHODS - EXACTLY LIKE WaveformVisualizer
    # ============================================================================
    
    @staticmethod
    def create_3d_cycle_rate_plot(element_data, condition: str) -> go.Figure:
        """Create 3D Cycle Rate plot - SEPARATE like WaveformVisualizer does"""
        if not element_data:
            return go.Figure()
        
        # Organize by depth to assign element indices
        depth_groups = {}
        for elem in element_data:
            depth = elem['depth']
            if depth not in depth_groups:
                depth_groups[depth] = []
            depth_groups[depth].append(elem)
        
        # Extract data with element indices
        x_vals = []  # Depth λ
        y_vals = []  # Element index within depth
        z_vals = []  # Cycle rate
        colors = []  # Color by τ₁ variance
        element_ids = []
        
        for depth, elems in depth_groups.items():
            for i, elem in enumerate(elems):
                x_vals.append(depth)
                y_vals.append(i)
                z_vals.append(elem['cycle_rate'])
                colors.append(elem['tau1_var'])
                element_ids.append(elem['id'])
        
        if not z_vals:
            return go.Figure()
        
        # Create 3D scatter - EXACT PATTERN AS WaveformVisualizer
        fig = go.Figure()
        
        fig.add_trace(go.Scatter3d(
            x=x_vals,
            y=y_vals,
            z=z_vals,
            mode='markers',
            marker=dict(
                size=8,
                color=colors,
                colorscale='Viridis',
                cmin=min(colors) if colors else 0,
                cmax=max(colors) if colors else 1,
                colorbar=dict(title="τ₁ Variance", x=1.02),
                symbol='circle'
            ),
            name='Cycle Rate Data',
            text=element_ids,
            hovertemplate='%{text}<br>λ=%{x}, e=%{y}<br>Rate=%{z:.1f}/s<extra></extra>'
        ))
        
        # Fit plane
        try:
            X = np.column_stack([x_vals, y_vals, np.ones_like(x_vals)])
            coeffs, _, _, _ = np.linalg.lstsq(X, z_vals, rcond=None)
            a, b, c = coeffs
            
            # Create plane surface
            x_range = np.linspace(min(x_vals), max(x_vals), 10)
            y_range = np.linspace(min(y_vals), max(y_vals), 10)
            x_grid, y_grid = np.meshgrid(x_range, y_range)
            z_grid = a * x_grid + b * y_grid + c
            
            fig.add_trace(go.Surface(
                x=x_range,
                y=y_range,
                z=z_grid,
                opacity=0.3,
                colorscale='Blues',
                showscale=False,
                name=f'Plane: rate = {a:.3f}λ + {b:.3f}e + {c:.3f}'
            ))
        except:
            pass
        
        fig.update_layout(
            scene=dict(
                xaxis_title='Depth λ',
                yaxis_title='Element Index e',
                zaxis_title='Cycle Rate (1/s)',
                camera=dict(eye=dict(x=1.5, y=1.5, z=1.2))
            ),
            title=f'3D Cycle Rate vs (λ, e): {condition}',
            height=800,
            width=1200
        )
        
        return fig
    
    @staticmethod
    def create_3d_variance_plot(element_data, condition: str) -> go.Figure:
        """Create 3D Variance plot - SEPARATE like WaveformVisualizer does"""
        if not element_data:
            return go.Figure()
        
        # Organize by depth
        depth_groups = {}
        for elem in element_data:
            depth = elem['depth']
            if depth not in depth_groups:
                depth_groups[depth] = []
            depth_groups[depth].append(elem)
        
        # Extract data
        x_vals = []  # Depth λ
        y_vals = []  # Element index within depth
        z_vals = []  # τ₁ variance
        colors = []  # Color by cycle rate
        element_ids = []
        
        for depth, elems in depth_groups.items():
            for i, elem in enumerate(elems):
                x_vals.append(depth)
                y_vals.append(i)
                z_vals.append(elem['tau1_var'])
                colors.append(elem['cycle_rate'])
                element_ids.append(elem['id'])
        
        if not z_vals:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter3d(
            x=x_vals,
            y=y_vals,
            z=z_vals,
            mode='markers',
            marker=dict(
                size=8,
                color=colors,
                colorscale='Plasma',
                cmin=min(colors) if colors else 0,
                cmax=max(colors) if colors else 100,
                colorbar=dict(title="Cycle Rate (1/s)", x=1.02),
                symbol='circle'
            ),
            name='τ₁ Variance',
            text=element_ids,
            hovertemplate='%{text}<br>λ=%{x}, e=%{y}<br>Var=%{z:.3f}<br>Rate=%{marker.color:.1f}/s<extra></extra>'
        ))
        
        fig.update_layout(
            scene=dict(
                xaxis_title='Depth λ',
                yaxis_title='Element Index e',
                zaxis_title='τ₁ Variance',
                camera=dict(eye=dict(x=1.5, y=1.5, z=1.2))
            ),
            title=f'3D τ₁ Variance vs (λ, e): {condition}',
            height=800,
            width=1200
        )
        
        return fig

# ============================================================================
# WAVEFORM VISUALIZER - WITH ALL 3 CHANGES
# ============================================================================

class WaveformVisualizer:
    """Waveform visualization with 3D plots, error residuals, and Z-B surface"""
    
    
    @staticmethod
    def _calculate_depth_phase_stats(observations, phase_boundaries):
        """Calculate statistics by depth and phase"""
        depth_stats = {}
        
        baseline_end = phase_boundaries['baseline_end']
        interaction_end = phase_boundaries.get('interaction_end', 1000)
        
        for obs in observations:
            if not obs.tau1_raw or not obs.timestamps:
                continue
                
            depth = obs.element_depth
            
            if depth not in depth_stats:
                depth_stats[depth] = {
                    'baseline': {'tau1': [], 'timestamps': []},
                    'active': {'tau1': [], 'timestamps': []},
                    'deactivate': {'tau1': [], 'timestamps': []}
                }
            
            # Categorize each measurement by phase
            for timestamp, tau1 in zip(obs.timestamps, obs.tau1_raw):
                if timestamp <= baseline_end:
                    phase = 'baseline'
                elif timestamp <= interaction_end:
                    phase = 'active'
                else:
                    phase = 'deactivate'
                
                depth_stats[depth][phase]['tau1'].append(tau1)
                depth_stats[depth][phase]['timestamps'].append(timestamp)
        
        # Calculate statistics for each depth-phase
        for depth in depth_stats:
            for phase in ['baseline', 'active', 'deactivate']:
                phase_data = depth_stats[depth][phase]
                tau1_values = phase_data['tau1']
                
                if tau1_values:
                    phase_data['mean'] = np.mean(tau1_values)
                    phase_data['var'] = np.var(tau1_values) if len(tau1_values) > 1 else 0
                    phase_data['n'] = len(tau1_values)
                    phase_data['cycle_rate_mean'] = 1000 / phase_data['mean'] if phase_data['mean'] > 0 else 0
                else:
                    phase_data['mean'] = 0
                    phase_data['var'] = 0
                    phase_data['n'] = 0
                    phase_data['cycle_rate_mean'] = 0
        
        return depth_stats
    
    @staticmethod
    def _create_depth_box_plot(depth_stats):
        """Create box plot of τ₁ by depth"""
        fig = go.Figure()
        
        depths = sorted(depth_stats.keys())
        
        for depth in depths:
            # Combine all τ₁ values for this depth across phases
            all_tau1 = []
            for phase in ['baseline', 'active', 'deactivate']:
                all_tau1.extend(depth_stats[depth][phase]['tau1'])
            
            if all_tau1:
                fig.add_trace(go.Box(
                    y=all_tau1,
                    name=f'λ={depth}',
                    boxpoints='outliers',
                    jitter=0.3,
                    pointpos=-1.8
                ))
        
        return fig


    @staticmethod
    def extract_observations_data(observations, alpha, T_ms, interaction_timeline):
        """Extract data with phase information"""
        element_data = []
        epsilon_series_list = []
        element_info_list = []
        phase_variance_data = {'baseline': [], 'active': [], 'deactivate': []}
        
        baseline_end = alpha * 100
        interaction_duration = sum(e.get('time_cost', 0) for e in interaction_timeline) if interaction_timeline else 0
        interaction_end = baseline_end + interaction_duration
        
        for obs in observations:
            if not obs.tau1_raw or not obs.timestamps:
                continue
            
            # Calculate statistics by phase
            baseline_tau1 = []
            active_tau1 = []
            deactivate_tau1 = []
            
            for timestamp, tau1 in zip(obs.timestamps, obs.tau1_raw):
                if timestamp <= baseline_end:
                    baseline_tau1.append(tau1)
                elif timestamp <= interaction_end:
                    active_tau1.append(tau1)
                else:
                    deactivate_tau1.append(tau1)
            
            # Store phase variances
            if baseline_tau1:
                phase_variance_data['baseline'].append(np.var(baseline_tau1))
            if active_tau1:
                phase_variance_data['active'].append(np.var(active_tau1))
            if deactivate_tau1:
                phase_variance_data['deactivate'].append(np.var(deactivate_tau1))
            
            # Element data
            tau1_mean = np.mean(obs.tau1_raw)
            elem_info = {
                'id': obs.observation_id,
                'coord': obs.element_coord,
                'depth': obs.element_depth,
                'tau1_mean': tau1_mean,
                'tau1_var': np.var(obs.tau1_raw) if len(obs.tau1_raw) > 1 else 0,
                'cycle_rate_mean': 1000 / tau1_mean if tau1_mean > 0 else 0,
                'cycle_count': len(obs.tau1_raw),
                'baseline_var': np.var(baseline_tau1) if baseline_tau1 else 0,
                'active_var': np.var(active_tau1) if active_tau1 else 0,
                'deactivate_var': np.var(deactivate_tau1) if deactivate_tau1 else 0
            }
            
            element_data.append(elem_info)
            
            if obs.epsilon_changes and len(obs.epsilon_changes) > 0:
                epsilon_series_list.append(obs.epsilon_changes)
                element_info_list.append(elem_info)
        
        # Calculate phase variance matrix (B)
        phase_variance_matrix = np.zeros((3, 3))
        phase_names = ['baseline', 'active', 'deactivate']
        for i, phase1 in enumerate(phase_names):
            for j, phase2 in enumerate(phase_names):
                if phase_variance_data[phase1] and phase_variance_data[phase2]:
                    phase_variance_matrix[i, j] = np.cov(
                        phase_variance_data[phase1], 
                        phase_variance_data[phase2]
                    )[0, 1] if len(phase_variance_data[phase1]) > 1 and len(phase_variance_data[phase2]) > 1 else 0
        
        return {
            'element_data': element_data,
            'epsilon_series_list': epsilon_series_list,
            'element_info_list': element_info_list,
            'phase_boundaries': {'baseline_end': baseline_end, 'interaction_end': interaction_end},
            'phase_variance_matrix': phase_variance_matrix,
            'phase_names': phase_names,
            'phase_variance_data': phase_variance_data
        }
    




    def _create_3d_cycle_rate_with_residuals(element_data):
        """3D cycle rate plot with error residuals and equation annotation"""
        fig = go.Figure()
        
        if not element_data:
            return fig
        
        # Extract data
        depths = []
        cycle_rates = []
        cycle_counts = []
        variances = []
        phase_weights = []  # Weight by phase variance
        element_ids = []
        
        for elem in element_data:
            depths.append(elem['depth'])
            cycle_rates.append(elem['cycle_rate_mean'])
            cycle_counts.append(elem['cycle_count'])
            variances.append(elem['tau1_var'])
            # Calculate phase weight: sum of phase variances
            phase_weight = elem['baseline_var'] + elem['active_var'] + elem['deactivate_var']
            phase_weights.append(phase_weight)
            element_ids.append(elem['id'])
        
        # Create 3D scatter plot with phase as 4th dimension (color/size)
        fig.add_trace(go.Scatter3d(
            x=depths,
            y=cycle_counts,
            z=cycle_rates,
            mode='markers',
            marker=dict(
                size=8,
                color=phase_weights,  # Color by phase variance
                colorscale='RdPu',  # Purple to red
                cmin=-1,
                cmax=1,
                colorbar=dict(title="Phase Variance Sum"),
                showscale=True
            ),
            text=element_ids,
            hovertemplate='Element: %{text}<br>λ: %{x}<br>Cycles: %{y}<br>Rate: %{z:.1f}/s<br>Phase Var: %{marker.color:.3f}<extra></extra>',
            name='Cycle Rate Data'
        ))
        
        # Test 4 combinations for best fit
        combinations = [
            ('++', 1, 1, 'red'),
            ('+-', 1, -1, 'blue'),
            ('-+', -1, 1, 'green'),
            ('--', -1, -1, 'purple')
        ]
        
        best_r2 = -1
        best_plane = None
        best_predictions = None
        best_residuals = None
        
        for name, depth_coef, count_coef, color in combinations:
            try:
                combined = depth_coef * np.array(depths) + count_coef * np.array(cycle_counts)
                X = np.column_stack([combined, np.ones_like(combined)])
                beta = np.linalg.lstsq(X, cycle_rates, rcond=None)[0]
                a, b = beta
                
                predictions = a * combined + b
                residuals = np.array(cycle_rates) - predictions
                
                ss_res = np.sum(residuals ** 2)
                ss_tot = np.sum((cycle_rates - np.mean(cycle_rates)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                
                if r2 > best_r2:
                    best_r2 = r2
                    best_plane = (a, b, r2, name, depth_coef, count_coef)
                    best_predictions = predictions
                    best_residuals = residuals
                
                # Create plane surface
                depth_range = np.linspace(min(depths), max(depths), 10)
                count_range = np.linspace(min(cycle_counts), max(cycle_counts), 10)
                depth_grid, count_grid = np.meshgrid(depth_range, count_range)
                combined_grid = depth_coef * depth_grid + count_coef * count_grid
                rate_grid = a * combined_grid + b
                
                fig.add_trace(go.Surface(
                    x=depth_range,
                    y=count_range,
                    z=rate_grid,
                    opacity=0.1,
                    colorscale=[[0, color], [1, color]],
                    showscale=False,
                    name=f'{name}: R²={r2:.3f}'
                ))
                
            except Exception:
                continue
        
        # Highlight best plane and add error residuals
        if best_plane:
            a, b, r2, name, depth_coef, count_coef = best_plane
            
            # Create best plane with higher opacity
            depth_range = np.linspace(min(depths), max(depths), 10)
            count_range = np.linspace(min(cycle_counts), max(cycle_counts), 10)
            depth_grid, count_grid = np.meshgrid(depth_range, count_range)
            combined_grid = depth_coef * depth_grid + count_coef * count_grid
            rate_grid = a * combined_grid + b
            
            fig.add_trace(go.Surface(
                x=depth_range,
                y=count_range,
                z=rate_grid,
                opacity=0.5,
                colorscale='Viridis',
                showscale=False,
                name=f'BEST: {name} (R²={r2:.3f})'
            ))
            
            # Add error residuals as 3D lines from points to plane
            for i, (x, y, z_actual, z_proj) in enumerate(zip(depths, cycle_counts, cycle_rates, best_predictions)):
                # Calculate 3D distance (residual magnitude)
                distance = abs(z_actual - z_proj)
                
                fig.add_trace(go.Scatter3d(
                    x=[x, x],
                    y=[y, y],
                    z=[z_actual, z_proj],
                    mode='lines',
                    line=dict(color='gray', width=2, dash='dot'),
                    showlegend=(i == 0),
                    name='Error Residuals' if i == 0 else None,
                    hoverinfo='skip'
                ))
            
            # Add equation annotation
            fig.add_annotation(
                x=0.02, y=0.98, xref="paper", yref="paper",
                text=f"Best Fit: rate = {a:.3f}({depth_coef}λ {count_coef:+d}count) + {b:.3f}<br>R² = {r2:.3f}<br>Avg Residual = {np.mean(np.abs(best_residuals)):.3f}",
                showarrow=False,
                font=dict(size=10),
                bgcolor="white",
                bordercolor="black",
                borderwidth=1
            )
        
        return fig
    
    @staticmethod
    def _create_phase_depth_correlation_heatmap(observations, depths):
        """(phase + depth) × (phase + depth) correlation matrix"""
        if not observations:
            return go.Figure()
        
        # Get unique depths
        unique_depths = sorted(list(set(depths)))
        
        # Build phase-depth vectors for each observation
        phase_depth_vectors = []
        
        for obs in observations:
            if not obs.tau1_raw or not obs.timestamps:
                continue
            
            # Extract τ₁ values by phase for this observation
            # We'll use the first observation's timestamps as reference
            baseline_tau1 = []
            active_tau1 = []
            deactivate_tau1 = []
            depth_tau1 = {depth: [] for depth in unique_depths}
            
            for timestamp, tau1 in zip(obs.timestamps, obs.tau1_raw):
                # Categorize by phase (simplified - using first 1/3, middle 1/3, last 1/3)
                n = len(obs.timestamps)
                idx = obs.timestamps.index(timestamp) if timestamp in obs.timestamps else 0
                
                if idx < n/3:
                    baseline_tau1.append(tau1)
                elif idx < 2*n/3:
                    active_tau1.append(tau1)
                else:
                    deactivate_tau1.append(tau1)
                
                # Group by depth (all observations at same depth)
                depth_tau1[obs.element_depth].append(tau1)
            
            # Create vector: [phase_0_mean, phase_1_mean, phase_2_mean, depth_1_mean, ...]
            vector = []
            
            # Phase means
            vector.append(np.mean(baseline_tau1) if baseline_tau1 else 0)
            vector.append(np.mean(active_tau1) if active_tau1 else 0)
            vector.append(np.mean(deactivate_tau1) if deactivate_tau1 else 0)
            
            # Depth means
            for depth in unique_depths:
                if depth_tau1[depth]:
                    vector.append(np.mean(depth_tau1[depth]))
                else:
                    vector.append(0)
            
            phase_depth_vectors.append(vector)
        
        if not phase_depth_vectors or len(phase_depth_vectors) < 2:
            return go.Figure()
        
        # Create correlation matrix
        vectors_array = np.array(phase_depth_vectors)
        corr_matrix = np.corrcoef(vectors_array.T)
        
        # Create labels
        labels = ['Phase 0', 'Phase 1', 'Phase 2']
        labels.extend([f'λ={d}' for d in unique_depths])
        
        # Create heatmap
        fig = go.Figure()
        fig.add_trace(go.Heatmap(
            z=corr_matrix,
            x=labels,
            y=labels,
            colorscale='RdBu',
            zmid=0,
            text=[[f"{val:.3f}" for val in row] for row in corr_matrix],
            texttemplate="%{text}",
            hovertemplate='X: %{x}<br>Y: %{y}<br>Correlation: %{z:.3f}<extra></extra>'
        ))
        
        fig.update_layout(
            title='Phase-Depth Correlation Matrix',
            xaxis_title='Phase + Depth Variables',
            yaxis_title='Phase + Depth Variables'
        )
        
        return fig
    

    @staticmethod
    def _create_zb_curved_surface(element_data, phase_variance_matrix, observations=None):
        """
        Z-B Curved Surface: y_scaled = B⁻¹ × y_raw where B is phase variance matrix
        Shows: Raw vs scaled cycle rates, A(λ) depth correlation, and fit metrics
        """
        if not element_data or not observations:
            return go.Figure()
        
        # ========== 1. EXTRACT PHASE DATA ==========
        element_phase_data = {}
        
        for obs in observations:
            if not obs.tau1_raw or not obs.timestamps or len(obs.tau1_raw) < 6:
                continue
            
            element_id = obs.observation_id
            depth = obs.element_depth
            
            # Get element from element_data
            elem_info = next((e for e in element_data if e['id'] == element_id), None)
            if not elem_info:
                continue
            
            # Separate into 3 equal phases
            n = len(obs.tau1_raw)
            phase_size = max(1, n // 3)
            
            phase0 = obs.tau1_raw[:phase_size]
            phase1 = obs.tau1_raw[phase_size:min(2*phase_size, n)]
            phase2 = obs.tau1_raw[min(2*phase_size, n):]
            
            # Convert τ₁ to cycle rates
            phase0_rates = [1000 / t if t > 0 else 0 for t in phase0]
            phase1_rates = [1000 / t if t > 0 else 0 for t in phase1]
            phase2_rates = [1000 / t if t > 0 else 0 for t in phase2]
            
            element_phase_data[element_id] = {
                'depth': depth,
                'phases': [phase0_rates, phase1_rates, phase2_rates],
                'mean_rate': elem_info['cycle_rate_mean'],
                'coord': elem_info.get('coord', (0, 0))
            }
        
        if len(element_phase_data) < 3:
            return go.Figure()
        
        # ========== 2. USE PROVIDED PHASE VARIANCE MATRIX OR CALCULATE B ==========
        if phase_variance_matrix is not None and phase_variance_matrix.shape == (3, 3):
            B = phase_variance_matrix
        else:
            # Calculate B from phase data
            n_phases = 3
            phase_vectors = [[] for _ in range(n_phases)]
            
            for elem_id, data in element_phase_data.items():
                for phase_idx in range(n_phases):
                    if data['phases'][phase_idx]:
                        phase_mean = np.mean(data['phases'][phase_idx])
                        phase_vectors[phase_idx].append(phase_mean)
            
            # Build B matrix (covariance)
            B = np.zeros((n_phases, n_phases))
            for i in range(n_phases):
                for j in range(n_phases):
                    if phase_vectors[i] and phase_vectors[j] and len(phase_vectors[i]) == len(phase_vectors[j]):
                        if len(phase_vectors[i]) > 1:
                            B[i, j] = np.cov(phase_vectors[i], phase_vectors[j])[0, 1]
        
        # Ensure B is invertible
        B = B + np.eye(3) * 0.001
        
        try:
            B_inv = np.linalg.inv(B)
        except:
            B_inv = np.linalg.pinv(B)
        
        # ========== 3. SCALE CYCLE RATES ==========
        scaled_data = []
        
        for elem_id, data in element_phase_data.items():
            depth = data['depth']
            phase_means = [np.mean(p) if p else 0 for p in data['phases']]
            
            # Raw: average of phase means
            valid_means = [pm for pm in phase_means if pm > 0]
            y_raw = np.mean(valid_means) if valid_means else 0
            
            # Scaled: B⁻¹ × phase_means
            phase_vec = np.array(phase_means).reshape(-1, 1)
            scaled_vec = B_inv @ phase_vec
            y_scaled = np.mean(scaled_vec)
            
            scaled_data.append({
                'id': elem_id,
                'depth': depth,
                'y_raw': y_raw,
                'y_scaled': y_scaled,
                'phase_means': phase_means,
                'coord': data['coord']
            })
        
        if not scaled_data:
            return go.Figure()
        
        # ========== 4. FIT EQUATION PARAMETERS ==========
        # Extract plotting data
        depths = [d['depth'] for d in scaled_data]
        raw_rates = [d['y_raw'] for d in scaled_data]
        scaled_rates = [d['y_scaled'] for d in scaled_data]
        element_ids = [d['id'] for d in scaled_data]
        
        # Calculate element indices within depth
        depth_element_indices = {}
        element_indices = []
        for d in scaled_data:
            depth = d['depth']
            if depth not in depth_element_indices:
                depth_element_indices[depth] = 0
            element_indices.append(depth_element_indices[depth])
            depth_element_indices[depth] += 1
        
        # ========== 5. FIT MODELS AND EXTRACT EQUATION PARAMETERS ==========
        equation_params = {}
        
        # Model 1: Raw rates vs depth (linear)
        if len(set(depths)) > 1:
            X_raw = np.column_stack([depths, np.ones_like(depths)])
            try:
                coeffs_raw, residuals_raw, rank_raw, s_raw = np.linalg.lstsq(X_raw, raw_rates, rcond=None)
                a_raw, b_raw = coeffs_raw
                pred_raw = a_raw * np.array(depths) + b_raw
                ss_res_raw = np.sum((raw_rates - pred_raw) ** 2)
                ss_tot_raw = np.sum((raw_rates - np.mean(raw_rates)) ** 2)
                r2_raw = 1 - (ss_res_raw / ss_tot_raw) if ss_tot_raw > 0 else 0
                
                equation_params['raw_model'] = {
                    'equation': f'y_raw = {a_raw:.3f}λ + {b_raw:.3f}',
                    'params': {'a': a_raw, 'b': b_raw},
                    'r2': r2_raw,
                    'ss_res': ss_res_raw,
                    'ss_tot': ss_tot_raw
                }
            except:
                equation_params['raw_model'] = None
        
        # Model 2: Scaled rates vs depth (linear)
        if len(set(depths)) > 1:
            X_scaled = np.column_stack([depths, np.ones_like(depths)])
            try:
                coeffs_scaled, residuals_scaled, rank_scaled, s_scaled = np.linalg.lstsq(X_scaled, scaled_rates, rcond=None)
                a_scaled, b_scaled = coeffs_scaled
                pred_scaled = a_scaled * np.array(depths) + b_scaled
                ss_res_scaled = np.sum((scaled_rates - pred_scaled) ** 2)
                ss_tot_scaled = np.sum((scaled_rates - np.mean(scaled_rates)) ** 2)
                r2_scaled = 1 - (ss_res_scaled / ss_tot_scaled) if ss_tot_scaled > 0 else 0
                
                equation_params['scaled_model'] = {
                    'equation': f'y_scaled = {a_scaled:.3f}λ + {b_scaled:.3f}',
                    'params': {'a': a_scaled, 'b': b_scaled},
                    'r2': r2_scaled,
                    'ss_res': ss_res_scaled,
                    'ss_tot': ss_tot_scaled
                }
            except:
                equation_params['scaled_model'] = None
        
        # Model 3: Full 3D model (rate = α·λ + β·e + γ)
        X_3d = np.column_stack([depths, element_indices, np.ones_like(depths)])
        try:
            coeffs_3d_raw, residuals_3d_raw, rank_3d_raw, s_3d_raw = np.linalg.lstsq(X_3d, raw_rates, rcond=None)
            alpha_raw, beta_raw, gamma_raw = coeffs_3d_raw
            pred_3d_raw = alpha_raw * np.array(depths) + beta_raw * np.array(element_indices) + gamma_raw
            ss_res_3d_raw = np.sum((raw_rates - pred_3d_raw) ** 2)
            ss_tot_3d_raw = np.sum((raw_rates - np.mean(raw_rates)) ** 2)
            r2_3d_raw = 1 - (ss_res_3d_raw / ss_tot_3d_raw) if ss_tot_3d_raw > 0 else 0
            
            equation_params['3d_raw_model'] = {
                'equation': f'y_raw = {alpha_raw:.3f}λ + {beta_raw:.3f}e + {gamma_raw:.3f}',
                'params': {'α': alpha_raw, 'β': beta_raw, 'γ': gamma_raw},
                'r2': r2_3d_raw,
                'ss_res': ss_res_3d_raw,
                'ss_tot': ss_tot_3d_raw
            }
        except:
            equation_params['3d_raw_model'] = None
        
        # Model 4: 3D model for scaled rates
        try:
            coeffs_3d_scaled, residuals_3d_scaled, rank_3d_scaled, s_3d_scaled = np.linalg.lstsq(X_3d, scaled_rates, rcond=None)
            alpha_scaled, beta_scaled, gamma_scaled = coeffs_3d_scaled
            pred_3d_scaled = alpha_scaled * np.array(depths) + beta_scaled * np.array(element_indices) + gamma_scaled
            ss_res_3d_scaled = np.sum((scaled_rates - pred_3d_scaled) ** 2)
            ss_tot_3d_scaled = np.sum((scaled_rates - np.mean(scaled_rates)) ** 2)
            r2_3d_scaled = 1 - (ss_res_3d_scaled / ss_tot_3d_scaled) if ss_tot_3d_scaled > 0 else 0
            
            equation_params['3d_scaled_model'] = {
                'equation': f'y_scaled = {alpha_scaled:.3f}λ + {beta_scaled:.3f}e + {gamma_scaled:.3f}',
                'params': {'α': alpha_scaled, 'β': beta_scaled, 'γ': gamma_scaled},
                'r2': r2_3d_scaled,
                'ss_res': ss_res_3d_scaled,
                'ss_tot': ss_tot_3d_scaled
            }
        except:
            equation_params['3d_scaled_model'] = None
        
        # Model 5: B⁻¹ transformation parameters
        equation_params['B_inv_params'] = {
            'B_matrix': B.tolist(),
            'B_inv_matrix': B_inv.tolist(),
            'B_det': np.linalg.det(B),
            'B_cond': np.linalg.cond(B)
        }
        
        # ========== 6. CREATE 3D PLOT ==========
        fig = go.Figure()
        
        # Plot raw rates (original)
        fig.add_trace(go.Scatter3d(
            x=depths,
            y=element_indices,
            z=raw_rates,
            mode='markers',
            marker=dict(
                size=8,
                color=raw_rates,
                colorscale='Viridis',
                cmin=min(raw_rates) if raw_rates else 0,
                cmax=max(raw_rates) if raw_rates else 100,
                colorbar=dict(title="Raw Rate", x=1.02),
                symbol='circle'
            ),
            name='Raw: y',
            text=[f"{eid}<br>λ={d}<br>Raw={r:.1f}/s" 
                  for eid, d, r in zip(element_ids, depths, raw_rates)],
            hovertemplate='%{text}<extra></extra>'
        ))
        
        # Plot scaled rates (B⁻¹ corrected)
        fig.add_trace(go.Scatter3d(
            x=depths,
            y=element_indices,
            z=scaled_rates,
            mode='markers',
            marker=dict(
                size=8,
                color=scaled_rates,
                colorscale='Plasma',
                cmin=min(scaled_rates) if scaled_rates else 0,
                cmax=max(scaled_rates) if scaled_rates else 100,
                colorbar=dict(title="Scaled Rate", x=1.15),
                symbol='square'
            ),
            name='Scaled: B⁻¹y',
            text=[f"{eid}<br>λ={d}<br>Scaled={s:.1f}/s<br>Raw={r:.1f}/s" 
                  for eid, d, s, r in zip(element_ids, depths, scaled_rates, raw_rates)],
            hovertemplate='%{text}<extra></extra>'
        ))
        
        # Add 3D fitted surfaces if models exist
        if equation_params.get('3d_raw_model') and equation_params.get('3d_scaled_model'):
            depth_range = np.linspace(min(depths), max(depths), 20)
            elem_range = np.linspace(0, max(element_indices) if element_indices else 1, 20)
            depth_grid, elem_grid = np.meshgrid(depth_range, elem_range)
            
            # Raw 3D surface
            alpha_r = equation_params['3d_raw_model']['params']['α']
            beta_r = equation_params['3d_raw_model']['params']['β']
            gamma_r = equation_params['3d_raw_model']['params']['γ']
            z_raw_surface = alpha_r * depth_grid + beta_r * elem_grid + gamma_r
            
            fig.add_trace(go.Surface(
                x=depth_range,
                y=elem_range,
                z=z_raw_surface,
                colorscale='Blues',
                opacity=0.4,
                showscale=False,
                name=f'Raw fit: {alpha_r:.3f}λ + {beta_r:.3f}e + {gamma_r:.3f}'
            ))
            
            # Scaled 3D surface
            alpha_s = equation_params['3d_scaled_model']['params']['α']
            beta_s = equation_params['3d_scaled_model']['params']['β']
            gamma_s = equation_params['3d_scaled_model']['params']['γ']
            z_scaled_surface = alpha_s * depth_grid + beta_s * elem_grid + gamma_s
            
            fig.add_trace(go.Surface(
                x=depth_range,
                y=elem_range,
                z=z_scaled_surface,
                colorscale='Reds',
                opacity=0.4,
                showscale=False,
                name=f'Scaled fit: {alpha_s:.3f}λ + {beta_s:.3f}e + {gamma_s:.3f}'
            ))
        
        # ========== 7. ADD EQUATION PARAMETERS TO ANNOTATION ==========
        metrics_text = "<b>Z-B PHASE CORRECTION: y_scaled = B⁻¹ × y_raw</b><br><br>"
        
        # B matrix info
        metrics_text += "<b>PHASE VARIANCE MATRIX B:</b><br>"
        for i in range(3):
            metrics_text += f"P{i}: "
            for j in range(3):
                metrics_text += f"{B[i,j]:.3f}  "
            metrics_text += "<br>"
        metrics_text += f"det(B) = {np.linalg.det(B):.6f}, cond(B) = {np.linalg.cond(B):.3f}<br><br>"
        
        # Found equation parameters
        metrics_text += "<b>FITTED EQUATION PARAMETERS:</b><br>"
        
        # 1D models (rate vs depth only)
        if equation_params.get('raw_model'):
            rm = equation_params['raw_model']
            metrics_text += f"<b>1. Raw vs Depth:</b><br>"
            metrics_text += f"   {rm['equation']}<br>"
            metrics_text += f"   R² = {rm['r2']:.3f}<br>"
        
        if equation_params.get('scaled_model'):
            sm = equation_params['scaled_model']
            metrics_text += f"<b>2. Scaled vs Depth:</b><br>"
            metrics_text += f"   {sm['equation']}<br>"
            metrics_text += f"   R² = {sm['r2']:.3f}<br>"
            if equation_params.get('raw_model'):
                delta_r2 = sm['r2'] - equation_params['raw_model']['r2']
                metrics_text += f"   ΔR² = {delta_r2:+.3f}<br>"
        
        # 3D models (rate = αλ + βe + γ)
        if equation_params.get('3d_raw_model'):
            rm3d = equation_params['3d_raw_model']
            metrics_text += f"<b>3. Raw 3D Model:</b><br>"
            metrics_text += f"   {rm3d['equation']}<br>"
            metrics_text += f"   R² = {rm3d['r2']:.3f}<br>"
        
        if equation_params.get('3d_scaled_model'):
            sm3d = equation_params['3d_scaled_model']
            metrics_text += f"<b>4. Scaled 3D Model:</b><br>"
            metrics_text += f"   {sm3d['equation']}<br>"
            metrics_text += f"   R² = {sm3d['r2']:.3f}<br>"
            if equation_params.get('3d_raw_model'):
                delta_r2_3d = sm3d['r2'] - equation_params['3d_raw_model']['r2']
                metrics_text += f"   ΔR² = {delta_r2_3d:+.3f}<br>"
        
        # B⁻¹ matrix (simplified)
        metrics_text += "<br><b>B⁻¹ MATRIX (first 2 rows):</b><br>"
        for i in range(min(2, B_inv.shape[0])):
            metrics_text += f"Row {i}: "
            for j in range(min(3, B_inv.shape[1])):
                metrics_text += f"{B_inv[i,j]:.3f}  "
            metrics_text += "<br>"
        
        # Variance analysis
        if raw_rates and scaled_rates:
            var_raw = np.var(raw_rates)
            var_scaled = np.var(scaled_rates)
            var_reduction = ((var_raw - var_scaled) / var_raw * 100) if var_raw > 0 else 0
            
            metrics_text += f"<br><b>VARIANCE REDUCTION:</b><br>"
            metrics_text += f"Var(y) = {var_raw:.3f}<br>"
            metrics_text += f"Var(B⁻¹y) = {var_scaled:.3f}<br>"
            metrics_text += f"Reduction = {var_reduction:.1f}%<br>"
        
        # Summary
        metrics_text += f"<br><b>SUMMARY:</b> {len(scaled_data)} elements, {len(set(depths))} depths"
        
        fig.add_annotation(
            x=0.02, y=0.98, xref="paper", yref="paper",
            text=metrics_text,
            showarrow=False,
            font=dict(size=8, family="Courier New, monospace"),
            bgcolor="white",
            bordercolor="black",
            borderwidth=1,
            borderpad=3,
            align="left"
        )
        
        # ========== 8. FINAL LAYOUT ==========
        fig.update_layout(
            scene=dict(
                xaxis_title='Depth λ',
                yaxis_title='Element Index e',
                zaxis_title='Cycle Rate (1/s)',
                camera=dict(eye=dict(x=1.8, y=1.8, z=1.2)),
                aspectmode='manual',
                aspectratio=dict(x=1, y=0.8, z=0.6)
            ),
            title='Z-B Curved Surface: Phase Variance Correction with Fitted Equations',
            margin=dict(l=0, r=150, t=50, b=0),
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01,
                bgcolor="white",
                bordercolor="black",
                borderwidth=1
            ),
            height=800,
            width=1200
        )
        
        return fig, equation_params  # Return both figure and parameters



    @staticmethod
    def create_waveform_dashboard(observations: List[CompleteTraversalObservation],
                                condition: str,
                                alpha: float,
                                T_ms: float,
                                interaction_timeline: List[Dict] = None):
        """Create complete dashboard with all 3 changes"""
        
        if not observations:
            return go.Figure()
        
        # Extract data
        data = WaveformVisualizer.extract_observations_data(
            observations, alpha, T_ms, interaction_timeline
        )
        
        if not data['element_data']:
            return go.Figure()
        
        # Create 3x2 layout
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                '1. Stacked EEG ε Waveforms',
                '2. τ₁ Distribution by Depth',
                '3. State Correlation Heatmap',
                '4. 3D Cycle Rate with Residuals',
                '5. Phase-Depth Correlation',
                '6. Z-B Curved Surface'
            ),
            specs=[
                [{"type": "scatter"}, {"type": "box"}],
                [{"type": "heatmap"}, {"type": "scatter3d"}],  # Heatmap in (2,1), 3D in (2,2)
                [{"type": "heatmap"}, {"type": "scatter3d"}]   # Phase-depth in (3,1), Z-B in (3,2)
            ],
            vertical_spacing=0.15,
            horizontal_spacing=0.12
        )
        
        # PLOT 1: Stacked EEG (use existing method)
        if data['epsilon_series_list']:
            eeg_fig = GeneralPlotGenerator.create_normalized_eeg_plot(
                data['epsilon_series_list'],
                data['element_info_list']
            )
            for trace in eeg_fig.data:
                fig.add_trace(trace, row=1, col=1)
        
        # PLOT 2: τ₁ Distribution by Depth (need depth_stats)
        depth_stats = WaveformVisualizer._calculate_depth_phase_stats(
            observations, data['phase_boundaries']
        )
        box_fig = WaveformVisualizer._create_depth_box_plot(depth_stats)
        for trace in box_fig.data:
            fig.add_trace(trace, row=1, col=2)
        
        # PLOT 3: State Correlation Heatmap
        corr_fig = GeneralPlotGenerator.create_state_correlation_heatmap(observations)
        for trace in corr_fig.data:
            fig.add_trace(trace, row=2, col=1)
        
        # PLOT 4: 3D Cycle Rate with Residuals (CHANGE 1)
        cycle_3d_fig = WaveformVisualizer._create_3d_cycle_rate_with_residuals(data['element_data'])
        for trace in cycle_3d_fig.data:
            fig.add_trace(trace, row=2, col=2)
        
        # PLOT 5: Phase-Depth Correlation Heatmap (CHANGE 2)
        depths = [e['depth'] for e in data['element_data']]
        phase_depth_fig = WaveformVisualizer._create_phase_depth_correlation_heatmap(observations, depths)
        for trace in phase_depth_fig.data:
            fig.add_trace(trace, row=3, col=1)
        
        # PLOT 6: Z-B Curved Surface (CHANGE 3)
                # PLOT 6: Z-B Curved Surface (CHANGE 3) - FIXED FOR TUPLE RETURN
        zb_result = WaveformVisualizer._create_zb_curved_surface(
            data['element_data'], 
            data['phase_variance_matrix'],
            observations
        )
        
        # Handle tuple return (fig, params) or just fig
        if isinstance(zb_result, tuple):
            zb_fig = zb_result[0]  # Get figure from tuple
        else:
            zb_fig = zb_result  # Already a figure
        
        for trace in zb_fig.data:
            trace.update(scene='scene3')
            fig.add_trace(trace, row=3, col=2)
            
        # Update layout
        fig.update_layout(
            height=1600,
            width=1800,
            title_text=f"COMPLETE ANALYSIS: {condition}",
            showlegend=True,
            title_font_size=16
        )
        
        return fig


class ComprehensiveTraversalExperiment:
    """Framework for complete traversal physics experiments - FIXED"""
    
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.generator = None  # Will be set by terminal interface
        self.observations = []
        self.registry = PropertyRegistry()
        self.results = {}
    

    async def _run_automode_only(self, designer: ExperimentGenerator, experiment_label: str):
        """Run experiment in automode only - no plots, no label prompts"""
        
        console.print(f"[dim]  Starting automode run '{experiment_label}'...[/dim]")
        
        # Set the generator
        self.generator = designer
        
        # Calculate total interaction time
        total_interaction_duration_ms = sum(event.get('time_cost', 0) for event in designer.interaction_timeline)
        
        # Calculate T based on α buffers
        T_ms = designer.baseline_buffer_ms + total_interaction_duration_ms + designer.post_buffer_ms
        
        # Phase 1: Discovery
        console.print("[dim]    Discovering changes...[/dim]")
        
        # Create page and capture BEFORE
        page_factory = self.get_page_factory("user_designed")
        page = await page_factory()
        
        capture_before = DOMCapture(self.registry)
        S_before = await capture_before.capture(page)
        
        # Execute interactions immediately for discovery
        for event in designer.interaction_timeline:
            try:
                coord = event['coord']
                js_code = """
                (coord) => {
                    const selector = '[data-coord="' + JSON.stringify(coord) + '"]';
                    const element = document.querySelector(selector);
                    if (element && element.onclick) {
                        element.click();
                        return true;
                    }
                    return false;
                }
                """
                await page.evaluate(js_code, list(coord))
                await page.wait_for_timeout(event.get('time_cost', 0))
            except Exception:
                pass  # Silently continue in automode
        
        await page.wait_for_timeout(500)
        
        # Capture AFTER and compute diff
        capture_after = DOMCapture(self.registry)
        S_after = await capture_after.capture(page)
        
        diff = compute_diff(S_before, S_after, self.registry)
        await page.close()
        
        # Store actual elements with their access paths
        epsilon_elements = []
        sigma_elements = []
        
        for coord in diff['k3_changed']:
            if coord in S_after:
                epsilon_elements.append((coord, S_after[coord]))
            elif coord in S_before:
                epsilon_elements.append((coord, S_before[coord]))
        
        for coord in diff['k1_added']:
            if coord in S_after:
                sigma_elements.append((coord, S_after[coord]))
        
        console.print(f"[dim]    Found {len(epsilon_elements)} ε, {len(sigma_elements)} σ elements[/dim]")
        
        # Phase 2: Measurements
        console.print(f"[dim]    Running measurements (T={T_ms:.1f}ms)...[/dim]")
        
        observations = []
        for i, (coord, original_elem) in enumerate(epsilon_elements):
            observer = ComprehensiveTraversalObserver(
                self.get_page_factory("user_designed"),
                T_ms,
                designer.alpha,
                generator=designer,
                registry=self.registry
            )
            
            obs = await observer.observe_traversal(
                observation_id=f"ε_{i}",
                element_coord=coord,
                k1_coords=[c for c, _ in sigma_elements],
                interaction_func=None,
                original_element=original_elem
            )
            observations.append(obs)
            
            # Show progress every 5 elements
            if (i + 1) % 5 == 0 or i == len(epsilon_elements) - 1:
                console.print(f"[dim]      Observed {i+1}/{len(epsilon_elements)} ε elements[/dim]")
        
        # Also observe some σ elements
        if sigma_elements:
            for i, (coord, original_elem) in enumerate(sigma_elements[:2]):
                observer = ComprehensiveTraversalObserver(
                    self.get_page_factory("user_designed"),
                    T_ms,
                    designer.alpha,
                    generator=designer,
                    registry=self.registry
                )
                
                obs = await observer.observe_traversal(
                    observation_id=f"σ_{i}",
                    element_coord=coord,
                    k1_coords=[c for c, _ in sigma_elements],
                    interaction_func=None,
                    original_element=original_elem
                )
                observations.append(obs)
        
        # Save raw data WITHOUT asking for label
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = export_raw_experiment_data(
            experiment_label=experiment_label,
            observations=observations,
            condition=f"automode_{timestamp}",
            alpha=1,
            T_ms=T_ms,
            interaction_timeline=designer.interaction_timeline,
            discovered_changes=diff
        )
        
        console.print(f"[dim]    Saved to: {filename}[/dim]")
        
        return {
            'experiment_label': experiment_label,
            'observations_count': len(observations),
            'epsilon_changes': diff['epsilon_changes'],
            'sigma_changes': diff['sigma_changes'],
            'filename': filename
        }


    async def setup(self):
        """Setup Playwright browser"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=['--disable-dev-shm-usage', '--window-position=50,100']  # LEFT SCREEN POSITION
        )
        console.print(f"[cyan]📺 Browser windows will open on LEFT screen (position 50,100)[/cyan]")

    async def cleanup(self):
        """Cleanup resources"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    def get_page_factory(self, pattern_type: str):
        """Create page factory for specific pattern"""
        async def create_page():
            page = await self.browser.new_page()
            html = self.generator.generate_realistic_html(pattern_type)
            await page.set_content(html)
            await page.bring_to_front()
            await page.wait_for_timeout(300)
            return page
        return create_page

    async def run_user_designed_experiment(self, designer: ExperimentGenerator):
        """Run experiment with user-designed interactions and α parameter - FIXED"""
        
        console.print("\n[bold cyan]🚀 STARTING USER-DESIGNED EXPERIMENT[/bold cyan]")
        console.print(f"  • Total interactions: {len(designer.interaction_timeline)}")
        
        # Set the generator
        self.generator = designer
        
        # Calculate total interaction time
        total_interaction_duration_ms = sum(event.get('time_cost', 0) for event in designer.interaction_timeline)
        
        # Calculate T based on α buffers
        T_ms = designer.baseline_buffer_ms + total_interaction_duration_ms + designer.post_buffer_ms
        
        console.print(f"[dim]  Timeline analysis:[/dim]")
        console.print(f"[dim]    • Interactions duration: {total_interaction_duration_ms}ms[/dim]")
        console.print(f"[dim]    • α = {designer.alpha} (buffers: {designer.baseline_buffer_ms}ms + {designer.post_buffer_ms}ms)[/dim]")
        console.print(f"[dim]    • T calculated: {T_ms:.1f}ms = {designer.baseline_buffer_ms}ms + {total_interaction_duration_ms}ms + {designer.post_buffer_ms}ms[/dim]")
        console.print(f"[dim]    • Timeline: [0-{designer.baseline_buffer_ms}ms] baseline → interactions [{total_interaction_duration_ms}ms] → [{designer.post_buffer_ms}ms] post-buffer[/dim]")
        
        # Phase 1: Discovery
        console.print(f"\n[bold cyan]🔍 PHASE 1: Discovering actual changes[/bold cyan]")
        
        # Create page and capture BEFORE
        page_factory = self.get_page_factory("user_designed")
        page = await page_factory()
        
        capture_before = DOMCapture(self.registry)
        S_before = await capture_before.capture(page)
        
        # Execute interactions immediately for discovery
        console.print("[dim]    Executing all user interactions for discovery...[/dim]")
        
        # Execute each interaction directly (not scheduled)
        for event in designer.interaction_timeline:
            try:
                coord = event['coord']
                js_code = """
                (coord) => {
                    const selector = '[data-coord="' + JSON.stringify(coord) + '"]';
                    const element = document.querySelector(selector);
                    if (element && element.onclick) {
                        element.click();
                        return true;
                    }
                    return false;
                }
                """
                await page.evaluate(js_code, list(coord))
                await page.wait_for_timeout(event.get('time_cost', 0))
            except Exception as e:
                console.print(f"[dim]      Could not execute interaction at {coord}: {e}[/dim]")
        
        await page.wait_for_timeout(500)  # Let changes settle
        
        # Capture AFTER and compute diff
        capture_after = DOMCapture(self.registry)
        S_after = await capture_after.capture(page)
        
        diff = compute_diff(S_before, S_after, self.registry)
        await page.close()
        
        console.print(f"[green]  ✓ Discovered: {diff['epsilon_changes']} ε changes, {diff['sigma_changes']} σ changes[/green]")
        console.print(f"[dim]    k3 (ε) elements: {len(diff['k3_changed'])}[/dim]")
        console.print(f"[dim]    k1 (σ) elements: {len(diff['k1_added'])}[/dim]")
        
        # Store actual elements with their access paths
        epsilon_elements = []  # List of (coord, CanonicalElement)
        sigma_elements = []    # List of (coord, CanonicalElement)

        # For ε elements (k3_changed - elements that changed properties)
        for coord in diff['k3_changed']:
            if coord in S_after:
                epsilon_elements.append((coord, S_after[coord]))
                console.print(f"[dim]  ε element {coord}: has access_path='{S_after[coord].access_path}'[/dim]")
            elif coord in S_before:
                epsilon_elements.append((coord, S_before[coord]))
                console.print(f"[dim]  ε element {coord}: has access_path='{S_before[coord].access_path}'[/dim]")

        # For σ elements (k1_added - new elements)
        for coord in diff['k1_added']:
            if coord in S_after:
                sigma_elements.append((coord, S_after[coord]))
                console.print(f"[dim]  σ element {coord}: has access_path='{S_after[coord].access_path}'[/dim]")

        console.print(f"[green]  ✓ Using {len(epsilon_elements)} actual ε elements and {len(sigma_elements)} actual σ elements WITH ACCESS PATHS[/green]")

        # Phase 2: Measurements
        console.print(f"\n[bold cyan]📊 PHASE 2: Running measurements (T={T_ms:.1f}ms)[/bold cyan]")
        console.print(f"[dim]  Observing {len(epsilon_elements[0])} ε elements...[/dim]")
        
        observations = []
        for i, (coord, original_elem) in enumerate(epsilon_elements):
            observer = ComprehensiveTraversalObserver(
                self.get_page_factory("user_designed"),
                T_ms,
                designer.alpha,
                generator=designer,  # Pass the generator for scheduling
                registry=self.registry
            )
            
            obs = await observer.observe_traversal(
                observation_id=f"ε_{i}",
                element_coord=coord,
                k1_coords=[c for c, _ in sigma_elements],  # Just coordinates for k1
                interaction_func=None,
                original_element=original_elem  # NEW: Pass the element with access path
            )
            observations.append(obs)
            console.print(f"[dim]    ✓ Observed ε element {coord} with access path (τ₁={obs.tau1_mean:.3f}ms)[/dim]")
        
        # Also observe some σ elements for τ₂ analysis
        if sigma_elements:
            console.print(f"[dim]  Observing {min(2, len(sigma_elements))} σ elements for τ₂ baseline...[/dim]")
            for i, (coord, original_elem) in enumerate(sigma_elements[:2]):  # Just 2 for baseline
                observer = ComprehensiveTraversalObserver(
                    self.get_page_factory("user_designed"),
                    T_ms,
                    designer.alpha,
                    generator=designer,
                    registry=self.registry
                )
                
                obs = await observer.observe_traversal(
                    observation_id=f"σ_{i}",
                    element_coord=coord,
                    k1_coords=[c for c, _ in sigma_elements],
                    interaction_func=None,
                    original_element=original_elem  # NEW: Pass the element with access path
                )
                observations.append(obs)
                console.print(f"[dim]    ✓ Observed σ element {coord} with access path[/dim]")

        console.print(f"\n[dim]  Generating raw data report...[/dim]")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    
        analyses = analyze_epsilon_waves(observations)
        print_activation_timeline(analyses)

        # Save the analysis to a file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        wave_analysis_filename = f"wave_analysis_{timestamp}.txt"

        with open(wave_analysis_filename, 'w') as f:
            # Temporarily redirect stdout to capture the analysis
            import sys
            from io import StringIO
            
            old_stdout = sys.stdout
            sys.stdout = StringIO()
            
            print_activation_timeline(analyses)
            
            output = sys.stdout.getvalue()
            sys.stdout = old_stdout
            
            f.write(output)



        console.print(f"[green]✓ Wave analysis saved to: {wave_analysis_filename}[/green]")

        experiment_label = input("\n💾 Save experiment as (enter label): ").strip() or f"auto_{timestamp}"
        export_raw_experiment_data(
            experiment_label=experiment_label,
            observations=observations,
            condition=f"user_designed_{timestamp}",
            alpha=1,
            T_ms=T_ms,
            interaction_timeline=designer.interaction_timeline,
            discovered_changes=diff
        )
        

        # Then continue with Phase 3 Analysis as normal
        console.print(f"\n[bold cyan]📈 PHASE 3: Analysis[/bold cyan]")

        
        analyzer = UniversalTraversalAnalyzer()
        tau1_analysis = analyzer.compute_tau1_covariance(observations)
        #tau2_analysis = analyzer.compute_tau2_covariance(observations)
        #epsilon_sigma_analysis = analyzer.compute_epsilon_sigma_correlation(observations)
        cost_analysis = analyzer.analyze_cost_decomposition(observations)
        
        # Generate visualization
        console.print("[dim]  Generating visualization...[/dim]")
        visualizer = TraversalPhysicsVisualizer()
        fig = visualizer.create_comprehensive_dashboard(
            observations=observations,
            condition=f"user_designed_{timestamp}",  # Pass timestamp for context
            epsilon_wave_analyses=analyses  # Pass the wave analyses you computed
        )
        
        

        # Save and open results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_filename = f"traversal_physics_user_designed_{timestamp}.html"
        fig.write_html(html_filename)
        
        # Also generate waveform visualization
        waveform_viz = WaveformVisualizer()
        fig2 = waveform_viz.create_waveform_dashboard(
            observations=observations,
            condition=f"user_designed_{timestamp}",
            alpha=1,
            T_ms=T_ms,interaction_timeline=designer.interaction_timeline
        )
        
        waveform_filename = f"waveforms_user_designed_{timestamp}.html"
        fig2.write_html(waveform_filename)
        
        console.print(f"[green]✅ Experiment complete![/green]")

        
        console.print(f"[dim]  Results saved to: {html_filename}[/dim]")
        console.print(f"[dim]  Waveforms saved to: {waveform_filename}[/dim]")
        console.print(f"[dim]  Total observations: {len(observations)}[/dim]")
        
        # AUTO-OPEN THE PLOTS
        console.print("\n[bold yellow]📊 AUTO-OPENING PLOTS[/bold yellow]")
        import webbrowser
        import os
        
        # Open the main dashboard
        try:
            webbrowser.open(f'file://{os.path.abspath(html_filename)}')
            console.print(f"[green]  ✓ Opened main dashboard[/green]")
        except Exception as e:
            console.print(f"[yellow]  ⚠ Could not open main dashboard: {e}[/yellow]")
        
        # Open the waveform visualization
        try:
            webbrowser.open(f'file://{os.path.abspath(waveform_filename)}')
            console.print(f"[green]  ✓ Opened waveform visualization[/green]")
        except Exception as e:
            console.print(f"[yellow]  ⚠ Could not open waveform visualization: {e}[/yellow]")
        
        console.print(f"\n[bold]📋 Quick Summary:[/bold]")
        console.print(f"  • Total ε changes: {diff['epsilon_changes']}")
        console.print(f"  • Total σ changes: {diff['sigma_changes']}")
        if 'z_estimate_from_tau1' in tau1_analysis:
            console.print(f"  • z constant: {tau1_analysis['z_estimate_from_tau1']:.3f} ± {tau1_analysis.get('z_std_from_tau1', 0):.3f} ms/λ")


        return {
            'condition': 'user_designed',
            'alpha': designer.alpha,
            'T_ms': T_ms,
            'timestamp': timestamp,
            'discovered_changes': diff,
            'observation_counts': {
                'epsilon': len(epsilon_elements[0]),
                'sigma': min(2, len(sigma_elements[0])),
                'total': len(observations)
            },
            'analysis': {
                'tau1': tau1_analysis,
                'tau2': tau2_analysis,
                'epsilon_sigma': epsilon_sigma_analysis,
                'cost': cost_analysis
            },
            'html_file': html_filename,
            'waveform_file': waveform_filename
        }

# ============================================================================
# SIMPLE: FIND LATEST AND PLOT
# ============================================================================

def find_latest_experiment_file():
    """Find the most recent experiment JSON file"""
    import glob
    import os
    
    # Look for experiment files
    files = glob.glob("experiments_*.json")
    if not files:
        console.print("[yellow]⚠ No experiment files found[/yellow]")
        return None
    
    # Get the latest by modification time
    latest = max(files, key=os.path.getmtime)
    return latest


# ============================================================================
# ENHANCED QUICK PLOT WITH DELETION
# ============================================================================
# ============================================================================
# ENHANCED QUICK PLOT WITH AGGREGATE FUNCTIONALITY
# ============================================================================

async def quick_plot_latest():
    """Find and plot experiment data with interactive selection, deletion, AND AGGREGATE plotting"""
    import webbrowser
    import os
    import json
    import glob
    from datetime import datetime
    from rich.table import Table
    
    # Find all experiment files
    json_files = glob.glob("experiments_*.json")
    plot_files = glob.glob("*.html") + glob.glob("lambda_sweep_*.html") + glob.glob("*.txt")
    
    if not json_files:
        console.print("[yellow]⚠ No experiment files found[/yellow]")
        return
    
    # Sort by modification time (newest first)
    json_files.sort(key=os.path.getmtime, reverse=True)
    
    while True:
        console.clear()
        console.print(f"\n[bold cyan]📊 FILE MANAGEMENT & AGGREGATE PLOTTING[/bold cyan]")
        console.print(f"{'─'*80}")
        
        # Display experiment files
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("#", style="dim", width=4)
        table.add_column("Filename", style="cyan", width=30)
        table.add_column("Type", width=10)
        table.add_column("Size", justify="right", width=12)
        table.add_column("Modified", width=20)
        
        all_files = json_files + plot_files
        for i, filename in enumerate(all_files[:15]):  # Show first 15
            try:
                file_type = "Data" if filename.endswith('.json') else "Plot"
                size = os.path.getsize(filename)
                mtime = datetime.fromtimestamp(os.path.getmtime(filename))
                modified_str = mtime.strftime("%m/%d %H:%M")
                
                # Color code by type
                display_name = os.path.basename(filename)
                if file_type == "Data":
                    display_name = f"[green]{display_name}[/green]"
                else:
                    display_name = f"[yellow]{display_name}[/yellow]"
                
                table.add_row(
                    str(i+1),
                    display_name,
                    file_type,
                    f"{size:,}",
                    modified_str
                )
                
            except Exception as e:
                table.add_row(
                    str(i+1),
                    f"[red]{os.path.basename(filename)[:30]}[/red]",
                    "Error",
                    "",
                    ""
                )
        
        console.print(table)
        
        if len(all_files) > 15:
            console.print(f"[dim]  ... and {len(all_files)-15} more files[/dim]")
        
        console.print(f"\n[bold]Individual Plotting:[/bold]")
        console.print("  [dim]#[/dim] - Select file number to plot")
        console.print("  [dim]p[/dim] - Plot all experiments (batch)")
        
        console.print(f"\n[bold]Aggregate Plotting:[/bold]")
        console.print("  [dim]a #,#,#[/dim] - Aggregate plot specific files (e.g., 'a 1,3,5')")
        console.print("  [dim]aa[/dim] - Aggregate plot ALL experiment files")
        console.print("  [dim]ac[/dim] - Aggregate plot by condition (group similar experiments)")
        
        console.print(f"\n[bold]File Management:[/bold]")
        console.print("  [dim]d #[/dim] - Delete file (e.g., 'd 3')")
        console.print("  [dim]da[/dim] - Delete ALL plot files (.html, .txt)")
        console.print("  [dim]dd[/dim] - Delete ALL data files (.json)")
        console.print("  [dim]dc[/dim] - Clear old files (keep latest 5)")
        console.print("  [dim]q[/dim] - Back to main menu")
        
        selection = input("\nEnter command: ").strip().lower()
        
        if selection == 'q':
            break
        
        elif selection.startswith('a ') and len(selection) > 2:
            # AGGREGATE PLOT specific files
            try:
                # Parse comma-separated file numbers
                file_nums = [int(num.strip()) for num in selection[2:].split(',')]
                selected_files = []
                
                for num in file_nums:
                    if 1 <= num <= len(json_files):
                        selected_files.append(json_files[num-1])
                
                if selected_files:
                    console.print(f"[dim]Aggregate plotting {len(selected_files)} experiments...[/dim]")
                    await _plot_aggregate_experiments(selected_files)
                else:
                    console.print("[red]❌ No valid files selected[/red]")
                
                input("\nPress Enter to continue...")
                
            except ValueError:
                console.print("[red]❌ Invalid format. Use 'a 1,3,5'[/red]")
                input("\nPress Enter to continue...")
        
        elif selection == 'aa':
            # Aggregate plot ALL experiments
            if json_files:
                console.print(f"[dim]Aggregate plotting ALL {len(json_files)} experiments...[/dim]")
                await _plot_aggregate_experiments(json_files)
                input("\nPress Enter to continue...")
            else:
                console.print("[yellow]⚠ No experiment files found[/yellow]")
                input("\nPress Enter to continue...")
        
        elif selection == 'ac':
            # Aggregate plot by condition (grouping)
            await _plot_by_condition(json_files)
            input("\nPress Enter to continue...")
        
        # KEEP ALL EXISTING FUNCTIONALITY (da, dd, dc, p, d #, #)
        elif selection == 'da':
            # Delete all plot files (existing)
            confirm = input("Delete ALL plot files (.html, .txt)? (y/n): ").strip().lower()
            if confirm == 'y':
                deleted = 0
                for pattern in ["*.html", "*.txt", "lambda_sweep_*.html", "variance_analysis_*.html"]:
                    for file in glob.glob(pattern):
                        try:
                            os.remove(file)
                            console.print(f"[dim]  Deleted: {os.path.basename(file)}[/dim]")
                            deleted += 1
                        except:
                            pass
                console.print(f"[green]✓ Deleted {deleted} plot files[/green]")
                input("\nPress Enter to continue...")
        
        elif selection == 'dd':
            # Delete all data files (existing)
            confirm = input("Delete ALL experiment data files (.json)? (y/n): ").strip().lower()
            if confirm == 'y':
                deleted = 0
                for file in glob.glob("experiments_*.json"):
                    try:
                        os.remove(file)
                        console.print(f"[dim]  Deleted: {os.path.basename(file)}[/dim]")
                        deleted += 1
                    except:
                        pass
                console.print(f"[green]✓ Deleted {deleted} data files[/green]")
                input("\nPress Enter to continue...")
        
        elif selection == 'dc':
            # Keep only latest 5 of each type (existing)
            console.print("[dim]Keeping latest 5 files of each type...[/dim]")
            
            # Keep latest 5 JSON files
            json_files = sorted(glob.glob("experiments_*.json"), 
                              key=os.path.getmtime, reverse=True)
            for old_file in json_files[5:]:
                try:
                    os.remove(old_file)
                    console.print(f"[dim]  Deleted old: {os.path.basename(old_file)}[/dim]")
                except:
                    pass
            
            # Keep latest 5 HTML files
            html_files = sorted(glob.glob("*.html"), 
                              key=os.path.getmtime, reverse=True)
            for old_file in html_files[5:]:
                try:
                    os.remove(old_file)
                    console.print(f"[dim]  Deleted old: {os.path.basename(old_file)}[/dim]")
                except:
                    pass
            
            console.print("[green]✓ Kept latest 5 files of each type[/green]")
            input("\nPress Enter to continue...")
        
        elif selection == 'p':
            # Batch plot all experiments (existing)
            console.print("[dim]Batch plotting all experiments...[/dim]")
            for i, json_file in enumerate(json_files):
                try:
                    console.print(f"[dim]  [{i+1}/{len(json_files)}] Plotting {os.path.basename(json_file)}...[/dim]")
                    await _plot_experiment_file(json_file)
                except Exception as e:
                    console.print(f"[red]  Error plotting {json_file}: {e}[/red]")
            console.print("[green]✓ Batch plotting complete[/green]")
            input("\nPress Enter to continue...")
        
        elif selection.startswith('d ') and len(selection) > 2:
            # Delete specific file (existing)
            try:
                file_num = int(selection[2:]) - 1
                if 0 <= file_num < len(all_files):
                    file_to_delete = all_files[file_num]
                    confirm = input(f"Delete '{os.path.basename(file_to_delete)}'? (y/n): ").strip().lower()
                    if confirm == 'y':
                        os.remove(file_to_delete)
                        console.print(f"[green]✓ Deleted: {os.path.basename(file_to_delete)}[/green]")
                        
                        # Remove from lists
                        if file_to_delete in json_files:
                            json_files.remove(file_to_delete)
                        if file_to_delete in plot_files:
                            plot_files.remove(file_to_delete)
                            
                        input("\nPress Enter to continue...")
                else:
                    console.print("[red]❌ Invalid file number[/red]")
                    input("\nPress Enter to continue...")
            except ValueError:
                console.print("[red]❌ Invalid format. Use 'd 3' to delete file #3[/red]")
                input("\nPress Enter to continue...")
        
        elif selection.isdigit():
            # Plot specific file (existing)
            try:
                file_num = int(selection) - 1
                if 0 <= file_num < len(json_files):
                    selected_file = json_files[file_num]
                    await _plot_experiment_file(selected_file)
                    input("\nPress Enter to continue...")
                else:
                    console.print("[red]❌ Invalid file number[/red]")
                    input("\nPress Enter to continue...")
            except ValueError:
                console.print("[red]❌ Please enter a valid number[/red]")
                input("\nPress Enter to continue...")
        
        else:
            console.print("[red]❌ Invalid command[/red]")
            input("\nPress Enter to continue...")


# ============================================================================
# NEW: AGGREGATE PLOTTING FUNCTIONS
# ============================================================================

async def _plot_aggregate_experiments(json_file_paths):
    """Load and plot multiple experiments together in aggregate"""
    import json
    import os
    from datetime import datetime
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    
    console.print(f"\n[dim]Loading {len(json_file_paths)} experiments for aggregate analysis...[/dim]")
    
    all_experiments = []
    all_observations = []
    
    # Load all experiments
    for file_path in json_file_paths:
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Convert observations
            observations = []
            for obs_data in data.get('observations', []):
                obs = CompleteTraversalObservation(
                    observation_id=obs_data['observation_id'],
                    element_coord=tuple(obs_data['element_coord']),
                    element_depth=obs_data['element_depth'],
                    timestamps=obs_data.get('timestamps', []),
                    tau1_raw=obs_data.get('tau1_raw', []),
                    tau2_raw=obs_data.get('tau2_raw', []),
                    epsilon_changes=obs_data.get('epsilon_changes', []),
                    sigma_changes=obs_data.get('sigma_changes', []),
                    epsilon_cumulative=obs_data.get('epsilon_cumulative', []),
                    sigma_cumulative=obs_data.get('sigma_cumulative', []),
                    discovered_coords=[tuple(c) for c in obs_data.get('discovered_coords', [])],
                    discovery_times=obs_data.get('discovery_times', []),
                    discovery_depths=obs_data.get('discovery_depths', []),
                    depth_groups=obs_data.get('depth_groups', {}),
                    undiscovered_counts=obs_data.get('undiscovered_counts', []),
                    tau1_mean=obs_data.get('tau1_mean', 0.0)
                )
                
                if 'tau2_by_sigma' in obs_data:
                    obs.tau2_by_sigma = {int(k): v for k, v in obs_data['tau2_by_sigma'].items()}
                
                observations.append(obs)
            
            metadata = data.get('metadata', {})
            exp_info = {
                'filename': os.path.basename(file_path),
                'label': metadata.get('experiment_label', 'Unknown'),
                'condition': metadata.get('condition', 'Unknown'),
                'observations': observations,
                'observation_count': len(observations),
                'alpha': metadata.get('alpha', 1.0),
                'T_ms': metadata.get('T_ms', 2000.0),
                'epsilon_changes': metadata.get('epsilon_changes', 0),
                'sigma_changes': metadata.get('sigma_changes', 0)
            }
            
            all_experiments.append(exp_info)
            all_observations.extend(observations)
            
            console.print(f"[dim]  ✓ Loaded: {exp_info['label']} ({len(observations)} obs)[/dim]")
            
        except Exception as e:
            console.print(f"[red]  ✗ Error loading {file_path}: {e}[/red]")
    
    if not all_experiments:
        console.print("[red]❌ No experiments loaded successfully[/red]")
        return
    
    console.print(f"\n[dim]Generating aggregate visualizations...[/dim]")
    
    # Create aggregate dashboard
    fig = _create_aggregate_dashboard(all_experiments, all_observations)
    
    # Save the aggregate plot
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    exp_names = '_'.join([exp['label'].replace(' ', '_')[:10] for exp in all_experiments[:3]])
    if len(all_experiments) > 3:
        exp_names += f"_plus{len(all_experiments)-3}"
    
    html_filename = f"aggregate_{exp_names}_{timestamp}.html"
    fig.write_html(html_filename)
    
    console.print(f"[green]✓ Aggregate plot saved to: {html_filename}[/green]")
    
    # Also generate comparative waveform dashboard
    fig2 = _create_comparative_waveform_dashboard(all_experiments)
    waveform_filename = f"comparative_waveforms_{exp_names}_{timestamp}.html"
    fig2.write_html(waveform_filename)
    
    console.print(f"[green]✓ Comparative waveforms saved to: {waveform_filename}[/green]")
    
    # Auto-open
    import webbrowser
    try:
        webbrowser.open(f'file://{os.path.abspath(html_filename)}')
        console.print(f"[dim]  Opened aggregate dashboard[/dim]")
    except:
        console.print(f"[yellow]  Could not auto-open plot[/yellow]")
    
    return html_filename


def _create_aggregate_dashboard(experiments, all_observations):
    """Create dashboard comparing multiple experiments"""
    
    # Create 3x3 layout for comprehensive comparison
    fig = make_subplots(
        rows=3, cols=3,
        subplot_titles=(
            '1. τ₁ Means Comparison',
            '2. τ₁ Variance Comparison', 
            '3. Observations Count',
            '4. ε Changes Comparison',
            '5. σ Changes Comparison',
            '6. Depth Distribution',
            '7. Cycle Rate Comparison',
            '8. τ₁ by Depth (All)',
            '9. Experiment Summary'
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )
    
    # 1. τ₁ Means Comparison (box plot)
    tau1_means_by_exp = []
    exp_labels = []
    exp_colors = []
    
    for i, exp in enumerate(experiments):
        tau1_means = []
        for obs in exp['observations']:
            if obs.tau1_raw:
                tau1_means.append(np.mean(obs.tau1_raw))
        
        if tau1_means:
            tau1_means_by_exp.append(tau1_means)
            exp_labels.append(f"{exp['label']}\n({len(tau1_means)} obs)")
            exp_colors.append(f"hsl({i * 360/len(experiments)}, 70%, 50%)")
    
    # Create box plot
    for i, (means, label, color) in enumerate(zip(tau1_means_by_exp, exp_labels, exp_colors)):
        fig.add_trace(go.Box(
            y=means,
            name=label,
            marker_color=color,
            boxpoints='outliers',
            jitter=0.3,
            pointpos=-1.8
        ), row=1, col=1)
    
    # 2. τ₁ Variance Comparison
    tau1_vars_by_exp = []
    for exp in experiments:
        tau1_vars = []
        for obs in exp['observations']:
            if obs.tau1_raw and len(obs.tau1_raw) > 1:
                tau1_vars.append(np.var(obs.tau1_raw))
        
        if tau1_vars:
            tau1_vars_by_exp.append(tau1_vars)
    
    for i, (vars_list, label, color) in enumerate(zip(tau1_vars_by_exp, exp_labels, exp_colors)):
        fig.add_trace(go.Box(
            y=vars_list,
            name=label,
            marker_color=color,
            boxpoints='outliers',
            showlegend=False
        ), row=1, col=2)
    
    # 3. Observations Count
    obs_counts = [exp['observation_count'] for exp in experiments]
    exp_labels_short = [exp['label'][:15] for exp in experiments]
    
    fig.add_trace(go.Bar(
        x=exp_labels_short,
        y=obs_counts,
        marker_color=exp_colors,
        text=obs_counts,
        textposition='auto',
    ), row=1, col=3)
    
    # 4. ε Changes Comparison
    epsilon_changes = [exp['epsilon_changes'] for exp in experiments]
    fig.add_trace(go.Bar(
        x=exp_labels_short,
        y=epsilon_changes,
        marker_color='rgba(255, 100, 100, 0.7)',
        name='ε Changes'
    ), row=2, col=1)
    
    # 5. σ Changes Comparison  
    sigma_changes = [exp['sigma_changes'] for exp in experiments]
    fig.add_trace(go.Bar(
        x=exp_labels_short,
        y=sigma_changes,
        marker_color='rgba(100, 100, 255, 0.7)',
        name='σ Changes'
    ), row=2, col=2)
    
    # 6. Depth Distribution
    depth_counts_by_exp = []
    for exp in experiments:
        depth_counts = {}
        for obs in exp['observations']:
            depth = obs.element_depth
            depth_counts[depth] = depth_counts.get(depth, 0) + 1
        
        # Convert to list for heatmap
        depths = sorted(depth_counts.keys())
        counts = [depth_counts.get(d, 0) for d in depths]
        depth_counts_by_exp.append(counts)
    
    if depth_counts_by_exp:
        # Create heatmap of depth distributions
        fig.add_trace(go.Heatmap(
            z=depth_counts_by_exp,
            x=depths if 'depths' in locals() else list(range(len(depth_counts_by_exp[0]))),
            y=exp_labels_short,
            colorscale='Viridis',
            showscale=True
        ), row=2, col=3)
    
    # 7. Cycle Rate Comparison
    cycle_rates_by_exp = []
    for exp in experiments:
        cycle_rates = []
        for obs in exp['observations']:
            if obs.tau1_raw:
                tau1_mean = np.mean(obs.tau1_raw)
                if tau1_mean > 0:
                    cycle_rates.append(1000 / tau1_mean)
        
        if cycle_rates:
            cycle_rates_by_exp.append(cycle_rates)
    
    for i, (rates, label, color) in enumerate(zip(cycle_rates_by_exp, exp_labels, exp_colors)):
        fig.add_trace(go.Box(
            y=rates,
            name=label,
            marker_color=color,
            boxpoints='outliers',
            showlegend=False
        ), row=3, col=1)
    
    # 8. τ₁ by Depth (All experiments combined)
    depth_tau1_data = {}
    for obs in all_observations:
        if obs.tau1_raw:
            depth = obs.element_depth
            tau1_mean = np.mean(obs.tau1_raw)
            if depth not in depth_tau1_data:
                depth_tau1_data[depth] = []
            depth_tau1_data[depth].append(tau1_mean)
    
    depths = sorted(depth_tau1_data.keys())
    tau1_means = [np.mean(depth_tau1_data[d]) for d in depths]
    tau1_stds = [np.std(depth_tau1_data[d]) if len(depth_tau1_data[d]) > 1 else 0 for d in depths]
    
    fig.add_trace(go.Scatter(
        x=depths,
        y=tau1_means,
        mode='lines+markers',
        error_y=dict(type='data', array=tau1_stds, visible=True),
        marker=dict(size=8, color='blue'),
        line=dict(color='blue', width=2),
        name='τ₁ vs Depth'
    ), row=3, col=2)
    
    # 9. Experiment Summary Table
    summary_text = "<b>EXPERIMENT COMPARISON SUMMARY</b><br><br>"
    for i, exp in enumerate(experiments):
        summary_text += f"<b>{i+1}. {exp['label']}</b><br>"
        summary_text += f"  Obs: {exp['observation_count']}<br>"
        summary_text += f"  ε: {exp['epsilon_changes']}<br>"
        summary_text += f"  σ: {exp['sigma_changes']}<br>"
        summary_text += f"  α: {exp['alpha']}<br>"
        summary_text += f"  T: {exp['T_ms']}ms<br><br>"
    
    fig.add_trace(go.Scatter(
        x=[0], y=[0],
        mode='text',
        text=[summary_text],
        textposition="middle center",
        showlegend=False,
        hoverinfo='skip'
    ), row=3, col=3)
    
    # Update layout
    fig.update_layout(
        height=1400,
        width=1800,
        title_text=f"AGGREGATE ANALYSIS: {len(experiments)} Experiments",
        showlegend=True,
        boxmode='group'
    )
    
    # Hide axes for summary
    fig.update_xaxes(showticklabels=False, showgrid=False, row=3, col=3)
    fig.update_yaxes(showticklabels=False, showgrid=False, row=3, col=3)
    
    return fig


def _create_comparative_waveform_dashboard(experiments):
    """Create comparative waveform dashboard across experiments"""
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            '1. ε Waveform Comparison',
            '2. σ Waveform Comparison',
            '3. Cumulative ε Comparison',
            '4. Cumulative σ Comparison'
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )
    
    # Colors for different experiments
    colors = ['blue', 'red', 'green', 'purple', 'orange', 'brown']
    
    # 1. ε Waveform Comparison
    for exp_idx, exp in enumerate(experiments[:6]):  # Limit to 6 experiments for clarity
        color = colors[exp_idx % len(colors)]
        
        # Get average ε waveform for this experiment
        all_epsilon_series = []
        for obs in exp['observations'][:10]:  # Limit to 10 observations per experiment
            if obs.epsilon_changes:
                all_epsilon_series.append(obs.epsilon_changes)
        
        if all_epsilon_series:
            # Find max length
            max_len = max(len(s) for s in all_epsilon_series)
            
            # Pad and average
            padded_series = []
            for series in all_epsilon_series:
                if len(series) < max_len:
                    padded = list(series) + [0] * (max_len - len(series))
                else:
                    padded = series[:max_len]
                padded_series.append(padded)
            
            avg_epsilon = np.mean(padded_series, axis=0)
            
            fig.add_trace(go.Scatter(
                x=list(range(len(avg_epsilon))),
                y=avg_epsilon,
                mode='lines',
                line=dict(color=color, width=2),
                name=f"{exp['label'][:15]}",
                showlegend=True
            ), row=1, col=1)
    
    # 2. σ Waveform Comparison
    for exp_idx, exp in enumerate(experiments[:6]):
        color = colors[exp_idx % len(colors)]
        
        all_sigma_series = []
        for obs in exp['observations'][:10]:
            if obs.sigma_changes:
                all_sigma_series.append(obs.sigma_changes)
        
        if all_sigma_series:
            max_len = max(len(s) for s in all_sigma_series)
            padded_series = []
            for series in all_sigma_series:
                if len(series) < max_len:
                    padded = list(series) + [0] * (max_len - len(series))
                else:
                    padded = series[:max_len]
                padded_series.append(padded)
            
            avg_sigma = np.mean(padded_series, axis=0)
            
            fig.add_trace(go.Scatter(
                x=list(range(len(avg_sigma))),
                y=avg_sigma,
                mode='lines',
                line=dict(color=color, width=2, dash='dash'),
                name=f"{exp['label'][:15]}",
                showlegend=False
            ), row=1, col=2)
    
    # 3. Cumulative ε Comparison
    for exp_idx, exp in enumerate(experiments[:6]):
        color = colors[exp_idx % len(colors)]
        
        all_cumulative_epsilon = []
        for obs in exp['observations'][:10]:
            if obs.epsilon_cumulative:
                all_cumulative_epsilon.append(obs.epsilon_cumulative)
        
        if all_cumulative_epsilon:
            max_len = max(len(s) for s in all_cumulative_epsilon)
            padded_series = []
            for series in all_cumulative_epsilon:
                if len(series) < max_len:
                    padded = list(series) + [series[-1] if series else 0] * (max_len - len(series))
                else:
                    padded = series[:max_len]
                padded_series.append(padded)
            
            avg_cum_epsilon = np.mean(padded_series, axis=0)
            
            fig.add_trace(go.Scatter(
                x=list(range(len(avg_cum_epsilon))),
                y=avg_cum_epsilon,
                mode='lines',
                line=dict(color=color, width=2),
                name=f"{exp['label'][:15]}",
                showlegend=False
            ), row=2, col=1)
    
    # 4. Cumulative σ Comparison
    for exp_idx, exp in enumerate(experiments[:6]):
        color = colors[exp_idx % len(colors)]
        
        all_cumulative_sigma = []
        for obs in exp['observations'][:10]:
            if obs.sigma_cumulative:
                all_cumulative_sigma.append(obs.sigma_cumulative)
        
        if all_cumulative_sigma:
            max_len = max(len(s) for s in all_cumulative_sigma)
            padded_series = []
            for series in all_cumulative_sigma:
                if len(series) < max_len:
                    padded = list(series) + [series[-1] if series else 0] * (max_len - len(series))
                else:
                    padded = series[:max_len]
                padded_series.append(padded)
            
            avg_cum_sigma = np.mean(padded_series, axis=0)
            
            fig.add_trace(go.Scatter(
                x=list(range(len(avg_cum_sigma))),
                y=avg_cum_sigma,
                mode='lines',
                line=dict(color=color, width=2, dash='dash'),
                name=f"{exp['label'][:15]}",
                showlegend=False
            ), row=2, col=2)
    
    fig.update_layout(
        height=800,
        width=1200,
        title_text=f"COMPARATIVE WAVEFORMS: {len(experiments)} Experiments",
        showlegend=True
    )
    
    return fig


async def _plot_by_condition(json_files):
    """Group and plot experiments by condition"""
    import json
    import os
    
    # Group experiments by condition
    experiments_by_condition = {}
    
    for file_path in json_files:
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            metadata = data.get('metadata', {})
            condition = metadata.get('condition', 'Unknown')
            
            if condition not in experiments_by_condition:
                experiments_by_condition[condition] = []
            
            experiments_by_condition[condition].append(file_path)
            
        except Exception as e:
            console.print(f"[red]❌ Error reading {file_path}: {e}[/red]")
    
    if not experiments_by_condition:
        console.print("[yellow]⚠ No experiments found by condition[/yellow]")
        return
    
    console.print(f"\n[dim]Found {len(experiments_by_condition)} conditions:[/dim]")
    for condition, files in experiments_by_condition.items():
        console.print(f"  [dim]{condition}: {len(files)} experiments[/dim]")
    
    # Plot each condition group
    for condition, files in experiments_by_condition.items():
        if len(files) > 1:
            console.print(f"\n[dim]Plotting condition '{condition}' ({len(files)} experiments)...[/dim]")
            await _plot_aggregate_experiments(files)
        else:
            console.print(f"[dim]Condition '{condition}' has only 1 experiment, plotting individually...[/dim]")
            await _plot_experiment_file(files[0])
            

# ============================================================================
# NEW: PLOT EXPERIMENT FILE FUNCTION
# ============================================================================

async def _plot_experiment_file(json_file_path):
    """Load and plot an experiment from JSON file"""
    import json
    import os
    from datetime import datetime
    
    console.print(f"\n[dim]Loading {os.path.basename(json_file_path)}...[/dim]")
    
    try:
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        # Extract metadata
        metadata = data.get('metadata', {})
        observations_data = data.get('observations', [])
        interaction_timeline = data.get('interaction_timeline', [])
        
        # Convert observations data back to CompleteTraversalObservation objects
        observations = []
        for obs_data in observations_data:
            obs = CompleteTraversalObservation(
                observation_id=obs_data['observation_id'],
                element_coord=tuple(obs_data['element_coord']),
                element_depth=obs_data['element_depth'],
                timestamps=obs_data.get('timestamps', []),
                tau1_raw=obs_data.get('tau1_raw', []),
                tau2_raw=obs_data.get('tau2_raw', []),
                epsilon_changes=obs_data.get('epsilon_changes', []),
                sigma_changes=obs_data.get('sigma_changes', []),
                epsilon_cumulative=obs_data.get('epsilon_cumulative', []),
                sigma_cumulative=obs_data.get('sigma_cumulative', []),
                discovered_coords=[tuple(c) for c in obs_data.get('discovered_coords', [])],
                discovery_times=obs_data.get('discovery_times', []),
                discovery_depths=obs_data.get('discovery_depths', []),
                depth_groups=obs_data.get('depth_groups', {}),
                undiscovered_counts=obs_data.get('undiscovered_counts', []),
                tau1_mean=obs_data.get('tau1_mean', 0.0)
            )
            
            # Handle tau2_by_sigma
            if 'tau2_by_sigma' in obs_data:
                obs.tau2_by_sigma = {int(k): v for k, v in obs_data['tau2_by_sigma'].items()}
            
            observations.append(obs)
        
        # Generate visualizations
        console.print(f"[dim]Generating visualizations...[/dim]")
        
        # Generate main dashboard
        visualizer = TraversalPhysicsVisualizer()
        fig1 = visualizer.create_comprehensive_dashboard(
            observations=observations,
            condition=metadata.get('condition', 'loaded_experiment')
        )
        
        # Generate waveform dashboard
        waveform_viz = WaveformVisualizer()
        fig2 = waveform_viz.create_waveform_dashboard(
            observations=observations,
            condition=metadata.get('condition', 'loaded_experiment'),
            alpha=metadata.get('alpha', 1.0),
            T_ms=metadata.get('T_ms', 2000.0),
            interaction_timeline=interaction_timeline
        )
        
        # Save files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = os.path.splitext(os.path.basename(json_file_path))[0]
        
        html_filename = f"{base_name}_dashboard_{timestamp}.html"
        waveform_filename = f"{base_name}_waveforms_{timestamp}.html"
        
        fig1.write_html(html_filename)
        fig2.write_html(waveform_filename)
        
        console.print(f"[green]✓ Saved to: {html_filename}[/green]")
        console.print(f"[green]✓ Saved to: {waveform_filename}[/green]")
        
        # Auto-open
        import webbrowser
        try:
            webbrowser.open(f'file://{os.path.abspath(html_filename)}')
            console.print(f"[dim]  Opened main dashboard[/dim]")
        except:
            console.print(f"[yellow]  Could not auto-open plot[/yellow]")
        
        return {
            'filename': json_file_path,
            'observations': len(observations),
            'html_file': html_filename,
            'waveform_file': waveform_filename
        }
        
    except Exception as e:
        console.print(f"[red]❌ Error loading {json_file_path}: {e}[/red]")
        import traceback
        traceback.print_exc()
        return None

async def terminal_interface():
    """Main terminal interface for user-controlled experiments"""
    
    console.print(f"\n{'*'*80}")
    console.print("[bold magenta]🔬 BITFLIP UNIVERSAL CLOCK - EXPERIMENTAL DESIGNER[/bold magenta]")
    console.print(f"{'*'*80}")
    
    console.print("\n[bold cyan]Interactive Test Page Builder[/bold cyan]")
    console.print("Build your own DOM structure and interaction timeline")
    console.print(f"{'─'*80}")
    
    # Create experiment
    experiment = ComprehensiveTraversalExperiment()
    await experiment.setup()
    
    designer = ExperimentGenerator()
    
    try:
        while True:
            console.print("\n[bold yellow]MAIN MENU[/bold yellow]")
            console.print("  [dim]a[/dim] - Add simple click (ε changes)")
            console.print("  [dim]b[/dim] - Add coupled coordinate generation (σ changes)")
            console.print("  [dim]c[/dim] - Add coupled bitflips")
            console.print("  [dim]d[/dim] - Add coupled coordinate removal")
            console.print("  [dim]e[/dim] - Add traversal pad")
            console.print("  [dim]f[/dim] - Shuffle placements")
            console.print("  [dim]r[/dim] - Add random elements")
            console.print("  [dim]g[/dim] - Generate timeline")
            console.print("  [dim]x[/dim] - Run experiment")
            console.print("  [dim]v[/dim] - View current design")
            console.print("  [dim]p[/dim] - QUICK PLOT latest experiment")  # NEW OPTION
            console.print("  [dim]q[/dim] - Quit")
            
            choice = input("\nEnter choice: ").strip().lower()
            
            if choice == 'q':
                break
            elif choice == 'p':  # NEW: Quick plot
                await quick_plot_latest()
            elif choice in ['a', 'b', 'c', 'd', 'e']:
                # Add element at coordinate - NOW SUPPORTS COLUMNS WITH ":"
                try:
                    coord_input = input(f"Enter coordinate for {choice}: ").strip()
                    
                    # Check for column format using ":"
                    if ':' in coord_input:
                        # Handle column format: depth_start:depth_end,x
                        if ',' in coord_input:
                            depth_part, x_part = coord_input.split(',')
                            
                            if ':' in depth_part:
                                # Format: depth_start:depth_end,x
                                d_start_str, d_end_str = depth_part.split(':')
                                d_start = int(d_start_str.strip())
                                d_end = int(d_end_str.strip())
                                x = int(x_part.strip())
                                
                                added = 0
                                for d in range(min(d_start, d_end), max(d_start, d_end) + 1):
                                    if 0 <= d < 50 and 0 <= x < 50:
                                        designer.extend_coordinate(d, x, choice)
                                        added += 1
                                
                                console.print(f"[green]✓ Added {choice} at depth={d_start}:{d_end}, x={x} ({added} elements)[/green]")
                                
                                # Auto-add traversal pads
                                console.print("[dim]  Auto-adding traversal pads...[/dim]")
                                pad_added = 0
                                for d in range(min(d_start, d_end), max(d_start, d_end) + 1):
                                    if d in designer.coordinate_grid:
                                        if designer.coordinate_grid[d].get(x, '0') == '0':
                                            designer.coordinate_grid[d][x] = 'e'
                                            designer.template_assignments[(d, x)] = 'e'
                                            designer.interaction_counts['e'] += 1
                                            pad_added += 1
                                
                                if pad_added > 0:
                                    console.print(f"[dim]  ✓ Added {pad_added} traversal pads[/dim]")
                                
                            elif ':' in x_part:
                                # Format: depth,x_start:x_end
                                d = int(depth_part.strip())
                                x_start_str, x_end_str = x_part.split(':')
                                x_start = int(x_start_str.strip())
                                x_end = int(x_end_str.strip())
                                
                                added = 0
                                for x in range(min(x_start, x_end), max(x_start, x_end) + 1):
                                    if 0 <= d < 50 and 0 <= x < 50:
                                        designer.extend_coordinate(d, x, choice)
                                        added += 1
                                
                                console.print(f"[green]✓ Added {choice} at depth={d}, x={x_start}:{x_end} ({added} elements)[/green]")
                        else:
                            console.print("[red]❌ Use format: depth_start:depth_end,x or depth,x_start:x_end[/red]")
                    
                    # Handle existing formats (keep these)
                    elif '-' in coord_input and ',' not in coord_input:
                        # Existing: depth-limit format
                        parts = coord_input.split('-')
                        if len(parts) == 2:
                            d_str = parts[0].strip()
                            limit_str = parts[1].strip()
                            
                            d = int(d_str)
                            limit = int(limit_str)
                            
                            if 0 <= d < 50 and 0 < limit <= 50:
                                for x in range(limit):
                                    designer.extend_coordinate(d, x, choice)
                                console.print(f"[green]✓ Added {choice} at depth={d}, x=0-{limit-1} ({limit} elements)[/green]")
                            else:
                                console.print("[red]❌ Depth or limit out of range (depth: 0-49, limit: 1-50)[/red]")
                        else:
                            console.print("[red]❌ Use format: depth-limit[/red]")
                            
                    elif ',' in coord_input and '-' in coord_input.split(',')[1]:
                        # Existing: depth,start-end format
                        depth_part, range_part = coord_input.split(',')
                        d_str = depth_part.strip()
                        
                        if '-' in range_part:
                            range_start_str, range_end_str = range_part.split('-')
                            d = int(d_str)
                            x_start = int(range_start_str.strip())
                            x_end = int(range_end_str.strip())
                            
                            if 0 <= d < 50 and 0 <= x_start <= x_end < 50:
                                for x in range(x_start, x_end + 1):
                                    designer.extend_coordinate(d, x, choice)
                                console.print(f"[green]✓ Added {choice} at depth={d}, x={x_start}-{x_end} ({x_end-x_start+1} elements)[/green]")
                            else:
                                console.print("[red]❌ Coordinates out of range (0-49)[/red]")
                        else:
                            console.print("[red]❌ Use format: depth,start-end[/red]")
                            
                    elif ',' in coord_input and '-' not in coord_input.split(',')[1]:
                        # Existing: depth,x (single element)
                        d_str, x_str = coord_input.split(',')
                        d = int(d_str.strip())
                        x = int(x_str.strip())
                        
                        if 0 <= d < 50 and 0 <= x < 50:
                            designer.extend_coordinate(d, x, choice)
                            console.print(f"[green]✓ Added {choice} at depth={d}, position={x}[/green]")
                        else:
                            console.print("[red]❌ Coordinates out of range (0-49)[/red]")
                            
                    else:
                        console.print("[red]❌ Use format: depth,x, depth-limit, depth,start-end, or depth_start:depth_end,x[/red]")
                        
                except ValueError:
                    console.print("[red]❌ Invalid coordinate format[/red]")

            elif choice == 'r':
                # Add random elements
                try:
                    num_elements = int(input("Number of random elements to add: ").strip())
                    coord_input = input("Enter coordinate range (depth_min-depth_max,x_min-x_max): ").strip()
                    
                    if '-' in coord_input:
                        depth_range, x_range = coord_input.split(',')
                        d_min_str, d_max_str = depth_range.split('-')
                        x_min_str, x_max_str = x_range.split('-')
                        
                        d_min = int(d_min_str.strip())
                        d_max = int(d_max_str.strip())
                        x_min = int(x_min_str.strip())
                        x_max = int(x_max_str.strip())
                        
                        if not (0 <= d_min < 50 and 0 <= d_max < 50 and 
                                0 <= x_min < 50 and 0 <= x_max < 50):
                            console.print("[red]❌ Coordinates out of range (0-49)[/red]")
                            continue
                        
                        # Get random template options
                        template_options_input = input("Template options (comma-separated, e.g. 'a,b,c,d'): ").strip()
                        template_options = [opt.strip() for opt in template_options_input.split(',') if opt.strip()]
                        
                        if not template_options:
                            template_options = ['a', 'b', 'c', 'd']
                        
                        console.print(f"[dim]  Options: {template_options}[/dim]")
                        
                        # Add random elements
                        added = 0
                        attempts = 0
                        max_attempts = num_elements * 5
                        
                        while added < num_elements and attempts < max_attempts:
                            d = random.randint(d_min, d_max)
                            x = random.randint(x_min, x_max)
                            template_id = random.choice(template_options)
                            
                            if designer.coordinate_grid[d].get(x, '0') == '0':
                                designer.extend_coordinate(d, x, template_id)
                                added += 1
                            
                            attempts += 1
                        
                        console.print(f"[green]✓ Added {added} random elements in range depth[{d_min}-{d_max}], x[{x_min}-{x_max}][/green]")
                        
                        # Auto-extend traversal pad if needed
                        if d_max > 0:
                            console.print("[dim]  Extending traversal pad...[/dim]")
                            for pad_depth in range(max(0, d_min-1), d_max):
                                for pad_x in range(x_min, x_max + 1):
                                    if pad_depth not in designer.coordinate_grid:
                                        designer.coordinate_grid[pad_depth] = {}
                                    if designer.coordinate_grid[pad_depth].get(pad_x, '0') == '0':
                                        designer.coordinate_grid[pad_depth][pad_x] = 'e'
                                        designer.template_assignments[(pad_depth, pad_x)] = 'e'
                                        designer.interaction_counts['e'] += 1
                        console.print("[dim]  ✓ Traversal pad extended[/dim]")
                        
                    else:
                        console.print("[red]❌ Use format: depth_min-depth_max,x_min-x_max[/red]")
                except (ValueError, IndexError) as e:
                    console.print(f"[red]❌ Invalid input format: {e}[/red]")
            
            elif choice == 'f':
                # Shuffle
                placed = designer.shuffle_placements()
                console.print(f"[green]✓ Shuffled {placed} elements[/green]")
            
            elif choice == 'g':
                # Generate timeline
                timeline = designer.generate_timeline()
                console.print(f"[green]✓ Generated timeline with {len(timeline)} interactions[/green]")
                if timeline:
                    console.print("\n[dim]Timeline Preview:[/dim]")
                    for i, event in enumerate(timeline[:5]):  # Show first 5
                        console.print(f"  {i+1}. {event['time_ms']}ms: {event['template_id']} at {event['coord']}")
                    if len(timeline) > 5:
                        console.print(f"  ... and {len(timeline)-5} more")
            elif choice == 'auto':
                # Auto-repeat experiments - NO PLOTS, AUTO-ASSIGN LABELS
                if not designer.interaction_timeline:
                    console.print("[yellow]⚠ Generate timeline first (press 'g')[/yellow]")
                    continue
                
                console.print("\n[bold cyan]🔄 AUTO-REPEAT EXPERIMENT (NO PLOTS, AUTO-LABELS)[/bold cyan]")
                
                try:
                    # Get parameters
                    runs = int(input("Number of times to repeat: ").strip())
                    if runs < 1 or runs > 50:
                        console.print("[red]❌ Number must be 1-50[/red]")
                        continue
                    
                    base_label = input("Base label (e.g., 'test'): ").strip()
                    if not base_label:
                        base_label = "auto_run"
                    
                    wait_time = float(input("Wait between runs (seconds): ").strip() or "1.0")
                    
                    console.print(f"\n[dim]Will run {runs} times with labels:[/dim]")
                    console.print(f"[dim]  {base_label}_1, {base_label}_2, ..., {base_label}_{runs}[/dim]")
                    console.print(f"[dim]  Waiting {wait_time}s between runs[/dim]")
                    console.print(f"[dim]  Mode: DATA ONLY (no plots, auto-labels)[/dim]")
                    
                    confirm = input("\nStart? (y/n): ").strip().lower()
                    if confirm != 'y':
                        console.print("[yellow]⚠ Cancelled[/yellow]")
                        continue
                    
                    # Track successful runs
                    successful_runs = 0
                    
                    # Run multiple times
                    for run_num in range(1, runs + 1):
                        console.print(f"\n[bold yellow]RUN {run_num}/{runs}: {base_label}_{run_num}[/bold yellow]")
                        
                        # Create a fresh designer copy
                        run_designer = ExperimentGenerator(alpha=1)
                        run_designer.coordinate_grid = {k: v.copy() for k, v in designer.coordinate_grid.items()}
                        run_designer.template_assignments = designer.template_assignments.copy()
                        run_designer.interaction_counts = designer.interaction_counts.copy()
                        run_designer.interaction_timeline = designer.interaction_timeline.copy()
                        
                        try:
                            # Run the experiment WITHOUT calling the full method
                            result = await experiment._run_automode_only(
                                run_designer, 
                                experiment_label=f"{base_label}_{run_num}"
                            )
                            
                            console.print(f"[green]  ✓ Run {run_num} completed[/green]")
                            console.print(f"[dim]    Data saved to: experiments_{base_label}_{run_num}.json[/dim]")
                            successful_runs += 1
                            
                        except Exception as e:
                            console.print(f"[red]  ✗ Run {run_num} failed: {e}[/red]")
                            import traceback
                            traceback.print_exc()
                        
                        # Wait between runs (except last)
                        if run_num < runs and wait_time > 0:
                            console.print(f"[dim]  Waiting {wait_time}s...[/dim]")
                            await asyncio.sleep(wait_time)
                    
                    console.print(f"\n[bold green]✅ Completed {successful_runs}/{runs} runs successfully[/bold green]")
                    if successful_runs > 0:
                        console.print(f"[dim]  Data files: experiments_{base_label}_1.json to experiments_{base_label}_{successful_runs}.json[/dim]")
                    
                except ValueError as e:
                    console.print(f"[red]❌ Invalid input: {e}[/red]")
                except Exception as e:
                    console.print(f"[red]❌ Error: {e}[/red]")
                    
            elif choice == 'x':
                # Run experiment
                if not designer.interaction_timeline:
                    console.print("[yellow]⚠ Generate timeline first (press 'g')[/yellow]")
                    continue
                
                console.print("\n[bold cyan]🚀 STARTING EXPERIMENT[/bold cyan]")
                console.print(f"  • Total interactions: {len(designer.interaction_timeline)}")
                
                # Calculate total interaction time
                total_interaction_duration_ms = sum(event.get('time_cost', 0) for event in designer.interaction_timeline)
                
                # Calculate required observation time with α buffers
                required_T_ms = designer.baseline_buffer_ms + total_interaction_duration_ms + designer.post_buffer_ms
                
                console.print(f"  • Timeline duration: {total_interaction_duration_ms}ms")
                console.print(f"  • α = {designer.alpha} (buffers: {designer.baseline_buffer_ms}ms + {designer.post_buffer_ms}ms)")
                console.print(f"  • Required T ≥ {required_T_ms:.1f}ms")
                
                # Ask for α value
                alpha_input = input(f"Enter α value (current: {designer.alpha}): ").strip()
                if alpha_input:
                    try:
                        new_alpha = float(alpha_input)
                        if 0 < new_alpha <= 1.0:
                            designer.set_alpha(new_alpha)
                            console.print(f"[green]✓ Set α = {new_alpha}[/green]")
                        else:
                            console.print(f"[yellow]⚠ α must be between 0 and 1, keeping {designer.alpha}[/yellow]")
                    except ValueError:
                        console.print(f"[yellow]⚠ Invalid α value, keeping {designer.alpha}[/yellow]")
                
                # Run the experiment
                try:
                    result = await experiment.run_user_designed_experiment(designer)
                    
                    console.print(f"\n[bold]📋 Quick Summary:[/bold]")
                    console.print(f"  • Total ε changes: {result['discovered_changes']['epsilon_changes']}")
                    console.print(f"  • Total σ changes: {result['discovered_changes']['sigma_changes']}")
                    if 'z_estimate_from_tau1' in result['analysis']['tau1']:
                        console.print(f"  • z constant: {result['analysis']['tau1']['z_estimate_from_tau1']:.3f} ± {result['analysis']['tau1'].get('z_std_from_tau1', 0):.3f} ms/λ")
                    
                except Exception as e:
                    console.print(f"[red]❌ Error during experiment: {e}[/red]")
                    import traceback
                    traceback.print_exc()
            
            elif choice == 'v':
                # View current design
                console.print("\n[bold cyan]Current Design:[/bold cyan]")
                console.print(f"  Elements placed: {sum(designer.interaction_counts.values())}")
                console.print(f"  Interaction types:")
                for template_id, count in designer.interaction_counts.items():
                    if count > 0:
                        console.print(f"    {template_id}: {count}")
                
                if designer.interaction_timeline:
                    total_time = sum(event.get('time_cost', 0) for event in designer.interaction_timeline)
                    console.print(f"\n  Timeline: {len(designer.interaction_timeline)} interactions, {total_time}ms total")
                    console.print(f"  α={designer.alpha}: Baseline buffer={designer.baseline_buffer_ms}ms, Post buffer={designer.post_buffer_ms}ms")
                    console.print(f"  Required T ≥ {designer.baseline_buffer_ms + total_time + designer.post_buffer_ms:.1f}ms")
            
            elif choice == 'h':
                # Show states/expected changes
                console.print("\n[bold cyan]Template Types:[/bold cyan]")
                console.print("  a: Simple click (ε changes)")
                console.print("  b: Coupled coordinate generation (σ changes)")
                console.print("  c: Coupled bitflips (ε changes)")
                console.print("  d: Coupled coordinate removal (σ changes)")
                console.print("  e: Traversal pad (no changes)")
                console.print("\n[dim]To run experiment:[/dim]")
                console.print("  1. Add elements (a,b,c,d,e)")
                console.print("  2. Generate timeline (g)")
                console.print("  3. Run experiment (x)")
            
            else:
                console.print("[red]❌ Invalid choice[/red]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ Interface interrupted[/yellow]")
    except Exception as e:
        console.print(f"\n[red]❌ Error: {e}[/red]")
        import traceback
        traceback.print_exc()
    finally:
        await experiment.cleanup()
        console.print("\n[dim]Experiment finished.[/dim]")
        

# ============================================================================
# 9. MAIN EXECUTION
# ============================================================================

async def main():
    """Main entry point"""
    await terminal_interface()

if __name__ == "__main__":
    asyncio.run(main())
