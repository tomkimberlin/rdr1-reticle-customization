"""Tiny deterministic interpreter for the AVM1 subset in this UI test.

It evaluates the *assembled programs*, with explicit native method adapters
for frame selection and tint. It cannot validate the game's renderer,
input routing, or runtime scheduling.
"""

from struct import unpack_from
from collections import Counter

from avmread import listing


class Program:
    def __init__(self, b, pool, start=None, stop=None):
        self.ops, self.counts = {}, Counter()
        self.start = start or pool + 3 + unpack_from("<H", b, pool + 1)[0]
        self.stop = stop
        for pc, op, args, raw, end in listing(b, pool):
            if stop and pc >= stop:
                break
            if pc < self.start:
                continue
            if op in (0x9D, 0x99):
                args = end + unpack_from("<h", raw)[0]
            elif op == 0x87:
                args = raw[0]
                assert args <= 3
            elif op == 0x96:
                args = [
                    (int(x[3:]),)
                    if isinstance(x, str) and x.startswith("reg") and x[3:].isdecimal()
                    else x
                    for x in args
                ]
            self.ops[pc] = op, args, end
        assert self.ops
        for op, args, _ in self.ops.values():
            if op in (0x9D, 0x99):
                assert args == stop or args in self.ops

    def run(self, scope):
        stack, reg, writes = [], [None] * 4, []
        pc = self.start
        pop, push = stack.pop, stack.append
        for count in range(3000):
            if pc == self.stop:
                break
            self.counts[pc] += 1
            op, a, pc = self.ops[pc]
            if op == 0:
                break
            if op == 0x96:
                for v in a:
                    push(reg[v[0]] if isinstance(v, tuple) else v)
            elif op == 0x1C:
                push(scope[pop()])
            elif op == 0x4E:
                k, obj = pop(), pop()
                push(obj.get(k) if obj is not None else None)
            elif op == 0x4F:
                v, k, obj = pop(), pop(), pop()
                assert obj is not None
                obj[k] = v
                writes.append((obj, k, v))
            elif op == 0x87:
                reg[a] = stack[-1]
            elif op == 0x17:
                pop()
            elif op == 0x18:
                push(int(pop()))
            elif op == 0x49:
                push(pop() == pop())
            elif op == 0x12:
                v = pop()
                push(False if isinstance(v, dict) else not v)
            elif op == 0x9D:
                if pop():
                    pc = a
            elif op == 0x99:
                pc = a
            elif op == 0x52:
                fun, obj, n = pop(), pop(), pop()
                params = [pop() for _ in range(n)]
                if fun == "attachMovie":
                    symbol, name, depth = params
                    assert obj is scope["this"]["rrScene"] and symbol == "text_item_L"
                    assert name not in obj and name in ("rrRead2", "rrRead3", "rrRead6")
                    assert depth == int(name[-1])+1
                    if not scope.get("unlinked"):
                        obj[name] = {"slot":{}}
                        writes.append((obj, name, obj[name]))
                elif fun == "gotoAndStop":
                    assert n == 1 and params[0] in range(1, 92)
                    obj["frame"] = params[0]
                    writes.append((obj, "frame", params[0]))
                else:
                    assert fun == "assignColor" and obj is scope["_global"] and n == 2
                    dest, rgb = params
                    dest["tint"] = rgb
                    writes.append((dest, "tint", rgb))
                push(None)
            elif op in (0x48, 0x67, 0x47, 0xB, 0xC, 0xD):
                b, x = pop(), pop()
                if op in (0x48, 0x67):
                    push(
                        False
                        if x is None or b is None
                        else (x < b if op == 0x48 else x > b)
                    )
                elif op == 0x47:
                    push(
                        str(x) + str(b)
                        if isinstance(x, str) or isinstance(b, str)
                        else x + b
                    )
                elif op == 0xB:
                    push(x - b)
                elif op == 0xC:
                    push(x * b)
                elif op == 0xD:
                    push(x / b)
            else:
                raise ValueError(hex(op))
        else:
            raise RuntimeError("Unbounded UI event")
        assert not stack
        return writes, count + 1

    def coverage(self, what):
        print(what, "visited", len(self.counts), "of", len(self.ops), "instructions")
        assert self.counts.keys() == self.ops.keys(), (
            self.ops.keys() - self.counts.keys()
        )
