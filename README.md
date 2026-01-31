# DOM Traversal Physics Experiment Generator

## What This Script Does

This framework analyzes how web browsers traverse and interact with Document Object Model (DOM) elements by measuring timing patterns that reveal underlying physics-like relationships. It treats DOM traversal as a physical system with measurable constants and predictable behaviors.

### Core Purpose
The system discovers and tests whether DOM element access times follow mathematical patterns similar to physical laws. It measures how long it takes to:
1. Capture an element's state (τ₁)
2. Discover new elements (τ₂)
3. Count property changes (ε bitflips)
4. Track structural changes (σ new coordinates)

### The Physics Being Tested
The framework tests three fundamental hypotheses about DOM traversal:
1. **Depth Scaling**: Access time should scale linearly with element depth (τ₁ ∝ λ)
2. **State Equality**: Discovery time for the same number of new elements should be equal regardless of which elements are being measured
3. **Bitflip-Coordinate Correlation**: Property changes and structural changes should be temporally correlated

### How Experiments Work
1. **Design Phase**: Build a custom DOM tree with specific elements placed at specific depths and positions, each with different interaction types (clicks, coordinate generation, removal, etc.)
2. **Timing Phase**: Execute all interactions with precise α-controlled timing buffers (α×100ms before and after interactions) 
3. **Measurement Phase**: Repeatedly measure the four quantities (τ₁, τ₂, ε, σ) while interactions are occurring
4. **Analysis Phase**: Compute covariance matrices to test the three hypotheses and estimate universal constants (like z, which relates depth to access time)

### Key Outputs
- **Raw timing data**: Every measurement of τ₁, τ₂, ε, and σ
- **Covariance matrices**: Statistical tests of the three physics hypotheses
- **Visualizations**: 3D plots showing patterns like sigmoid curves with large equal error bars
- **Statistical tests**: Hierarchical λ-sweeps testing which mathematical distributions best fit the data
- **Cross-experiment analysis**: Compare results across multiple experimental runs

