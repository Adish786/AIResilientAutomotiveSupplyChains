import argparse
import json
import sys
import heapq
import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple


@dataclass
class Edge:
    target: str
    lead_time: float = 1.0
    cost: float = 1.0
    risk: float = 1.0

@dataclass
class Node:
    name: str
    edges: List[Edge] = field(default_factory=list)

@dataclass(frozen=True)
class PathResult:
    total_cost: float
    path: List[str]

WeightFn = Callable[[Edge], float]

class SupplyChainGraph:
    """Directed graph representing a multi-tier automotive supply chain."""

    def __init__(self) -> None:
        self.nodes: Dict[str, Node] = {}

    def add_node(self, name: str) -> None:
        if name not in self.nodes:
            self.nodes[name] = Node(name)

    def add_edge(
        self,
        from_node: str,
        to_node: str,
        lead_time: float = 1.0,
        cost: float = 1.0,
        risk: float = 1.0,
    ) -> None:
        self.add_node(from_node)
        self.add_node(to_node)
        self.nodes[from_node].edges.append(Edge(to_node, lead_time, cost, risk))

    def neighbors(self, node: str) -> List[Edge]:
        return self.nodes[node].edges


def dijkstra_shortest_path(
    graph: SupplyChainGraph,
    start: str,
    goal: str,
    weight_fn: Optional[WeightFn] = None,
) -> PathResult:
    """Find the lowest-cost path from start to goal using a custom edge weight."""
    if weight_fn is None:
        weight_fn = lambda edge: edge.lead_time

    distances: Dict[str, float] = {node: math.inf for node in graph.nodes}
    parents: Dict[str, Optional[str]] = {node: None for node in graph.nodes}
    distances[start] = 0.0

    pq: List[Tuple[float, str]] = [(0.0, start)]
    visited: Set[str] = set()

    while pq:
        current_cost, current_node = heapq.heappop(pq)
        if current_node in visited:
            continue
        visited.add(current_node)

        if current_node == goal:
            break

        for edge in graph.neighbors(current_node):
            neighbor = edge.target
            edge_cost = weight_fn(edge)
            next_cost = current_cost + edge_cost

            if next_cost < distances[neighbor]:
                distances[neighbor] = next_cost
                parents[neighbor] = current_node
                heapq.heappush(pq, (next_cost, neighbor))

    path: List[str] = []
    node = goal
    while node is not None:
        path.append(node)
        node = parents[node]
    path.reverse()

    return PathResult(distances[goal], path)


def build_weight_function(objective_weights: Dict[str, float]) -> WeightFn:
    def weight(edge: Edge) -> float:
        return (
            edge.lead_time * objective_weights.get("lead_time", 0.0)
            + edge.cost * objective_weights.get("cost", 0.0)
            + edge.risk * objective_weights.get("risk", 0.0)
        )

    return weight


def recommend_alternate_sourcing(
    graph: SupplyChainGraph,
    suppliers: List[str],
    goal: str,
    objective_weights: Dict[str, float],
) -> Tuple[Optional[str], Optional[PathResult]]:
    """Return the supplier path with the lowest weighted score."""
    best_supplier: Optional[str] = None
    best_path_result: Optional[PathResult] = None
    weight_fn = build_weight_function(objective_weights)

    for supplier in suppliers:
        result = dijkstra_shortest_path(graph, supplier, goal, weight_fn)
        if math.isinf(result.total_cost):
            continue
        if best_path_result is None or result.total_cost < best_path_result.total_cost:
            best_path_result = result
            best_supplier = supplier

    return best_supplier, best_path_result


MATERIAL_SUBSTITUTION: Dict[str, List[str]] = {
    "AL6061": ["AL7075", "AL6082"],
    "COPPER_C101": ["COPPER_C110", "ALUMINUM_1350"],
    "LITHIUM_ION_CELL": ["LFP_CELL", "NMC_CELL"],
}

def suggest_material_substitution(original_material: str) -> List[str]:
    return MATERIAL_SUBSTITUTION.get(original_material, [])


def build_sample_graph() -> SupplyChainGraph:
    scm = SupplyChainGraph()
    scm.add_edge("S1", "H1", lead_time=2, cost=100, risk=0.1)
    scm.add_edge("S2", "H1", lead_time=3, cost=80, risk=0.6)
    scm.add_edge("S3", "H1", lead_time=5, cost=70, risk=0.9)
    scm.add_edge("H1", "P", lead_time=1, cost=20, risk=0.05)
    scm.add_edge("S2", "P", lead_time=4, cost=120, risk=0.4)
    scm.add_edge("S3", "P", lead_time=6, cost=110, risk=0.8)
    return scm


def load_graph_from_json(data: Dict[str, object]) -> SupplyChainGraph:
    graph = SupplyChainGraph()
    for edge in data.get("edges", []):
        if not isinstance(edge, dict):
            continue
        graph.add_edge(
            edge.get("from", ""),
            edge.get("to", ""),
            lead_time=float(edge.get("lead_time", 1.0)),
            cost=float(edge.get("cost", 1.0)),
            risk=float(edge.get("risk", 1.0)),
        )
    return graph


def run_supply_chain_analysis(
    graph: SupplyChainGraph,
    suppliers: List[str],
    goal: str,
    objective_weights: Dict[str, float],
    material_request: Optional[str] = None,
) -> Dict[str, object]:
    result: Dict[str, object] = {}
    if suppliers and goal:
        primary_supplier = suppliers[0]
        shortest_result = dijkstra_shortest_path(graph, primary_supplier, goal)
        result["shortest_path"] = {
            "supplier": primary_supplier,
            "goal": goal,
            "path": shortest_result.path,
            "score": shortest_result.total_cost,
        }
        best_supplier, best_path_result = recommend_alternate_sourcing(
            graph, suppliers, goal, objective_weights
        )
        result["best_alternate_sourcing"] = {
            "supplier": best_supplier,
            "path": best_path_result.path if best_path_result else [],
            "score": best_path_result.total_cost if best_path_result else None,
            "weights": objective_weights,
        }
    else:
        result["error"] = "suppliers and goal values are required"

    if material_request:
        result["material_substitution"] = {
            material_request: suggest_material_substitution(material_request)
        }

    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Supply chain optimizer CLI for production deployment"
    )
    parser.add_argument("--input", help="JSON input file path")
    parser.add_argument(
        "--suppliers",
        nargs="+",
        help="Supplier nodes used for routing when JSON input is absent",
    )
    parser.add_argument("--goal", help="Goal node name")
    parser.add_argument("--lead-time-weight", type=float, default=1.0)
    parser.add_argument("--cost-weight", type=float, default=0.0)
    parser.add_argument("--risk-weight", type=float, default=0.0)
    parser.add_argument("--material", help="Material name for substitution lookup")
    parser.add_argument(
        "--json-output",
        action="store_true",
        help="Print results in JSON format for automation",
    )
    parser.add_argument(
        "--output",
        help="Write command output to a file instead of stdout",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.input:
        try:
            if args.input == "-":
                data = json.load(sys.stdin)
            else:
                with open(args.input, encoding="utf-8") as handle:
                    data = json.load(handle)
        except Exception as exc:
            print(f"Failed to read input JSON: {exc}", file=sys.stderr)
            return 2
        graph = load_graph_from_json(data)
        suppliers = args.suppliers or data.get("suppliers", [])
        goal = args.goal or data.get("goal")
        if not any((args.lead_time_weight, args.cost_weight, args.risk_weight)):
            objective_weights = data.get(
                "objective_weights", {"lead_time": 1.0, "cost": 0.0, "risk": 0.0}
            )
        else:
            objective_weights = {
                "lead_time": args.lead_time_weight,
                "cost": args.cost_weight,
                "risk": args.risk_weight,
            }
    else:
        graph = build_sample_graph()
        suppliers = args.suppliers or ["S1", "S2", "S3"]
        goal = args.goal or "P"
        objective_weights = {
            "lead_time": args.lead_time_weight,
            "cost": args.cost_weight,
            "risk": args.risk_weight,
        }

    if not isinstance(suppliers, list):
        suppliers = [suppliers]

    analysis_result = run_supply_chain_analysis(
        graph,
        suppliers,
        goal,
        objective_weights,
        material_request=args.material,
    )

    if args.json_output:
        output_text = json.dumps(analysis_result, indent=2)
    else:
        if "error" in analysis_result:
            output_text = f"ERROR: {analysis_result['error']}"
            print(output_text, file=sys.stderr)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as handle:
                    handle.write(output_text)
            return 1

        lines = ["--- Supply Chain Optimization Results ---"]
        shortest = analysis_result["shortest_path"]
        lines.append(f"Shortest path from {shortest['supplier']} to {shortest['goal']}: {shortest['path']}")
        lines.append(f"Score: {shortest['score']}")
        alt = analysis_result["best_alternate_sourcing"]
        lines.append(f"Best alternate supplier: {alt['supplier']}")
        lines.append(f"Alternate path: {alt['path']}")
        lines.append(f"Weighted score: {alt['score']}")
        if args.material:
            substitution = analysis_result["material_substitution"]
            lines.append(f"Material substitution for {args.material}: {substitution[args.material]}")
        output_text = "\n".join(lines)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(output_text)
        except Exception as exc:
            print(f"Failed to write output file: {exc}", file=sys.stderr)
            return 3
    else:
        print(output_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
