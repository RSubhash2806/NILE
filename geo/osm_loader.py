import os
import osmnx as ox

def load_graph(center_lat, center_lon, radius_m=10000):

    cache_file = f"cached_graph_{radius_m}.graphml"

    if os.path.exists(cache_file):
        print("Loading graph from cache...")
        G = ox.load_graphml(cache_file)
        print("Graph loaded from cache.")
        return G

    print("Downloading OSM graph...")

    G = ox.graph_from_point(
        (center_lat, center_lon),
        dist=radius_m,
        network_type="drive"
    )

    ox.save_graphml(G, cache_file)
    print("Graph saved to cache.")

    return G
