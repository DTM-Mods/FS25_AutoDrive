"""Runs all offline tests outside the game (needs: pip install lupa).

The mod code is loaded into lupa's Lua 5.1 runtime (the game's Lua) with stubs for the game API, see stubs.lua.
The tests name the requirements of docs/specs they check.

usage: python tools/tests/run_all.py [seeds]   (default 100 random runs)
"""
import os
import subprocess
import sys
import time

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*args):
    start = time.time()
    result = subprocess.run([sys.executable, "-B", *args], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    output = (result.stdout + result.stderr).strip()
    last_line = output.splitlines()[-1] if output else ""
    status = "ok  " if result.returncode == 0 else "FAIL"
    print("%s %-28s %5.1fs  %s" % (status, " ".join(args), time.time() - start, last_line))
    if result.returncode != 0:
        print(output)
    return result.returncode == 0


def main():
    seeds = sys.argv[1] if len(sys.argv) > 1 else "100"
    long_runs = (
        "import run_undo_test as t\n"
        "n = sum(t.run(s, n_wp=30, n_ops=260) for s in range(1000, 1003))\n"
        "print('OK: long runs past the 100 step limit, %d edits' % n)\n"
    )
    results = [
        run("run_undo_test.py", seeds),
        run("-c", long_runs),
        run("test_extra.py"),
        run("test_new.py"),
        run("test_fieldpoints.py"),
        run("test_log.py"),
        run("test_routecheck.py"),
        run("test_tidy.py"),
        run("test_features.py"),
        run("test_statistics.py"),
        run("test_more.py"),
        run("test_bestprice.py"),
        run("test_unloadfilter.py"),
        run("test_zones_load_map.py"),
        run("test_waypointpanel.py"),
        run("test_actor_deferred.py"),
        run("test_drag_ground.py"),
        run("test_groundunload.py"),
        run("test_unloader_escape.py"),
        run("test_fill_levels.py"),
        run("test_ticker.py"),
        run("test_diagnostics.py"),
        run("test_catch_combine_reasons.py"),
        run("test_drive_through.py"),
        run("test_motor_off.py"),
        run("test_overdrive_settings.py"),
        run("test_strapped_load.py"),
        run("test_node_selection.py"),
        run("test_route_markers.py"),
        run("test_pipe_z_offset.py"),
        run("test_pipe_side.py"),
        run("test_refuel_choice.py"),
        run("test_pipe_no_crop.py"),
        run("test_hud_style.py"),
        run("test_harvester_finished.py"),
        run("test_go_around.py"),
        run("test_end_of_row_wait.py"),
        run("test_unloader_sim.py"),
        run("test_catch_front_safety.py"),
        run("test_catch_chase_side.py"),
        run("test_pathfinder_clean_start.py"),
        run("test_unloader_approach.py"),
        run("test_folders.py"),
        run("test_keys_package.py"),
        run("test_unloader_rules.py"),
        run("test_overdrive_wiring.py"),
        run("test_fleet_gui.py"),
        run("test_field_extras.py"),
    ]
    if not all(results):
        sys.exit(1)
    print("all tests passed")


if __name__ == "__main__":
    main()
