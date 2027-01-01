extends SceneTree
## OpenGrimdark-XR — Headless Godot 4.7.1 simulation & parity verification suite.
## Run with: Godot_v4.7.1-stable_win64_console.exe --headless --xr-mode off --path godot_xr -s res://tests/test_simulation.gd

func _init() -> void:
	var errors: Array[String] = []
	print("=== Godot 4.7.1 Headless Simulation Test ===")

	# 1. Load main scene & instantiate
	var packed: PackedScene = load("res://scenes/main_tabletop_xr.tscn")
	if packed == null:
		printerr("FAIL: could not load res://scenes/main_tabletop_xr.tscn")
		quit(1)
		return
	var scene := packed.instantiate()
	if not ("unit_nodes" in scene):
		printerr("FAIL: tabletop_xr.gd failed to attach/compile")
		quit(1)
		return
	root.add_child(scene)

	# 2. Wait one frame for _ready() — default landscape is Red-Forge 30x22" (14 units, 16 terrain, 1:1 MR scale)
	await process_frame
	print("Default Red-Forge landscape: units=%d terrain=%d scale=%.2f" % [scene.unit_nodes.size(), scene.terrain_boxes.size(), scene.board_scale])
	if scene.unit_nodes.size() != 14 or scene.terrain_boxes.size() != 16 or absf(scene.board_scale - 1.0) > 0.01:
		errors.append("Red-Forge default failed: units=%d terrain=%d scale=%.2f" % [scene.unit_nodes.size(), scene.terrain_boxes.size(), scene.board_scale])

	# Switch to sample_army.json (60x44") for 18-duel 3-way parity check
	scene.load_landscape("res://data/sample_army.json")
	await process_frame

	# 3. Verify army & terrain spawned
	var units_count: int = scene.unit_nodes.size()
	var terrain_count: int = scene.terrain_boxes.size()
	print("Spawned: units=%d terrain=%d" % [units_count, terrain_count])
	if units_count != 6:
		errors.append("Expected 6 units, got %d" % units_count)
	if terrain_count != 7:
		errors.append("Expected 7 terrain pieces, got %d" % terrain_count)

	# 4. Verify VR raycast hitboxes exist on all miniatures
	var hitboxes := 0
	for uid in scene.unit_nodes.keys():
		var holder: Node3D = scene.unit_nodes[uid]["node"]
		for ch in holder.get_children():
			if ch is StaticBody3D and ch.has_meta("unit_id"):
				hitboxes += 1
	print("VR hitboxes: %d / %d" % [hitboxes, units_count])
	if hitboxes != units_count:
		errors.append("Expected %d hitboxes, got %d" % [units_count, hitboxes])

	# 5. Dump all 18 cross-faction LoS + distance + Mathhammer values for cross-check against Python
	var lines: Array[String] = []
	var rows: Array[Dictionary] = []
	for att_id in scene.unit_order:
		for def_id in scene.unit_order:
			var att: Dictionary = scene.unit_nodes[att_id]["data"]
			var def: Dictionary = scene.unit_nodes[def_id]["data"]
			if String(att["faction"]) == String(def["faction"]):
				continue
			var ax := float(att["x"])
			var az := float(att["z"])
			var dx := float(def["x"])
			var dz := float(def["z"])
			var dist := Vector2(ax - dx, az - dz).length()
			var blocked: bool = scene._seg_blocked(ax, az, dx, dz)
			var mh: Dictionary = preload("res://scripts/mathhammer.gd").compute_expected(att, def)
			rows.append({
				"attacker": att_id,
				"defender": def_id,
				"distance_in": snapped(dist, 0.001),
				"los_blocked": blocked,
				"expected_damage": snapped(float(mh["expected_damage"]), 0.0001),
				"expected_kills": snapped(float(mh["expected_kills"]), 0.0001),
			})
	var out_f := FileAccess.open("res://../data/sim_godot_crosscheck.json", FileAccess.WRITE)
	out_f.store_string(JSON.stringify(rows, "  ") + "\n")
	out_f.close()
	print("Wrote 18 matchups to data/sim_godot_crosscheck.json (count=%d)" % rows.size())
	if rows.size() != 18:
		errors.append("Expected 18 matchups, got %d" % rows.size())

	# 6. Simulate VR miniature move (behind pillar vs clear open lane)
	scene.selected_unit_id = "a1"
	scene.target_unit_id = "b1"
	# Clear straight lane along z = 4 (north of all ruins)
	scene.unit_nodes["a1"]["data"]["x"] = 10.0
	scene.unit_nodes["a1"]["data"]["z"] = 4.0
	scene.unit_nodes["b1"]["data"]["x"] = 40.0
	scene.unit_nodes["b1"]["data"]["z"] = 4.0
	var open_blocked: bool = scene._seg_blocked(10.0, 4.0, 40.0, 4.0)
	if open_blocked:
		errors.append("Clear north lane z=4 should NOT be blocked!")

	# Blocked straight lane right through central pillar (30, 22)
	var mid_blocked: bool = scene._seg_blocked(10.0, 22.0, 50.0, 22.0)
	if not mid_blocked:
		errors.append("Center lane z=22 through pillar (30,22) MUST be blocked!")

	# Trigger UI/combat recalculation
	scene._compute_and_display_combat()
	var status_txt: String = scene.status_label.text
	print("Simulated VR move status label: %s" % status_txt)
	if not ("LoS" in status_txt):
		errors.append("Status label missing LoS info after VR move simulation")

	# 7. Test desktop passthrough toggle fallback
	scene._set_passthrough(true)
	if scene.passthrough_enabled:
		errors.append("Headless desktop fallback should not claim passthrough enabled")

	if errors.size() > 0:
		for e in errors:
			printerr("FAIL: " + e)
		quit(1)
	else:
		print("GODOT_SIMULATION_PASSED (0 errors)")
		quit(0)
