#!/usr/bin/env python3
"""model_check - State machine model checker."""
import argparse, json, sys
from collections import deque

class StateMachine:
    def __init__(self):
        self.states = {}; self.transitions = []; self.initial = None
    def add_state(self, name, labels=None):
        self.states[name] = set(labels or [])
    def add_transition(self, src, dst, action=None):
        self.transitions.append((src, dst, action))
    def successors(self, state):
        return [(dst, act) for src, dst, act in self.transitions if src == state]

def check_reachable(sm, target_label):
    visited = set(); q = deque([sm.initial])
    while q:
        s = q.popleft()
        if s in visited: continue
        visited.add(s)
        if target_label in sm.states.get(s, set()):
            return True, s
        for dst, _ in sm.successors(s): q.append(dst)
    return False, None

def check_deadlock(sm):
    visited = set(); q = deque([sm.initial]); deadlocks = []
    while q:
        s = q.popleft()
        if s in visited: continue
        visited.add(s)
        succs = sm.successors(s)
        if not succs: deadlocks.append(s)
        for dst, _ in succs: q.append(dst)
    return deadlocks

def check_invariant(sm, prop_label):
    visited = set(); q = deque([sm.initial])
    while q:
        s = q.popleft()
        if s in visited: continue
        visited.add(s)
        if prop_label not in sm.states.get(s, set()):
            return False, s
        for dst, _ in sm.successors(s): q.append(dst)
    return True, None

def check_cycle(sm, bad_label):
    """Check if there's a cycle through states with bad_label (liveness violation)."""
    def dfs(state, path, visited):
        if state in path:
            cycle = path[path.index(state):]
            if any(bad_label in sm.states.get(s, set()) for s in cycle):
                return cycle
            return None
        if state in visited: return None
        visited.add(state); path.append(state)
        for dst, _ in sm.successors(state):
            result = dfs(dst, path, visited)
            if result: return result
        path.pop(); return None
    return dfs(sm.initial, [], set())

def main():
    p = argparse.ArgumentParser(description="Model checker")
    p.add_argument("--demo", action="store_true", default=True)
    a = p.parse_args()
    sm = StateMachine()
    sm.add_state("idle", ["safe"]); sm.add_state("requesting", ["safe"])
    sm.add_state("critical", ["safe","critical"]); sm.add_state("error", ["unsafe"])
    sm.add_transition("idle", "requesting", "request")
    sm.add_transition("requesting", "critical", "grant")
    sm.add_transition("critical", "idle", "release")
    sm.add_transition("requesting", "error", "timeout")
    sm.initial = "idle"
    print("Mutex Protocol Model")
    print(f"States: {list(sm.states.keys())}")
    print(f"Transitions: {len(sm.transitions)}\n")
    reach, where = check_reachable(sm, "critical")
    print(f"Reachability (critical): {reach} (at {where})")
    reach, where = check_reachable(sm, "unsafe")
    print(f"Reachability (unsafe): {reach} (at {where})")
    ok, violation = check_invariant(sm, "safe")
    print(f"Invariant (always safe): {ok}" + (f" violated at {violation}" if not ok else ""))
    deadlocks = check_deadlock(sm)
    print(f"Deadlock-free: {len(deadlocks)==0}" + (f" deadlocks at {deadlocks}" if deadlocks else ""))

if __name__ == "__main__": main()
