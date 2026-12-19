"""Bind one experimental policy before loading the edge-test defaults."""

import sys
from importlib import import_module

import replay7

if __name__ == "__main__":
    policy = import_module("pacing" + sys.argv[1])
    replay7.PacedAsync = policy.PacedAsync
    replay7.PacedSync = policy.PacedSync
    if sys.argv[2] == "replay":
        replay7.main()
    elif sys.argv[2] == "edges":
        import_module("edges7").main()
    else:
        raise ValueError("expected replay or edges")
