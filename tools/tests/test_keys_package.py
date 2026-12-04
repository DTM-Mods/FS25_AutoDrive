"""Key bindings (the defaults in modDesc, a name in every language, wired), modDesc's title, author, description and
version, and the build: the full version stamped into the HUD, the scripts joined into bundles within GIANTS' limits."""
import glob
import importlib.util
import os
import re
import xml.etree.ElementTree as ET

MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(*parts):
    return open(os.path.join(MOD, *parts), encoding="utf-8").read().replace("\r\n", "\n")


desc = ET.parse(os.path.join(MOD, "modDesc.xml")).getroot()

# --- keys
DEFAULTS = {
    "ADUndo": "KEY_lctrl KEY_z", "ADRedo": "KEY_lctrl KEY_y", "ADUndoPreview": "KEY_lalt KEY_z", "ADMoveNode": "KEY_lshift",
    "ADTidyEven": "KEY_lctrl KEY_lalt KEY_j", "ADTidyStraighten": "KEY_lctrl KEY_lalt KEY_k", "ADTidySmooth": "KEY_lctrl KEY_lalt KEY_u",
    "ADRouteCheck": "KEY_lctrl KEY_lalt KEY_n", "ADFleet": "KEY_lctrl KEY_lalt KEY_i",
    "ADActionWait": "KEY_lctrl KEY_lalt KEY_w", "ADActionHorn": "KEY_lctrl KEY_lalt KEY_h", "ADActionLights": "KEY_lctrl KEY_lalt KEY_l",
    "ADActionUnlock": "KEY_lctrl KEY_lalt KEY_b", "ADZone15": "KEY_lctrl KEY_lalt KEY_1", "ADZone30": "KEY_lctrl KEY_lalt KEY_2",
    "ADZone50": "KEY_lctrl KEY_lalt KEY_3", "ADZoneOff": "KEY_lctrl KEY_lalt KEY_0", "ADUnloadProducts": "KEY_lctrl KEY_lalt KEY_f",
    "ADLoadProducts": "KEY_lctrl KEY_lalt KEY_g", "ADRoutePreview": "KEY_lctrl KEY_lalt KEY_p",
}
actions = {a.get("name") for a in desc.iter("action")}
bindings = {b.get("action"): b.find("binding").get("input") for b in desc.iter("actionBinding")}
for action, keys in DEFAULTS.items():
    # KEY-001 the default key of every Overdrive action
    assert bindings.get(action) == keys, (action, bindings.get(action), keys)
    # KEY-010 declared in modDesc
    assert action in actions, action
langs = glob.glob(os.path.join(MOD, "translations", "translation_*.xml"))
assert len(langs) == 18
for path in langs:
    texts = {e.get("name"): e.get("text") for e in ET.parse(path).getroot().iter("text")}
    for action in DEFAULTS:
        # KEY-010 a name in the control settings in every language
        assert texts.get("input_" + action), (path, action)
inputs = read("scripts", "Manager", "InputManager.lua")
spec = read("scripts", "Specialization.lua")
for action in DEFAULTS:
    if action in ("ADMoveNode", "ADUndoPreview"):
        # KEY-010 held keys registered on the vehicle
        assert 'InputBinding.registerActionEvent(g_inputBinding, "%s", self' % action in spec, action
    else:
        # KEY-010 handled by the input manager
        assert re.search(r'\{"%s", "input_\w+", (true|false), (true|false)\}' % action, inputs), action

# --- modDesc
# PKG-001 the title and the author; still FS25_AutoDrive (no other mod name in the description's links)
assert desc.find("title/en").text.strip() == "AutoDrive Overdrive"
assert desc.findtext("author").strip() == "DTM Mods, Fennell (based on AutoDrive by the AutoDrive Team)"
assert "github.com/DTM-Mods/FS25_AutoDrive" in desc.find("description/en").text
en = desc.find("description/en").text.strip()
# PKG-002 the Overdrive summary first, AutoDrive's own description kept
assert en.startswith("AutoDrive Overdrive: AutoDrive with undo and redo in the route editor"), en[:80]
for part in ("target sub folders", "waypoint panel", "route check", "fleet overview", "best price unloading",
             "work times per vehicle", "combine unloaders", "their own tab", "This mod can be used to create a network of routes"):
    assert part in en, part
version = desc.findtext("version").strip()
# PKG-003 the modDesc version is the AutoDrive version it is based on
assert version == "3.0.1.4", version
assert re.search(r'^AutoDrive\.version = "%s"' % re.escape(version), read("scripts", "AutoDrive.lua"), re.M)

# --- the build (in memory, nothing is written)
spec_ = importlib.util.spec_from_file_location("build_mod", os.path.join(MOD, "tools", "build_mod.py"))
build = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(build)
stamped = build.stamp_version("scripts/AutoDrive.lua", read("scripts", "AutoDrive.lua"), "3.0.1.4-od.99")
# PKG-010 the full version stamped into AutoDrive.version, only in that file
assert 'AutoDrive.version = "3.0.1.4-od.99"' in stamped
assert build.stamp_version("scripts/Hud.lua", "x", "3.0.1.4-od.99") == "x"
# PKG-010 a version that does not start with the modDesc version is refused
assert 'args.version.split("-")[0] != mod_version' in read("tools", "build_mod.py")
register, bundles, bundled, line_map = build.bundle("3.0.1.4-od.99")
reg_src = read("register.lua")
sourced = re.findall(r'source\(Utils\.getFilename\("(scripts/[^"]+\.lua)"', reg_src)
kept = build.specialization_files(reg_src)
order = [name for b in sorted(bundles, key=lambda n: int(re.search(r"(\d+)", n).group(1))) for name in re.findall(r"-- ===== (scripts/[^ ]+) =====", bundles[b])]
# PKG-011 every script register.lua sources is in a bundle, in the same order, except the specializations
assert order == [n for n in sourced if n not in kept], "bundle order differs from register.lua"
assert kept and all(n not in bundled for n in kept)
for name, source in bundles.items():
    # PKG-011 each script in its own do ... end block, each bundle under 450 KB and so under 0.5 MB
    assert re.fullmatch(r"scripts/OverdriveBundle\d+\.lua", name), name
    assert len(source.encode("utf-8")) <= 450 * 1024, (name, len(source))
    assert source.count("\ndo\n") == source.count("-- ===== scripts/"), name
# PKG-011 the zip's register.lua loads the bundles one after another and no bundled script
assert [l for l in re.findall(r'"(scripts/OverdriveBundle\d+\.lua)"', register)] == sorted(bundles, key=lambda n: int(re.search(r"(\d+)", n).group(1)))
assert not any(('"%s"' % n) in register for n in bundled)
shipped = [p for p in build.files()] if hasattr(build, "files") else []
# PKG-011 the zip stays under 128 files
assert shipped and len(shipped) - len(bundled) + len(bundles) <= 128, len(shipped)
# PKG-010 the stamp is applied to the bundled scripts and to the files copied into the zip as they are
assert "stamp_version(name, read(os.path.join(ROOT, name)), version)" in read("tools", "build_mod.py")
assert "stamp_version(name, read(full), args.version)" in read("tools", "build_mod.py")
for name in sourced:
    # PKG-012 every script register.lua loads exists, each once
    assert os.path.isfile(os.path.join(MOD, name)), name
assert len(sourced) == len(set(sourced))

# PKG-020 no shipped Lua script calls pcall or xpcall (comments don't count)
calls = []
for folder, _, files in os.walk(MOD):
    if os.sep + "tools" in folder or os.sep + ".git" in folder:
        continue
    for f in files:
        if f.endswith(".lua"):
            path = os.path.join(folder, f)
            for number, line in enumerate(read(path).splitlines(), 1):
                code = line.split("--", 1)[0]
                if re.search(r"\bx?pcall\s*\(", code):
                    calls.append("%s:%d" % (os.path.relpath(path, MOD), number))
assert calls == [], calls

print("OK: key bindings (20 defaults, declared, named in 18 languages, wired); modDesc title, author, description, "
      "version; build: version stamp, bundles in register order within the limits")
