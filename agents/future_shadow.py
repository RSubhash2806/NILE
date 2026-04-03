def evaluate(action):
    if action["name"] == "cab":
        return 0.3, "Encourages stress spending"
    return 0, None
