extends SceneTree
## OpenGrimdark-XR — Validation architecturale Godot 4.7.1 100% CPU (rendering-driver dummy, zéro GPU).
## Run: Godot_v4.7.1-stable_win64_console.exe --headless --rendering-driver dummy --xr-mode off --path godot_xr -s res://tests/test_architecture.gd

const MathhammerLib := preload("res://scripts/mathhammer.gd")


func _init() -> void:
	var errors: Array[String] = []
	print("=== Godot 4.7.1 CPU-Only Architecture Validation ===")
	print("Rendering driver: %s" % DisplayServer.get_name())

	var packed: PackedScene = load("res://scenes/main_tabletop_xr.tscn")
	if packed == null:
		printerr("FAIL: scene failed to load")
		quit(1)
		return
	var scene := packed.instantiate()
	if not ("unit_nodes" in scene):
		printerr("FAIL: tabletop_xr.gd failed to attach")
		quit(1)
		return
	root.add_child(scene)
	await process_frame

	# 1. Verify full XR + tabletop node tree
	var required_paths := [
		"WorldEnvironment",
		"DirectionalLight3D",
		"XROrigin3D",
		"XROrigin3D/XRCamera3D",
		"XROrigin3D/LeftController3D",
		"XROrigin3D/LeftController3D/PointerRay",
		"XROrigin3D/RightController3D",
		"XROrigin3D/RightController3D/PointerRay",
		"DesktopCamera3D",
		"TabletopRoot",
		"TabletopRoot/StatusLabel3D",
		"TabletopRoot/LosLine",
	]
	for p in required_paths:
		if scene.get_node_or_null(p) == null:
			errors.append("Missing node: " + p)
	print("Node tree check: %d / %d required nodes present" % [required_paths.size() - errors.size(), required_paths.size()])

	# 2. Verify controller handlers never crash when pointing at empty space
	scene._on_controller_button_pressed("grip_click", scene.right_controller)
	scene._on_controller_button_pressed("trigger_click", scene.right_controller)
	scene._on_controller_button_pressed("ax_button", scene.left_controller)
	scene._on_controller_button_pressed("by_button", scene.right_controller)
	scene._on_controller_button_released("grip_click", scene.right_controller)
	if scene.passthrough_enabled:
		errors.append("Headless CPU mode must keep passthrough_enabled=false")

	# 3. Simulate grab + move clamping invariant on default 30x22" Red-Forge board
	scene.grabbed_unit_id = "az-1"
	scene.grab_controller = scene.right_controller
	scene.right_controller.global_transform = Transform3D(
		Basis(Vector3.RIGHT, -PI * 0.25),
		Vector3(50.0, 2.0, 50.0)
	)
	scene._process(0.011)
	var ux: float = float(scene.unit_nodes["az-1"]["data"]["x"])
	var uz: float = float(scene.unit_nodes["az-1"]["data"]["z"])
	if ux < 1.5 or ux > 28.5 or uz < 1.5 or uz > 20.5:
		errors.append("Grab clamping failed: (%.2f, %.2f)" % [ux, uz])
	scene._on_controller_button_released("grip_click", scene.right_controller)
	print("Grab clamping check (30x22): (%.2f, %.2f) within [1.5..28.5, 1.5..20.5]" % [ux, uz])

	# 4. LoS symmetry check inside Godot (200 pseudo-random pairs)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2027
	for _i in range(200):
		var ax := rng.randf_range(0.0, 30.0)
		var az := rng.randf_range(0.0, 22.0)
		var bx := rng.randf_range(0.0, 30.0)
		var bz := rng.randf_range(0.0, 22.0)
		if scene._seg_blocked(ax, az, bx, bz) != scene._seg_blocked(bx, bz, ax, az):
			errors.append("LoS asymmetry detected in Godot")
			break

	# 5. Missing JSON fail-safe
	var orig_path: String = scene.army_json_path
	scene.army_json_path = "res://data/does_not_exist.json"
	scene._load_army_data()
	if not scene.scene_data.has("units"):
		errors.append("Missing JSON fallback did not produce empty units dict")
	scene.army_json_path = orig_path

	# 6. CPU throughput benchmark (10,000 Mathhammer + 10,000 LoS checks across 16 Red-Forge terrains)
	var att: Dictionary = scene.unit_nodes["az-6"]["data"]
	var defn: Dictionary = scene.unit_nodes["vi-1"]["data"]
	var t0 := Time.get_ticks_usec()
	for _i in range(10000):
		MathhammerLib.compute_expected(att, defn)
	var mh_ms := float(Time.get_ticks_usec() - t0) / 1000.0

	var t1 := Time.get_ticks_usec()
	for _i in range(10000):
		scene._seg_blocked(16.5, 15.2, 20.9, 7.5)
	var los_ms := float(Time.get_ticks_usec() - t1) / 1000.0

	print("[CPU BENCH] Godot 10,000 Mathhammer: %.1f ms | 10,000 LoS (16 Red-Forge terrains): %.1f ms" % [mh_ms, los_ms])
	if mh_ms > 5000.0 or los_ms > 5000.0:
		errors.append("CPU budget exceeded: mh=%.1f ms los=%.1f ms" % [mh_ms, los_ms])

	# 7. Verify Quaternius CC0 GLB 3D artifacts & GDScript RL+MCTS AI loaded cleanly
	if int(scene.loaded_glb_count) < 7:
		errors.append("Expected 7 CC0 GLB models loaded, got %d" % int(scene.loaded_glb_count))
	var ai_rec: Dictionary = scene.recommend_ai_move("az-6")
	if not ai_rec.has("action") or String(ai_rec["action"]) == "":
		errors.append("GDScript AIRlMcts failed to recommend a valid action")
	print("CC0 GLB models: %d/7 | GDScript RL+MCTS rec for az-6: %s" % [int(scene.loaded_glb_count), String(ai_rec.get("action", "NONE"))])

	if errors.size() > 0:
		for e in errors:
			printerr("FAIL: " + e)
		quit(1)
	else:
		print("GODOT_CPU_ARCHITECTURE_PASSED (0 errors)")
		quit(0)
