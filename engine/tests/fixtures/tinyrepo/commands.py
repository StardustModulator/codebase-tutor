def dispatch(store, line):
    parts = line.split()
    name = parts[0].upper()
    if name == "GET":
        return store.get(parts[1])
    if name == "SET":
        store.set(parts[1], parts[2])
        return "OK"
    return "ERR unknown command"
