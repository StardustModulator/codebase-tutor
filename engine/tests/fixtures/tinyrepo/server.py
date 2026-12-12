from commands import dispatch
from store import Store


def serve(lines):
    store = Store()
    return [dispatch(store, line) for line in lines]
