"""Work out and write joystick layouts (*.diff.lua).

DCS stores only the differences from the module's own defaults. DCS also gives
every new joystick default axes, which is why a throttle or pedals often end up
rolling the aircraft too. This code removes those doubles.
"""
import copy

from .modules import find_roles

FILTER = {"curvature": {1: 0}, "deadzone": 0, "hardwareDetent": False, "hardwareDetentAB": 0, "hardwareDetentMax": 0,
          "invert": False, "saturationX": 1, "saturationY": 1, "slider": False}


def make_filter(src=None, flip=False):
    f = copy.deepcopy(FILTER)
    for k, v in (src or {}).items():
        if k in f:
            f[k] = v
    c = f["curvature"]
    if isinstance(c, (int, float)):
        f["curvature"] = {1: c}
    elif isinstance(c, list):
        f["curvature"] = {i + 1: x for i, x in enumerate(c)}
    if flip:
        f["invert"] = not f["invert"]
    return f


def combo_id(c):
    return (c["key"],) + tuple(sorted((c.get("reformers") or {}).values()))


def rows(d, k):
    return list((d.get(k) or {}).values()) if d else []


def effective(base, diff):
    """The bindings DCS would really use: module defaults plus the user's file."""
    diff = diff or {}
    added, removed, mentioned = {}, {}, set()
    for h, d in diff.items():
        for c in rows(d, "added"):
            added[combo_id(c)] = h
        for c in rows(d, "removed"):
            removed[combo_id(c)] = h
        for k in ("added", "removed", "changed"):
            mentioned |= {combo_id(c) for c in rows(d, k)}
    out = {}
    for h, cmd in base.items():
        combos = list(cmd["combos"])
        # DCS keeps a default if the same key was moved elsewhere without being removed here
        updated = any((combo_id(c) in added or combo_id(c) in removed)
                      and h not in (added.get(combo_id(c)), removed.get(combo_id(c))) for c in combos)
        if not updated:
            combos = [c for c in combos if combo_id(c) not in mentioned]
        d = diff.get(h)
        gone = {combo_id(c) for c in rows(d, "removed")}
        combos = [c for c in combos if combo_id(c) not in gone]
        for c in rows(d, "added") + rows(d, "changed"):
            if combo_id(c) not in {combo_id(x) for x in combos}:
                combos.append(c)
        if combos:
            out[h] = combos
    return out


def merge(base, old, wanted, clear=()):
    """New diff for one device. wanted = {hash: [combo]}; clear = hashes to empty.

    Returns (diff, conflicts). Combos that use a modifier key are kept as they were.
    """
    old = copy.deepcopy(old or {})
    now = effective(base, old)
    used = {combo_id(c): h for h, cs in wanted.items() for c in cs}
    final, conflicts = {}, []
    for h in set(base) | set(now):
        cur = now.get(h, [])
        if h in wanted or h in clear:
            cs = list(wanted.get(h, []))
            final[h] = cs + [c for c in cur if c.get("reformers") and combo_id(c) not in {combo_id(x) for x in cs}]
        else:
            final[h] = [c for c in cur if used.get(combo_id(c), h) == h]
            conflicts += [(h, c["key"]) for c in cur if used.get(combo_id(c), h) != h]
    out = {h: d for h, d in old.items() if h not in base}   # ids we do not know: leave alone
    for h, cs in final.items():
        b = {combo_id(c): c for c in base[h]["combos"]}
        have = {combo_id(c) for c in cs}
        d = {}
        add = [c for c in cs if combo_id(c) not in b]
        chg = [c for k in b for c in cs if combo_id(c) == k and make_filter(c.get("filter")) != make_filter(b[k].get("filter"))]
        rem = [c for k, c in b.items() if k not in have]
        for k, v in (("added", add), ("changed", chg), ("removed", rem)):
            if v:
                d[k] = {i + 1: c for i, c in enumerate(v)}
        if d:
            d["name"] = base[h]["name"]
            out[h] = d
    return out, conflicts


def module_kind(axis):
    return "helicopter" if "collective" in find_roles(axis) else "plane"


def plan_roles(axis, profile, use):
    """Decide which of the user's levers drives which axis: {hash: (source, flip)}, [notes].

    use: 'collective', 'throttle' or 'both'.
    """
    roles, src, notes = find_roles(axis), profile.get("axes", {}), []
    out = {}

    def put(role, source, flip=False):
        if role in roles and src.get(source):
            h, sure = roles[role]
            out[h] = (source, flip)
            if not sure:
                notes.append(f"'{axis[h]['name']}' was recognised by its name. Check it once in DCS.")
            return True
        return False

    for r in ("pitch", "roll", "rudder"):
        put(r, r)
    if not (put("brake_left", "brake_left") | put("brake_right", "brake_right")):
        put("brake", "brake_left") or put("brake", "brake_right")

    if "collective" in roles:
        # Helicopter. The collective lever makes lift; the throttle is only engine rpm.
        if use == "throttle":
            put("collective", "throttle", bool(profile.get("flip_throttle_heli")))
            notes.append("Your throttle works as the collective. The engine throttle stays on its button or mouse control.")
        else:
            if not put("collective", "collective"):
                notes.append("No collective lever is set up yet, so the collective axis was left alone.")
            if use == "both":
                done = put("thrust_left", "throttle") | put("thrust_right", "throttle_right") or put("thrust", "throttle")
                notes.append("Your collective gives lift and your throttle runs the engine throttle." if done else
                             "This helicopter has no engine throttle axis, so your throttle stays free.")
        return out, notes

    lever = "collective" if use == "collective" else "throttle"
    if lever == "throttle" and src.get("throttle_right") and "thrust_left" in roles and "thrust_right" in roles:
        put("thrust_left", "throttle")
        put("thrust_right", "throttle_right")
    elif not put("thrust", lever):
        put("thrust_left", lever)
        put("thrust_right", lever)
    if use == "collective":
        notes.append("Your collective works as the throttle.")
    if use == "both":
        if put("nozzle", "collective"):
            notes.append("Your throttle is the throttle and your collective turns the nozzles.")
        else:
            notes.append("Your throttle is the throttle. The collective stays free: two levers on one axis fight each other.")
    return out, notes


def plan_device(axis, profile, use, device, old):
    """New axisDiffs for one device in one module, with a readable list of changes."""
    roles, src = find_roles(axis), profile.get("axes", {})
    chosen, notes = plan_roles(axis, profile, use)
    wanted = {}
    for h, (source, flip) in chosen.items():
        s = src[source]
        if s["device"] == device:
            wanted.setdefault(h, []).append({"key": s["key"], "filter": make_filter(s.get("filter"), flip)})
    # an axis we set on one device must be empty on all the others
    clear = set(chosen)
    # and all lift/thrust axes are ours once one of them is set
    power = {"thrust", "thrust_left", "thrust_right", "collective"}
    if any(roles[r][0] in chosen for r in power & set(roles)):
        clear |= {roles[r][0] for r in power & set(roles) if roles[r][1] or roles[r][0] in chosen}
    # going from 'both' to one lever: free the engine throttle we set earlier
    now, mine = effective(axis, old), {s["key"] for n, s in src.items() if s and s["device"] == device and
                                       n in ("throttle", "throttle_right", "collective")}
    for r in power & set(roles):
        if any(c["key"] in mine and not c.get("reformers") for c in now.get(roles[r][0], [])) and chosen:
            clear.add(roles[r][0])
    new, conflicts = merge(axis, old, wanted, clear)
    before, after = effective(axis, old), effective(axis, new)
    changes = []
    for h, cmd in axis.items():
        b, a = before.get(h, []), after.get(h, [])
        if {combo_id(c): make_filter(c.get("filter")) for c in b} != {combo_id(c): make_filter(c.get("filter")) for c in a}:
            changes.append({"axis": cmd["name"], "before": [show(c) for c in b], "after": [show(c) for c in a],
                            "conflict": any(h == x for x, _ in conflicts)})
    return new, changes, notes


def show(c):
    f = make_filter(c.get("filter"))
    s = " + ".join(list((c.get("reformers") or {}).values()) + [c["key"]])
    extra = []
    if f["invert"]:
        extra.append("reversed")
    if f["curvature"].get(1) and len(f["curvature"]) == 1:
        extra.append(f"curve {round(f['curvature'][1] * 100)}")
    if f["deadzone"]:
        extra.append(f"deadzone {round(f['deadzone'] * 100)}")
    return s + (f" ({', '.join(extra)})" if extra else "")
