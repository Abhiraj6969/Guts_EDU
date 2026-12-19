"""Interactive Visual Teaching - Graphs, diagrams, sliders synchronized with speech."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum
from abc import ABC, abstractmethod

import numpy as np


class VisualType(Enum):
    SCATTER_PLOT = "scatter_plot"
    LINE_PLOT = "line_plot"
    BAR_CHART = "bar_chart"
    HEATMAP = "heatmap"
    DECISION_BOUNDARY = "decision_boundary"
    CONFUSION_MATRIX = "confusion_matrix"
    ROC_CURVE = "roc_curve"
    FEATURE_IMPORTANCE = "feature_importance"
    TREE_DIAGRAM = "tree_diagram"
    NEURAL_NETWORK = "neural_network"
    FLOWCHART = "flowchart"
    CONCEPT_MAP = "concept_map"
    COMPARISON_TABLE = "comparison_table"
    FORMULA_DISPLAY = "formula_display"
    CODE_ANNOTATION = "code_annotation"
    SLIDER_DEMO = "slider_demo"
    INTERACTIVE_DEMO = "interactive_demo"


@dataclass
class VisualSpec:
    """Specification for a visual element."""
    type: VisualType
    title: str
    data: dict
    config: dict = field(default_factory=dict)
    sync_points: list[float] = field(default_factory=list)  # Time offsets in seconds
    interactive: bool = False
    description: str = ""


@dataclass
class InteractiveControl:
    """Interactive control specification."""
    type: str  # slider, dropdown, button, input
    label: str
    parameter: str
    min_value: float = 0
    max_value: float = 100
    step: float = 1
    default: float = 50
    options: list[str] = field(default_factory=list)
    on_change: Optional[Callable] = None


class VisualGenerator:
    """Generates visual content from specifications."""
    
    def __init__(self):
        self.generators = {
            VisualType.SCATTER_PLOT: self._generate_scatter_plot,
            VisualType.LINE_PLOT: self._generate_line_plot,
            VisualType.BAR_CHART: self._generate_bar_chart,
            VisualType.HEATMAP: self._generate_heatmap,
            VisualType.DECISION_BOUNDARY: self._generate_decision_boundary,
            VisualType.CONFUSION_MATRIX: self._generate_confusion_matrix,
            VisualType.FLOWCHART: self._generate_flowchart,
            VisualType.CONCEPT_MAP: self._generate_concept_map,
            VisualType.COMPARISON_TABLE: self._generate_comparison_table,
            VisualType.FORMULA_DISPLAY: self._generate_formula_display,
            VisualType.CODE_ANNOTATION: self._generate_code_annotation,
            VisualType.SLIDER_DEMO: self._generate_slider_demo,
            VisualType.INTERACTIVE_DEMO: self._generate_interactive_demo,
        }
    
    def generate(self, spec: VisualSpec) -> dict:
        """Generate visual from specification."""
        generator = self.generators.get(spec.type)
        if not generator:
            return {"error": f"No generator for {spec.type.value}"}
        
        try:
            return generator(spec)
        except Exception as e:
            return {"error": str(e), "type": spec.type.value}
    
    def _generate_scatter_plot(self, spec: VisualSpec) -> dict:
        """Generate scatter plot with regression line."""
        data = spec.data
        x = data.get('x', [])
        y = data.get('y', [])
        line_x = data.get('line_x', [])
        line_y = data.get('line_y', [])
        prediction_x = data.get('prediction_x')
        prediction_y = data.get('prediction_y')
        
        # Create SVG
        width = spec.config.get('width', 500)
        height = spec.config.get('height', 350)
        margin = 50
        
        # Calculate scales
        all_x = x + (line_x if line_x else []) + ([prediction_x] if prediction_x else [])
        all_y = y + (line_y if line_y else []) + ([prediction_y] if prediction_y else [])
        
        x_min, x_max = min(all_x), max(all_x)
        y_min, y_max = min(all_y), max(all_y)
        
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        
        def scale_x(val):
            return margin + (val - x_min) / x_range * (width - 2 * margin)
        
        def scale_y(val):
            return height - margin - (val - y_min) / y_range * (height - 2 * margin)
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<style>.axis { stroke: #666; stroke-width: 1; } .grid { stroke: #ddd; stroke-width: 0.5; }</style>',
        ]
        
        # Grid lines
        for i in range(6):
            gy = margin + i * (height - 2 * margin) / 5
            svg_parts.append(f'<line class="grid" x1="{margin}" y1="{gy}" x2="{width - margin}" y2="{gy}"/>')
            gx = margin + i * (width - 2 * margin) / 5
            svg_parts.append(f'<line class="grid" x1="{gx}" y1="{margin}" x2="{gx}" y2="{height - margin}"/>')
        
        # Axes
        svg_parts.append(f'<line class="axis" x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}"/>')
        svg_parts.append(f'<line class="axis" x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}"/>')
        
        # Axis labels
        for i in range(6):
            x_val = x_min + i * x_range / 5
            y_val = y_min + i * y_range / 5
            gx = margin + i * (width - 2 * margin) / 5
            gy = height - margin + i * (height - 2 * margin) / 5
            svg_parts.append(f'<text x="{gx}" y="{height - margin + 20}" text-anchor="middle" font-size="11" fill="#333">{x_val:.1f}</text>')
            svg_parts.append(f'<text x="{margin - 10}" y="{height - gy + 5}" text-anchor="end" font-size="11" fill="#333">{y_val:.1f}</text>')
        
        # Title
        svg_parts.append(f'<text x="{width/2}" y="{margin/2}" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>')
        
        # Regression line
        if line_x and line_y:
            path = "M"
            for lx, ly in zip(line_x, line_y):
                path += f" {scale_x(lx)},{scale_y(ly)}"
            svg_parts.append(f'<path d="{path}" stroke="#2196F3" stroke-width="2" fill="none"/>')
        
        # Training points
        for xi, yi in zip(x, y):
            svg_parts.append(f'<circle cx="{scale_x(xi)}" cy="{scale_y(yi)}" r="5" fill="#4CAF50"/>')
        
        # Prediction point
        if prediction_x is not None and prediction_y is not None:
            svg_parts.append(f'<circle cx="{scale_x(prediction_x)}" cy="{scale_y(prediction_y)}" r="8" fill="none" stroke="#FF9800" stroke-width="3"/>')
            svg_parts.append(f'<line x1="{scale_x(prediction_x)}" y1="{scale_y(prediction_y)}" x2="{margin}" y2="{scale_y(prediction_y)}" stroke="#FF9800" stroke-dasharray="4,4"/>')
            svg_parts.append(f'<text x="{scale_x(prediction_x)}" y="{scale_y(prediction_y) - 15}" text-anchor="middle" font-size="12" fill="#FF9800">Prediction: {prediction_y:.1f}</text>')
        
        # Legend
        svg_parts.append('<g font-size="11">')
        svg_parts.append('<circle cx="20" cy="20" r="5" fill="#4CAF50"/><text x="30" y="24">Training Data</text>')
        svg_parts.append('<line x1="20" y1="40" x2="50" y2="40" stroke="#2196F3" stroke-width="2"/><text x="60" y="44">Regression Line</text>')
        if prediction_x is not None:
            svg_parts.append('<circle cx="20" cy="60" r="8" fill="none" stroke="#FF9800" stroke-width="3"/><text x="35" y="64">Prediction</text>')
        svg_parts.append('</g>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
            "spec": spec.data,
        }
    
    def _generate_line_plot(self, spec: VisualSpec) -> dict:
        """Generate line plot (e.g., learning curves)."""
        data = spec.data
        lines = data.get('lines', [])  # List of {x, y, label, color}
        
        width = spec.config.get('width', 500)
        height = spec.config.get('height', 350)
        margin = 50
        
        all_x = []
        all_y = []
        for line in lines:
            all_x.extend(line.get('x', []))
            all_y.extend(line.get('y', []))
        
        if not all_x:
            return {"error": "No data for line plot"}
        
        x_min, x_max = min(all_x), max(all_x)
        y_min, y_max = min(all_y), max(all_y)
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        
        def scale_x(val):
            return margin + (val - x_min) / x_range * (width - 2 * margin)
        
        def scale_y(val):
            return height - margin - (val - y_min) / y_range * (height - 2 * margin)
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            '<style>.axis { stroke: #666; stroke-width: 1; } .grid { stroke: #ddd; stroke-width: 0.5; }</style>',
        ]
        
        # Grid
        for i in range(6):
            gy = margin + i * (height - 2 * margin) / 5
            svg_parts.append(f'<line class="grid" x1="{margin}" y1="{gy}" x2="{width - margin}" y2="{gy}"/>')
            gx = margin + i * (width - 2 * margin) / 5
            svg_parts.append(f'<line class="grid" x1="{gx}" y1="{margin}" x2="{gx}" y2="{height - margin}"/>')
        
        # Axes
        svg_parts.append(f'<line class="axis" x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}"/>')
        svg_parts.append(f'<line class="axis" x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}"/>')
        
        # Title
        svg_parts.append(f'<text x="{width/2}" y="{margin/2}" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>')
        
        # Lines
        colors = ['#2196F3', '#4CAF50', '#FF9800', '#F44336', '#9C27B0', '#00BCD4']
        for i, line in enumerate(lines):
            x_vals = line.get('x', [])
            y_vals = line.get('y', [])
            color = line.get('color', colors[i % len(colors)])
            label = line.get('label', f'Line {i+1}')
            
            if x_vals and y_vals:
                path = "M" + " ".join(f"{scale_x(x)},{scale_y(y)}" for x, y in zip(x_vals, y_vals))
                svg_parts.append(f'<path d="{path}" stroke="{color}" stroke-width="2" fill="none"/>')
                
                # Legend
                y_pos = 20 + i * 20
                svg_parts.append(f'<line x1="20" y1="{y_pos}" x2="50" y2="{y_pos}" stroke="{color}" stroke-width="2"/>')
                svg_parts.append(f'<text x="60" y="{y_pos + 4}" font-size="11" fill="#333">{label}</text>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
        }
    
    def _generate_bar_chart(self, spec: VisualSpec) -> dict:
        """Generate bar chart (e.g., feature importance)."""
        data = spec.data
        labels = data.get('labels', [])
        values = data.get('values', [])
        colors = data.get('colors', ['#2196F3'] * len(labels))
        
        width = spec.config.get('width', 500)
        height = spec.config.get('height', 350)
        margin = 60
        
        max_val = max(values) if values else 1
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            f'<text x="{width/2}" y="25" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>',
        ]
        
        bar_width = (width - 2 * margin) / len(labels) * 0.7
        gap = (width - 2 * margin) / len(labels) * 0.3
        
        for i, (label, value, color) in enumerate(zip(labels, values, colors)):
            x = margin + i * (bar_width + gap)
            bar_height = (value / max_val) * (height - margin - 40)
            y = height - margin - bar_height
            
            svg_parts.append(f'<rect x="{x}" y="{y}" width="{bar_width}" height="{bar_height}" fill="{color}"/>')
            svg_parts.append(f'<text x="{x + bar_width/2}" y="{height - margin + 15}" text-anchor="middle" font-size="10" fill="#333">{label}</text>')
            svg_parts.append(f'<text x="{x + bar_width/2}" y="{y - 5}" text-anchor="middle" font-size="10" fill="#333">{value:.2f}</text>')
        
        # Y axis
        svg_parts.append(f'<line x1="{margin}" y1="{height - margin}" x2="{margin}" y2="40" stroke="#666" stroke-width="1"/>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
        }
    
    def _generate_heatmap(self, spec: VisualSpec) -> dict:
        """Generate heatmap (e.g., correlation matrix)."""
        data = spec.data
        matrix = data.get('matrix', [])
        labels = data.get('labels', [])
        
        if not matrix:
            return {"error": "No matrix data"}
        
        n = len(matrix)
        cell_size = 40
        width = spec.config.get('width', max(400, n * cell_size + 100))
        height = spec.config.get('height', max(400, n * cell_size + 100))
        margin = 80
        
        # Find min/max for color scaling
        flat = [v for row in matrix for v in row]
        vmin, vmax = min(flat), max(flat)
        vrange = vmax - vmin if vmax != vmin else 1
        
        def color_for(val):
            # Blue-White-Red diverging
            norm = (val - vmin) / vrange
            if norm < 0.5:
                # Blue to white
                r = int(255 * norm * 2)
                g = int(255 * norm * 2)
                b = 255
            else:
                # White to red
                r = 255
                g = int(255 * (1 - (norm - 0.5) * 2))
                b = int(255 * (1 - (norm - 0.5) * 2))
            return f'rgb({r},{g},{b})'
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            f'<text x="{width/2}" y="25" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>',
        ]
        
        for i in range(n):
            for j in range(n):
                x = margin + j * cell_size
                y = margin + i * cell_size
                val = matrix[i][j]
                c = color_for(val)
                
                svg_parts.append(f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" fill="{c}"/>')
                svg_parts.append(f'<text x="{x + cell_size/2}" y="{y + cell_size/2 + 4}" text-anchor="middle" font-size="10" fill="#333">{val:.2f}</text>')
        
        # Labels
        for i, label in enumerate(labels):
            svg_parts.append(f'<text x="{margin - 5}" y="{margin + i * cell_size + cell_size/2 + 4}" text-anchor="end" font-size="10" fill="#333">{label}</text>')
            svg_parts.append(f'<text x="{margin + i * cell_size + cell_size/2}" y="{margin - 5}" text-anchor="middle" font-size="10" fill="#333">{label}</text>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
        }
    
    def _generate_decision_boundary(self, spec: VisualSpec) -> dict:
        """Generate decision boundary visualization."""
        data = spec.data
        # Simplified - would use actual model predictions in production
        return self._generate_scatter_plot(VisualSpec(
            type=VisualType.SCATTER_PLOT,
            title=spec.title,
            data={
                'x': data.get('x', []),
                'y': data.get('y', []),
                'colors': data.get('colors', []),
                'boundary': data.get('boundary', []),
            },
            config=spec.config,
        ))
    
    def _generate_confusion_matrix(self, spec: VisualSpec) -> dict:
        """Generate confusion matrix."""
        return self._generate_heatmap(VisualSpec(
            type=VisualType.HEATMAP,
            title=spec.title,
            data={
                'matrix': spec.data.get('matrix', []),
                'labels': spec.data.get('labels', ['Negative', 'Positive']),
            },
            config=spec.config,
        ))
    
    def _generate_flowchart(self, spec: VisualSpec) -> dict:
        """Generate flowchart (e.g., ML pipeline)."""
        data = spec.data
        steps = data.get('steps', [])
        
        width = spec.config.get('width', 600)
        height = spec.config.get('height', 100 + len(steps) * 80)
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            f'<text x="{width/2}" y="25" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>',
        ]
        
        box_width = 200
        box_height = 50
        spacing = 20
        start_x = (width - box_width) / 2
        
        for i, step in enumerate(steps):
            y = 50 + i * (box_height + spacing)
            
            # Box
            svg_parts.append(f'<rect x="{start_x}" y="{y}" width="{box_width}" height="{box_height}" rx="5" fill="#E3F2FD" stroke="#2196F3" stroke-width="2"/>')
            svg_parts.append(f'<text x="{start_x + box_width/2}" y="{y + box_height/2 + 4}" text-anchor="middle" font-size="12" fill="#333">{step}</text>')
            
            # Arrow to next
            if i < len(steps) - 1:
                arrow_y = y + box_height
                svg_parts.append(f'<line x1="{width/2}" y1="{arrow_y}" x2="{width/2}" y2="{arrow_y + spacing}" stroke="#666" stroke-width="2" marker-end="url(#arrow)"/>')
        
        # Arrow marker
        svg_parts.append('<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#666"/></marker></defs>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
        }
    
    def _generate_concept_map(self, spec: VisualSpec) -> dict:
        """Generate concept map."""
        data = spec.data
        nodes = data.get('nodes', [])  # {id, label, x, y}
        edges = data.get('edges', [])  # {from, to, label}
        
        width = spec.config.get('width', 600)
        height = spec.config.get('height', 400)
        
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            f'<text x="{width/2}" y="25" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{spec.title}</text>',
        ]
        
        # Edges
        for edge in edges:
            from_node = next((n for n in nodes if n['id'] == edge['from']), None)
            to_node = next((n for n in nodes if n['id'] == edge['to']), None)
            if from_node and to_node:
                svg_parts.append(f'<line x1="{from_node["x"]}" y1="{from_node["y"]}" x2="{to_node["x"]}" y2="{to_node["y"]}" stroke="#999" stroke-width="1.5"/>')
                if edge.get('label'):
                    mx = (from_node['x'] + to_node['x']) / 2
                    my = (from_node['y'] + to_node['y']) / 2
                    svg_parts.append(f'<text x="{mx}" y="{my - 5}" text-anchor="middle" font-size="9" fill="#666">{edge["label"]}</text>')
        
        # Nodes
        for node in nodes:
            svg_parts.append(f'<circle cx="{node["x"]}" cy="{node["y"]}" r="30" fill="#FFF3E0" stroke="#FF9800" stroke-width="2"/>')
            svg_parts.append(f'<text x="{node["x"]}" y="{node["y"] + 4}" text-anchor="middle" font-size="11" fill="#333">{node["label"]}</text>')
        
        svg_parts.append('</svg>')
        
        svg_content = ''.join(svg_parts)
        b64 = base64.b64encode(svg_content.encode()).decode()
        
        return {
            "type": "image/svg+xml",
            "data": f"data:image/svg+xml;base64,{b64}",
            "width": width,
            "height": height,
        }
    
    def _generate_comparison_table(self, spec: VisualSpec) -> dict:
        """Generate comparison table."""
        data = spec.data
        headers = data.get('headers', [])
        rows = data.get('rows', [])
        
        html = ['<table style="border-collapse: collapse; width: 100%; font-family: system-ui;">']
        html.append('<thead><tr>')
        for h in headers:
            html.append(f'<th style="border: 1px solid #ddd; padding: 8px; background: #2196F3; color: white;">{h}</th>')
        html.append('</tr></thead><tbody>')
        
        for i, row in enumerate(rows):
            bg = '#f5f5f5' if i % 2 == 0 else 'white'
            html.append(f'<tr style="background: {bg};">')
            for cell in row:
                html.append(f'<td style="border: 1px solid #ddd; padding: 8px;">{cell}</td>')
            html.append('</tr>')
        
        html.append('</tbody></table>')
        
        return {
            "type": "text/html",
            "data": ''.join(html),
        }
    
    def _generate_formula_display(self, spec: VisualSpec) -> dict:
        """Generate nicely formatted formula."""
        data = spec.data
        latex = data.get('latex', '')
        description = data.get('description', '')
        
        html = [
            f'<div style="font-family: system-ui; padding: 16px;">',
            f'<h3 style="color: #333;">{spec.title}</h3>',
            f'<div style="font-size: 24px; text-align: center; padding: 16px; background: #f5f5f5; border-radius: 8px; font-family: Georgia, serif;">',
            f'{latex}',
            f'</div>',
        ]
        if description:
            html.append(f'<p style="color: #666; margin-top: 12px;">{description}</p>')
        html.append('</div>')
        
        return {
            "type": "text/html",
            "data": ''.join(html),
        }
    
    def _generate_code_annotation(self, spec: VisualSpec) -> dict:
        """Generate annotated code."""
        data = spec.data
        code = data.get('code', '')
        annotations = data.get('annotations', {})  # line_number -> explanation
        
        lines = code.strip().split('\n')
        
        html = ['<div style="font-family: monospace; background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 8px; overflow-x: auto;">']
        
        for i, line in enumerate(lines, 1):
            line_num = f'{i:3d} | '
            annotated = f'<span style="color: #858585;">{line_num}</span>{line}'
            
            if i in annotations:
                annotated += f' <span style="color: #4EC9B0;">// {annotations[i]}</span>'
            
            html.append(f'<div>{annotated}</div>')
        
        html.append('</div>')
        
        return {
            "type": "text/html",
            "data": ''.join(html),
        }
    
    def _generate_slider_demo(self, spec: VisualSpec) -> dict:
        """Generate interactive slider demo."""
        data = spec.data
        parameter = data.get('parameter', 'value')
        min_val = data.get('min', 0)
        max_val = data.get('max', 100)
        default = data.get('default', 50)
        step = data.get('step', 1)
        formula = data.get('formula', '')
        
        html = [
            f'<div style="font-family: system-ui; padding: 16px;">',
            f'<h3 style="color: #333;">{spec.title}</h3>',
            f'<div style="margin: 16px 0;">',
            f'<label>{parameter}: <span id="slider-value">{default}</span></label>',
            f'<input type="range" id="demo-slider" min="{min_val}" max="{max_val}" step="{step}" value="{default}" style="width: 100%;">',
            f'</div>',
        ]
        if formula:
            html.append(f'<div style="font-size: 18px; text-align: center; padding: 16px; background: #f5f5f5; border-radius: 8px; font-family: Georgia, serif;">')
            html.append(f'{formula}')
            html.append(f'</div>')
        html.append('<div id="slider-output" style="margin-top: 16px; font-weight: bold; text-align: center;"></div>')
        html.append('''
        <script>
        const slider = document.getElementById('demo-slider');
        const valueDisplay = document.getElementById('slider-value');
        const output = document.getElementById('slider-output');
        
        function update() {
            const val = parseFloat(slider.value);
            valueDisplay.textContent = val;
            // Evaluate formula if present
            // This would be connected to Python backend in production
            output.textContent = `Value: ${val}`;
        }
        
        slider.addEventListener('input', update);
        update();
        </script>
        ''')
        html.append('</div>')
        
        return {
            "type": "text/html",
            "data": ''.join(html),
            "interactive": True,
            "control": {
                "type": "slider",
                "parameter": parameter,
                "min": min_val,
                "max": max_val,
                "step": step,
                "default": default,
            }
        }
    
    def _generate_interactive_demo(self, spec: VisualSpec) -> dict:
        """Generate generic interactive demo."""
        data = spec.data
        demo_type = data.get('demo_type', 'generic')
        
        # Delegate to specific demo generators
        if demo_type == 'linear_regression':
            return self._generate_slider_demo(VisualSpec(
                type=VisualType.SLIDER_DEMO,
                title=spec.title,
                data={
                    'parameter': 'Study Hours',
                    'min': 0,
                    'max': 10,
                    'default': 6,
                    'step': 0.5,
                    'formula': 'Marks = 10 × Hours + 20',
                },
                config=spec.config,
            ))
        
        return {"error": f"Unknown demo type: {demo_type}"}


class VisualSynchronizer:
    """Synchronizes visual changes with speech."""
    
    def __init__(self):
        self.generator = VisualGenerator()
        self.current_visuals: list[dict] = []
        self.sync_callbacks: list[Callable] = []
    
    def register_sync_callback(self, callback: Callable):
        """Register callback for visual sync events."""
        self.sync_callbacks.append(callback)
    
    def prepare_visuals(self, specs: list[VisualSpec]) -> list[dict]:
        """Prepare all visuals for a lesson."""
        visuals = []
        for spec in specs:
            visual = self.generator.generate(spec)
            visual['spec'] = {
                'type': spec.type.value,
                'title': spec.title,
                'sync_points': spec.sync_points,
                'interactive': spec.interactive,
            }
            visuals.append(visual)
        self.current_visuals = visuals
        return visuals
    
    def get_visual_for_time(self, time_sec: float) -> Optional[dict]:
        """Get visual that should be shown at given time."""
        for visual in self.current_visuals:
            sync_points = visual['spec'].get('sync_points', [])
            if not sync_points:
                continue
            # Find closest sync point
            for point in sync_points:
                if abs(point - time_sec) < 0.5:  # Within 500ms
                    return visual
        return None
    
    def trigger_sync(self, time_sec: float, visual: dict):
        """Trigger sync callbacks."""
        for cb in self.sync_callbacks:
            try:
                cb(time_sec, visual)
            except Exception:
                pass


# Pre-built visual specs for ML Module 1
ML_MODULE_1_VISUALS = [
    VisualSpec(
        type=VisualType.FLOWCHART,
        title="Traditional Programming vs Machine Learning",
        data={
            'steps': [
                'Traditional Programming',
                '  → Write Rules Manually',
                '  → Apply Fixed Logic',
                '  → Example: Calculator',
                '',
                'Machine Learning',
                '  → Provide Labelled Examples',
                '  → Learn Patterns from Data',
                '  → Example: Spam Detection',
            ]
        },
        config={},
        sync_points=[0, 5, 10],
    ),
    VisualSpec(
        type=VisualType.COMPARISON_TABLE,
        title="Traditional Programming vs Machine Learning",
        data={
            'headers': ['Aspect', 'Traditional Programming', 'Machine Learning'],
            'rows': [
                ['Logic Source', 'Manually written rules', 'Learned from data'],
                ['Flexibility', 'Fixed behavior', 'Adapts to patterns'],
                ['Best For', 'Predefined tasks', 'Complex pattern recognition'],
                ['Example', 'Calculator', 'Spam detection'],
            ],
        },
        config={},
        sync_points=[5, 15],
    ),
    VisualSpec(
        type=VisualType.SCATTER_PLOT,
        title="Study Hours vs Marks - Linear Regression",
        data={
            'x': [1, 2, 3, 4, 5],
            'y': [30, 40, 50, 60, 70],
            'line_x': [0, 1, 2, 3, 4, 5, 6, 7, 8],
            'line_y': [20, 30, 40, 50, 60, 70, 80, 90, 100],
            'prediction_x': 6,
            'prediction_y': 80,
        },
        config={'width': 500, 'height': 350},
        sync_points=[15, 25, 35],
    ),
    VisualSpec(
        type=VisualType.FORMULA_DISPLAY,
        title="Linear Regression Formula",
        data={
            'latex': 'y = 10x + 20',
            'description': 'Where x = study hours, y = predicted marks. Slope = 10 marks/hour, Intercept = 20 marks.',
        },
        config={},
        sync_points=[20, 30],
    ),
    VisualSpec(
        type=VisualType.CODE_ANNOTATION,
        title="First ML Python Program",
        data={
            'code': '''from sklearn.linear_model import LinearRegression
X = [[1], [2], [3], [4], [5]]
y = [30, 40, 50, 60, 70]
model = LinearRegression()
model.fit(X, y)
prediction = model.predict([[6]])
print(prediction)''',
            'annotations': {
                1: 'Import linear regression algorithm',
                2: 'Training features (study hours)',
                3: 'Training labels (marks)',
                4: 'Create empty model',
                5: 'Learn from training data',
                6: 'Predict for 6 hours',
                7: 'Display result',
            },
        },
        config={},
        sync_points=[35, 45, 55],
    ),
    VisualSpec(
        type=VisualType.SLIDER_DEMO,
        title="Interactive Prediction",
        data={
            'parameter': 'Study Hours',
            'min': 0,
            'max': 8,
            'default': 6,
            'step': 0.5,
            'formula': 'Marks = 10 × Hours + 20',
        },
        config={},
        sync_points=[50, 60],
        interactive=True,
    ),
]


# Global instances
VISUAL_GENERATOR = VisualGenerator()
VISUAL_SYNCHRONIZER = VisualSynchronizer()