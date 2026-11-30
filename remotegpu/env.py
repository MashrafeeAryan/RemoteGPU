import os


def library_environment(directory, updates, base=None):
    environment = dict(os.environ if base is None else base)
    existing = environment.get("LD_LIBRARY_PATH")
    environment["LD_LIBRARY_PATH"] = str(directory) + (f":{existing}" if existing else "")
    environment.update(updates)
    return environment
