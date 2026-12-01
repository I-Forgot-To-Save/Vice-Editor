"""Bounded, per-snapshot history of immutable staged block bytes."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Change:
    label: str
    before: dict
    after: dict

class History:
    def __init__(self, limit=40, byte_limit=64*1024*1024):
        self.limit=limit
        self.byte_limit=byte_limit
        self.past=[]
        self.future=[]

    def record(self, label, before, after):
        if before==after:
            return False
        self.past.append(Change(label,dict(before),dict(after)))
        self.future.clear()
        while len(self.past)>self.limit or (self.past and sum(len(v) for c in self.past for state in (c.before,c.after) for v in state.values())>self.byte_limit):
            self.past.pop(0)
        return True

    def undo(self, save):
        if not self.past:return None
        c=self.past[-1]
        if save.edits!=c.after:raise ValueError('Change history is out of sync')
        self.past.pop();self.future.append(c);save.edits=dict(c.before)
        return c.label

    def redo(self, save):
        if not self.future:return None
        c=self.future[-1]
        if save.edits!=c.before:raise ValueError('Change history is out of sync')
        self.future.pop();self.past.append(c);save.edits=dict(c.after)
        return c.label
