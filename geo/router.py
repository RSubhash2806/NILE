import networkx as nx
import osmnx as ox

def compute_route(G, origin_lat, origin_lon, dest_lat, dest_lon):
    """
    Compute shortest driving route.
    Returns distance in km.
    """

    orig_node = ox.nearest_nodes(G, origin_lon, origin_lat)
    dest_node = ox.nearest_nodes(G, dest_lon, dest_lat)

    route = nx.shortest_path(G, orig_node, dest_node, weight="length")

    edge_lengths = [
        G[u][v][0]["length"]
        for u, v in zip(route[:-1], route[1:])
    ]

    total_meters = sum(edge_lengths)

    distance_km = total_meters / 1000

    return {
        "distance_km": round(distance_km, 2),
        "route_nodes": route
    }
