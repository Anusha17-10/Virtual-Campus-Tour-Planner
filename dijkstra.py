import heapq
import json
from pathlib import Path


def load_graph(json_path="campus_graph.json", accessible_only=False):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in data["nodes"]}
    adj = {node_id: [] for node_id in nodes}

    for edge in data["edges"]:
        if accessible_only and not edge.get("accessible", True):
            continue
        u, v, w = edge["from"], edge["to"], edge["distance"]
        adj[u].append((v, w))
        adj[v].append((u, w))

    return nodes, adj


def dijkstra(nodes, adj, start_id, end_id):
    distances = {node_id: float("inf") for node_id in nodes}
    previous = {node_id: None for node_id in nodes}
    distances[start_id] = 0
    pq = [(0, start_id)]

    while pq:
        current_dist, current_node = heapq.heappop(pq)
        if current_dist > distances[current_node]:
            continue
        if current_node == end_id:
            break

        for neighbor, weight in adj[current_node]:
            new_dist = current_dist + weight
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                previous[neighbor] = current_node
                heapq.heappush(pq, (new_dist, neighbor))

    if distances[end_id] == float("inf"):
        return None, None

    path = []
    curr = end_id
    while curr is not None:
        path.append(curr)
        curr = previous[curr]
    path.reverse()
    return distances[end_id], path


def format_path(nodes, path):
    return " -> ".join(f"{nodes[nid]['name']} ({nid})" for nid in path)


if __name__ == "__main__":
    start, end = "N2", "N4"  # Admin Block to Learning Center-1

    nodes_all, adj_all = load_graph(accessible_only=False)
    dist_all, path_all = dijkstra(nodes_all, adj_all, start, end)
    print("Standard shortest route:")
    print(" ", format_path(nodes_all, path_all), f"| {dist_all} m")

    nodes_acc, adj_acc = load_graph(accessible_only=True)
    dist_acc, path_acc = dijkstra(nodes_acc, adj_acc, start, end)
    print("Accessible route:")
    if path_acc:
        print(" ", format_path(nodes_acc, path_acc), f"| {dist_acc} m")
    else:
        print("  No accessible route found.")