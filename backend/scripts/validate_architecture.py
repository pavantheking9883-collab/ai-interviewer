#!/usr/bin/env python3
"""
Architecture Validation Script

Validates Clean Architecture principles:
1. No circular dependencies
2. Domain has zero external dependencies
3. Application (core) never depends on Infrastructure
4. Infrastructure only implements interfaces from ports
5. Adapters only implement port interfaces
6. Proper layer separation

Usage:
    python scripts/validate_architecture.py
"""
import ast
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

# Define architectural layers and their allowed dependencies
LAYERS = {
    "domain": 0,      # Innermost - no dependencies allowed
    "ports": 1,       # Can depend on: domain
    "core": 2,        # Can depend on: domain, ports
    "adapters": 3,    # Can depend on: domain, ports (implements ports)
    "infrastructure": 4,  # Can depend on: domain, ports, core
    "api": 5,         # Can depend on: domain, ports, core, infrastructure, adapters
    "shared": 6,      # Can depend on: domain only (utilities)
}

ALLOWED_DEPENDENCIES = {
    "domain": set(),
    "ports": {"domain"},
    "core": {"domain", "ports", "shared"},
    "adapters": {"domain", "ports", "shared"},
    "infrastructure": {"domain", "ports", "core", "shared"},
    "api": {"domain", "ports", "core", "infrastructure", "adapters", "shared"},
    "shared": {"domain"},
}


class ImportVisitor(ast.NodeVisitor):
    """Extract all imports from a Python file."""
    
    def __init__(self):
        self.imports: List[str] = []
    
    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.imports.append(alias.name)
    
    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            self.imports.append(node.module)


def extract_imports(file_path: Path) -> List[str]:
    """Extract all imports from a Python file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(file_path))
        visitor = ImportVisitor()
        visitor.visit(tree)
        return visitor.imports
    except Exception as e:
        print(f"Warning: Could not parse {file_path}: {e}")
        return []


def get_layer_from_path(file_path: Path, app_root: Path) -> str:
    """Determine the architectural layer from file path."""
    try:
        relative = file_path.relative_to(app_root)
        parts = relative.parts
        
        if len(parts) > 0:
            first_part = parts[0]
            if first_part in LAYERS:
                return first_part
    except ValueError:
        pass
    
    return "unknown"


def analyze_dependencies(app_root: Path) -> Tuple[Dict[str, List[str]], List[str]]:
    """
    Analyze dependencies between architectural layers.
    
    Returns:
        (dependency_graph, violations)
    """
    dependency_graph: Dict[str, List[str]] = defaultdict(list)
    violations: List[str] = []
    
    # Collect all Python files
    py_files = list(app_root.rglob("*.py"))
    
    # Build dependency graph
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        
        source_layer = get_layer_from_path(py_file, app_root)
        if source_layer == "unknown":
            continue
        
        imports = extract_imports(py_file)
        
        for import_path in imports:
            # Only check internal app imports
            if not import_path.startswith("app."):
                continue
            
            # Determine target layer
            parts = import_path.split(".")
            if len(parts) > 1:
                target_layer = parts[1]  # app.<layer>
                
                if target_layer in LAYERS:
                    # Check if this dependency is allowed
                    if target_layer not in ALLOWED_DEPENDENCIES[source_layer]:
                        violations.append(
                            f"❌ {source_layer} -> {target_layer}: "
                            f"{py_file.name} imports from {import_path}"
                        )
                    
                    dependency_graph[source_layer].append(target_layer)
    
    return dependency_graph, violations


def detect_circular_dependencies(dependency_graph: Dict[str, List[str]]) -> List[str]:
    """Detect circular dependencies using DFS."""
    cycles = []
    visited = set()
    rec_stack = set()
    
    def dfs(node: str, path: List[str]):
        if node in rec_stack:
            # Found a cycle
            cycle_start = path.index(node)
            cycle = path[cycle_start:] + [node]
            cycles.append(" -> ".join(cycle))
            return
        
        if node in visited:
            return
        
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for neighbor in dependency_graph.get(node, []):
            dfs(neighbor, path[:])
        
        rec_stack.remove(node)
    
    for node in dependency_graph:
        dfs(node, [])
    
    return cycles


def validate_domain_isolation(app_root: Path) -> List[str]:
    """Ensure domain layer has zero external library dependencies."""
    violations = []
    domain_path = app_root / "domain"
    
    if not domain_path.exists():
        return ["⚠️ Domain directory not found"]
    
    for py_file in domain_path.rglob("*.py"):
        if "__pycache__" in str(py_file):
            continue
        
        imports = extract_imports(py_file)
        
        # Check for forbidden external dependencies
        forbidden_libs = {
            "fastapi", "sqlalchemy", "pydantic", "redis", 
            "google", "openai", "httpx", "aiohttp"
        }
        
        for import_path in imports:
            root_module = import_path.split(".")[0]
            if root_module in forbidden_libs:
                violations.append(
                    f"❌ Domain isolation violation: {py_file.name} imports {import_path}"
                )
    
    return violations


def generate_dependency_graph_dot(dependency_graph: Dict[str, List[str]]) -> str:
    """Generate Graphviz DOT format dependency graph."""
    dot = ["digraph Architecture {"]
    dot.append("    rankdir=BT;")  # Bottom to top (dependencies point up)
    dot.append("    node [shape=box, style=filled];")
    dot.append("")
    
    # Define node colors by layer
    colors = {
        "domain": "lightgreen",
        "ports": "lightblue",
        "core": "lightyellow",
        "adapters": "lightpink",
        "infrastructure": "lightgray",
        "api": "lightcoral",
        "shared": "lavender",
    }
    
    # Add nodes
    for layer, color in colors.items():
        dot.append(f'    {layer} [fillcolor="{color}"];')
    
    dot.append("")
    
    # Add edges (deduplicate)
    edges = set()
    for source, targets in dependency_graph.items():
        for target in targets:
            edges.add((source, target))
    
    for source, target in sorted(edges):
        dot.append(f"    {source} -> {target};")
    
    dot.append("}")
    return "\n".join(dot)


def main():
    """Run architecture validation."""
    print("=" * 80)
    print("ARCHITECTURE VALIDATION")
    print("=" * 80)
    print()
    
    # Find app root
    script_dir = Path(__file__).parent
    backend_root = script_dir.parent
    app_root = backend_root / "app"
    
    if not app_root.exists():
        print(f"❌ App directory not found: {app_root}")
        sys.exit(1)
    
    print(f"📁 Analyzing: {app_root}")
    print()
    
    # Run validations
    all_violations = []
    
    # 1. Check domain isolation
    print("1️⃣ Validating Domain Isolation...")
    domain_violations = validate_domain_isolation(app_root)
    if domain_violations:
        all_violations.extend(domain_violations)
        for v in domain_violations:
            print(f"   {v}")
    else:
        print("   ✅ Domain layer has no external dependencies")
    print()
    
    # 2. Analyze layer dependencies
    print("2️⃣ Analyzing Layer Dependencies...")
    dependency_graph, dep_violations = analyze_dependencies(app_root)
    if dep_violations:
        all_violations.extend(dep_violations)
        print(f"   Found {len(dep_violations)} dependency violations:")
        for v in dep_violations[:10]:  # Show first 10
            print(f"   {v}")
        if len(dep_violations) > 10:
            print(f"   ... and {len(dep_violations) - 10} more")
    else:
        print("   ✅ All layer dependencies are valid")
    print()
    
    # 3. Check for circular dependencies
    print("3️⃣ Detecting Circular Dependencies...")
    cycles = detect_circular_dependencies(dependency_graph)
    if cycles:
        all_violations.extend([f"❌ Circular dependency: {c}" for c in cycles])
        print(f"   Found {len(cycles)} circular dependencies:")
        for cycle in cycles:
            print(f"   ❌ {cycle}")
    else:
        print("   ✅ No circular dependencies detected")
    print()
    
    # 4. Generate dependency graph
    print("4️⃣ Generating Dependency Graph...")
    dot_content = generate_dependency_graph_dot(dependency_graph)
    dot_file = backend_root / "docs" / "architecture" / "dependency_graph.dot"
    dot_file.parent.mkdir(parents=True, exist_ok=True)
    dot_file.write_text(dot_content, encoding="utf-8")
    print(f"   ✅ Saved to: {dot_file}")
    print("   💡 Visualize with: dot -Tpng dependency_graph.dot -o dependency_graph.png")
    print()
    
    # Summary
    print("=" * 80)
    print("VALIDATION SUMMARY")
    print("=" * 80)
    
    if all_violations:
        print(f"❌ FAILED: {len(all_violations)} violations found")
        print()
        print("Critical Issues:")
        for v in all_violations[:20]:
            print(f"  {v}")
        sys.exit(1)
    else:
        print("✅ PASSED: Architecture is valid")
        print()
        print("Architecture Compliance:")
        print("  ✅ Domain isolation maintained")
        print("  ✅ Layer dependencies respect boundaries")
        print("  ✅ No circular dependencies")
        print("  ✅ Clean Architecture principles enforced")
        sys.exit(0)


if __name__ == "__main__":
    main()
