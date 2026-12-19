import sys
from collections import Counter

from analyze import rows


def check(file):
    data = rows(file)
    print(file)

    def group(arm):
        return {
            (d["budget"], d["depth"], d["kind"], d["seed"]): d
            for d in data
            if d["arm"] == arm
        }

    a, b = group("base"), group("paced")
    assert len(a) == len(b) == 32 and a.keys() == b.keys()
    for key, x in a.items():
        y = b[key]
        for left, right in zip(x["requests"], y["requests"], strict=True):
            for k in ("i", "idx", "group", "arrival", "output"):
                assert left[k] == right[k]
        if key[2] == "text":
            assert x["requests"] == y["requests"]
    for t in (a, b):
        rr = [q for x in t.values() for q in x["requests"]]
        late = max(
            sum(
                q["arrival"] > r["arrival"] and q["admit"] < r["admit"]
                for q in x["requests"]
            )
            for x in t.values()
            for r in x["requests"]
        )
        assert len(rr) == 2732
        for r in rr:
            assert r["arrival"] <= r["admit"] <= r["first"] <= r["done"]
        print(
            next(iter(t.values()))["arm"],
            len(rr),
            "requests",
            dict(Counter(r["group"] for r in rr)),
            sum(len(x["miss"]) for x in t.values()),
            "ticks skipping at least one decode",
            sum(len(m[1]) for x in t.values() for m in x["miss"]),
            "request-tick misses",
            late,
            "max later admissions before a request",
        )
    print(
        "identical text-only admission, first token and completion ticks across four settings"
    )


if __name__ == "__main__":
    for f in sys.argv[1:]:
        check(f)
