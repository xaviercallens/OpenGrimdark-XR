extends Node3D
## OpenGrimdark-XR — Main Mixed Reality / VR Tabletop Controller (Godot 4.7.1 + OpenXR).
## Features:
## - Meta Quest 3S Alpha-Blend Passthrough (MR) & Virtual Reality (VR) toggle
## - Default 1:1 physical-scale Red-Forge 30x22" (76.2x55.9 cm) skirmish landscape for Quest 3S MR overlay
## - Compatible with godot-xr-tools & godot_openxr_vendors (Meta extensions auto-detected)
## - VR controller laser raycast: point at miniatures, grab/move with grip, target with trigger
## - Live 3D distance ruler (inches), LoS blockage check against ruins, and Mathhammer odds
## - Desktop fallback: P = Passthrough, L = switch landscape, R = recenter, Tab = attacker, E = target

const INCH_TO_M: float = 0.0254
const MathhammerLib := preload("res://scripts/mathhammer.gd")
const AIRlMctsLib := preload("res://scripts/ai_rl_mcts.gd")
const LANDSCAPES := [
	"res://data/landscape_red_forge.json",
	"res://data/sample_army.json",
]
const CC0_GLB_MODELS := {
	"Azur": "res://assets/models_cc0/azur_trooper.glb",
	"Viride": "res://assets/models_cc0/viride_brute.glb",
	"Carapace": "res://assets/models_cc0/carapace_bio.glb",
	"Acier": "res://assets/models_cc0/acier_heavy.glb",
	"ruin": "res://assets/models_cc0/ruin_wall.glb",
	"fan": "res://assets/models_cc0/fan_vent.glb",
	"objective": "res://assets/models_cc0/objective_pad.glb",
}

@export var board_scale: float = 1.0
@export var table_height_m: float = 0.76
@export var army_json_path: String = "res://data/landscape_red_forge.json"

@onready var xr_origin: XROrigin3D = $XROrigin3D
@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var tabletop_root: Node3D = $TabletopRoot
@onready var status_label: Label3D = $TabletopRoot/StatusLabel3D
@onready var desktop_cam: Camera3D = $DesktopCamera3D
@onready var left_controller: XRController3D = $XROrigin3D/LeftController3D
@onready var right_controller: XRController3D = $XROrigin3D/RightController3D
@onready var right_ray: RayCast3D = $XROrigin3D/RightController3D/PointerRay
@onready var left_ray: RayCast3D = $XROrigin3D/LeftController3D/PointerRay
@onready var los_mesh_inst: MeshInstance3D = $TabletopRoot/LosLine

var openxr_interface: XRInterface = null
var xr_active: bool = false
var passthrough_enabled: bool = false
var scene_data: Dictionary = {}
var unit_nodes: Dictionary = {}
var unit_order: Array[String] = []
var terrain_boxes: Array[Dictionary] = []
var dynamic_nodes: Array[Node] = []
var selected_unit_id: String = ""
var target_unit_id: String = ""
var grabbed_unit_id: String = ""
var grab_controller: XRController3D = null
var ai_engine = null
var glb_templates: Dictionary = {}
var loaded_glb_count: int = 0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_report_addons()
	_preload_cc0_glb_models()
	ai_engine = AIRlMctsLib.new()
	ai_engine.load_policy("res://data/rl_policy_forge_rouge.json")
	_init_openxr()
	_connect_controllers()
	load_landscape(army_json_path)


func _preload_cc0_glb_models() -> void:
	loaded_glb_count = 0
	for key in CC0_GLB_MODELS.keys():
		var res_path: String = CC0_GLB_MODELS[key]
		var abs_path := ProjectSettings.globalize_path(res_path)
		if not FileAccess.file_exists(res_path):
			continue
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		var err := doc.append_from_file(abs_path, state)
		if err == OK:
			var generated := doc.generate_scene(state)
			if generated != null:
				glb_templates[key] = generated
				loaded_glb_count += 1
	print("[OpenGrimdark-XR] Quaternius CC0 GLB models loaded: %d / %d" % [loaded_glb_count, CC0_GLB_MODELS.size()])


func _instantiate_cc0_model(key: String, target_h_m: float, tint_col: Color) -> Node3D:
	if not glb_templates.has(key):
		return null
	var dup: Node3D = glb_templates[key].duplicate()
	var bounds := _compute_mesh_aabb(dup)
	var h := maxf(bounds.size.y, 0.0005)
	var sc := target_h_m / h
	var wrap := Node3D.new()
	dup.scale = Vector3(sc, sc, sc)
	dup.position = Vector3(-bounds.get_center().x * sc, -bounds.position.y * sc, -bounds.get_center().z * sc)
	_tint_meshes(dup, tint_col)
	wrap.add_child(dup)
	return wrap


func _build_sculpted_grimdark_mini(u: Dictionary, s: float, base_col: Color) -> Node3D:
	var fig := Node3D.new()
	var fac := String(u.get("faction", "Azur"))
	var is_boss := String(u.get("archetype", "")) == "leader"
	var sc := (1.18 if is_boss else 1.0) * s
	var armor_mat := StandardMaterial3D.new()
	armor_mat.albedo_color = base_col.lightened(0.10)
	armor_mat.metallic = 0.45
	armor_mat.roughness = 0.40
	var gold_mat := StandardMaterial3D.new()
	gold_mat.albedo_color = Color(0.88, 0.69, 0.30)
	gold_mat.metallic = 0.80
	gold_mat.roughness = 0.28
	var dark_mat := StandardMaterial3D.new()
	dark_mat.albedo_color = Color(0.14, 0.16, 0.20)
	dark_mat.metallic = 0.60
	dark_mat.roughness = 0.45

	# Jambes + torse cuirassé + épaulières + casque + arme
	for sx in [-0.18, 0.18]:
		var leg := MeshInstance3D.new()
		var lm := CylinderMesh.new()
		lm.top_radius = 0.11 * sc
		lm.bottom_radius = 0.13 * sc
		lm.height = 0.60 * sc
		leg.mesh = lm
		leg.material_override = armor_mat
		leg.position = Vector3(sx * sc, 0.30 * sc, 0.0)
		fig.add_child(leg)

	var torso := MeshInstance3D.new()
	var tm := BoxMesh.new()
	tm.size = Vector3(0.60 * sc, 0.56 * sc, 0.40 * sc)
	torso.mesh = tm
	torso.material_override = armor_mat
	torso.position = Vector3(0.0, 0.94 * sc, 0.0)
	fig.add_child(torso)

	for sx in [-0.40, 0.40]:
		var pauldron := MeshInstance3D.new()
		var pm := SphereMesh.new()
		pm.radius = 0.23 * sc
		pm.height = 0.46 * sc
		pauldron.mesh = pm
		pauldron.material_override = armor_mat
		pauldron.position = Vector3(sx * sc, 1.12 * sc, 0.0)
		fig.add_child(pauldron)

	var head := MeshInstance3D.new()
	var hm := SphereMesh.new()
	hm.radius = 0.19 * sc
	hm.height = 0.38 * sc
	head.mesh = hm
	head.material_override = gold_mat if is_boss else armor_mat
	head.position = Vector3(0.0, 1.44 * sc, 0.03 * sc)
	fig.add_child(head)

	var pack := MeshInstance3D.new()
	var pkm := BoxMesh.new()
	pkm.size = Vector3(0.48 * sc, 0.46 * sc, 0.24 * sc)
	pack.mesh = pkm
	pack.material_override = dark_mat
	pack.position = Vector3(0.0, 1.04 * sc, -0.28 * sc)
	fig.add_child(pack)

	var gun := MeshInstance3D.new()
	var gm := BoxMesh.new()
	gm.size = Vector3(0.16 * sc, 0.20 * sc, 0.80 * sc)
	gun.mesh = gm
	gun.material_override = gold_mat if fac == "Viride" else dark_mat
	gun.position = Vector3(0.24 * sc, 0.94 * sc, 0.44 * sc)
	fig.add_child(gun)
	return fig


func _exit_tree() -> void:
	for k in glb_templates.keys():
		var n: Node = glb_templates[k]
		if is_instance_valid(n):
			n.free()
	glb_templates.clear()


func _compute_mesh_aabb(node: Node) -> AABB:
	var has_box := false
	var total := AABB()
	var stack: Array = [[node, Transform3D.IDENTITY]]
	while stack.size() > 0:
		var item: Array = stack.pop_back()
		var cur: Node = item[0]
		var xf: Transform3D = item[1]
		if cur is Node3D:
			xf = xf * (cur as Node3D).transform
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mi.mesh != null:
				var b: AABB = xf * mi.mesh.get_aabb()
				total = b if not has_box else total.merge(b)
				has_box = true
		for c in cur.get_children():
			stack.append([c, xf])
	return total if has_box else AABB(Vector3(-0.5, 0.0, -0.5), Vector3(1.0, 1.0, 1.0))


func _tint_meshes(node: Node, tint_col: Color) -> void:
	if node is MeshInstance3D:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = tint_col
		mat.metallic = 0.30
		mat.roughness = 0.52
		node.material_override = mat
	for c in node.get_children():
		_tint_meshes(c, tint_col)


func recommend_ai_move(uid: String = "") -> Dictionary:
	var active_id := uid if uid != "" else selected_unit_id
	if ai_engine == null or not unit_nodes.has(active_id):
		return {}
	var u: Dictionary = unit_nodes[active_id]["data"]
	var fac := String(u.get("faction", ""))
	var foes: Array[Dictionary] = []
	for other_id in unit_nodes.keys():
		var od: Dictionary = unit_nodes[other_id]["data"]
		if String(od.get("faction", "")) != fac:
			foes.append(od)
	var los_cb := func(ax: float, az: float, bx: float, bz: float) -> bool:
		return not _seg_blocked(ax, az, bx, bz)
	var rec: Dictionary = ai_engine.recommend_action(u, foes, los_cb, 1)
	_update_status_text("IA RL+MCTS (%s) → %s (RL %.0f%% · MCTS %.0f%%)" % [
		String(u.get("name", active_id)), String(rec.get("action", "")),
		float(rec.get("rl_prob", 0.0)) * 100.0, float(rec.get("mcts_prob", 0.0)) * 100.0
	])
	return rec


func load_landscape(path: String) -> void:
	army_json_path = path
	_clear_dynamic_nodes()
	_load_army_data()
	if scene_data.has("mr_recommended_scale"):
		board_scale = float(scene_data["mr_recommended_scale"])
	else:
		var bw := float(scene_data.get("board", {}).get("width_in", 60.0))
		board_scale = 1.0 if bw <= 32.0 else 0.5
	_build_tabletop()


func _clear_dynamic_nodes() -> void:
	for n in dynamic_nodes:
		if is_instance_valid(n):
			n.queue_free()
	dynamic_nodes.clear()
	unit_nodes.clear()
	unit_order.clear()
	terrain_boxes.clear()
	selected_unit_id = ""
	target_unit_id = ""
	grabbed_unit_id = ""


func _report_addons() -> void:
	var has_xrt := FileAccess.file_exists("res://addons/godot-xr-tools/plugin.cfg")
	var has_vendors := FileAccess.file_exists("res://addons/godotopenxrvendors/plugin.gdextension")
	var has_meta_pt := ClassDB.class_exists(&"OpenXRFbPassthroughExtension")
	print("[OpenGrimdark-XR] Addons: xr-tools=%s | openxr-vendors=%s | meta-passthrough=%s" % [
		str(has_xrt), str(has_vendors), str(has_meta_pt)
	])


func _init_openxr() -> void:
	openxr_interface = XRServer.find_interface("OpenXR")
	if openxr_interface and openxr_interface.is_initialized():
		xr_active = true
		get_viewport().use_xr = true
		desktop_cam.current = false
		_set_passthrough(true)
		print("[OpenGrimdark-XR] OpenXR initialisé (Quest 3S / PCVR).")
	else:
		xr_active = false
		get_viewport().use_xr = false
		desktop_cam.current = true
		_set_passthrough(false)
		print("[OpenGrimdark-XR] Aucun casque OpenXR détecté — mode bureau 3D actif.")


func _connect_controllers() -> void:
	for ctrl in [left_controller, right_controller]:
		if ctrl:
			ctrl.button_pressed.connect(_on_controller_button_pressed.bind(ctrl))
			ctrl.button_released.connect(_on_controller_button_released.bind(ctrl))


func _set_passthrough(enable: bool) -> void:
	if not xr_active or openxr_interface == null:
		passthrough_enabled = false
		get_viewport().transparent_bg = false
		if world_env and world_env.environment:
			world_env.environment.background_mode = Environment.BG_COLOR
			world_env.environment.background_color = Color(0.08, 0.08, 0.11, 1.0)
		return

	var modes = openxr_interface.get_supported_environment_blend_modes()
	if enable and (XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND in modes):
		openxr_interface.environment_blend_mode = XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND
		get_viewport().transparent_bg = true
		if world_env and world_env.environment:
			world_env.environment.background_mode = Environment.BG_COLOR
			world_env.environment.background_color = Color(0.0, 0.0, 0.0, 0.0)
		passthrough_enabled = true
		print("[OpenGrimdark-XR] Mode Réalité Mixte (Passthrough Quest 3S) activé.")
	else:
		openxr_interface.environment_blend_mode = XRInterface.XR_ENV_BLEND_MODE_OPAQUE
		get_viewport().transparent_bg = false
		if world_env and world_env.environment:
			world_env.environment.background_mode = Environment.BG_COLOR
			world_env.environment.background_color = Color(0.08, 0.08, 0.11, 1.0)
		passthrough_enabled = false
		print("[OpenGrimdark-XR] Mode VR opaque activé.")


func _on_controller_button_pressed(btn_name: String, ctrl: XRController3D) -> void:
	var ray: RayCast3D = right_ray if ctrl == right_controller else left_ray
	if btn_name == "by_button" or btn_name == "ax_button":
		_set_passthrough(not passthrough_enabled)
		_update_status_text("Mode : " + ("MR Passthrough" if passthrough_enabled else "VR"))
	elif btn_name == "grip_click":
		var hit_id := _raycast_unit_id(ray)
		if hit_id != "":
			grabbed_unit_id = hit_id
			grab_controller = ctrl
			selected_unit_id = hit_id
			_update_status_text("Figurine saisie : " + String(unit_nodes[hit_id]["data"]["name"]))
	elif btn_name == "trigger_click":
		var hit_id := _raycast_unit_id(ray)
		if hit_id != "":
			if selected_unit_id != "" and hit_id != selected_unit_id:
				var sel_f := String(unit_nodes[selected_unit_id]["data"].get("faction", ""))
				var hit_f := String(unit_nodes[hit_id]["data"].get("faction", ""))
				if hit_f != sel_f:
					target_unit_id = hit_id
				else:
					selected_unit_id = hit_id
			else:
				selected_unit_id = hit_id
			_compute_and_display_combat()


func _on_controller_button_released(btn_name: String, ctrl: XRController3D) -> void:
	if btn_name == "grip_click" and ctrl == grab_controller:
		grabbed_unit_id = ""
		grab_controller = null
		_compute_and_display_combat()


func _process(_delta: float) -> void:
	if grabbed_unit_id != "" and grab_controller != null and unit_nodes.has(grabbed_unit_id):
		var origin_w := grab_controller.global_position
		var dir_w := -grab_controller.global_transform.basis.z.normalized()
		var plane_y := tabletop_root.global_position.y
		if abs(dir_w.y) > 0.001:
			var t := (plane_y - origin_w.y) / dir_w.y
			if t > 0.0 and t < 5.0:
				var hit_w := origin_w + dir_w * t
				var local_pt := tabletop_root.to_local(hit_w)
				var s := _s()
				var board: Dictionary = scene_data.get("board", {"width_in": 30.0, "height_in": 22.0})
				var hw := float(board["width_in"]) * 0.5
				var hd := float(board["height_in"]) * 0.5
				var bx := clampf(local_pt.x / s + hw, 1.5, float(board["width_in"]) - 1.5)
				var bz := clampf(local_pt.z / s + hd, 1.5, float(board["height_in"]) - 1.5)
				unit_nodes[grabbed_unit_id]["data"]["x"] = bx
				unit_nodes[grabbed_unit_id]["data"]["z"] = bz
				unit_nodes[grabbed_unit_id]["node"].position = _board_to_local(bx, 0.0, bz)
				_compute_and_display_combat()


func _raycast_unit_id(ray: RayCast3D) -> String:
	if ray == null:
		return ""
	ray.force_raycast_update()
	if not ray.is_colliding():
		return ""
	var col := ray.get_collider()
	if col and col.has_meta("unit_id"):
		return String(col.get_meta("unit_id"))
	return ""


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_P:
			_set_passthrough(not passthrough_enabled)
			_update_status_text("Mode : " + ("MR Passthrough" if passthrough_enabled else "VR / Bureau"))
		elif event.keycode == KEY_L:
			var idx := LANDSCAPES.find(army_json_path)
			load_landscape(LANDSCAPES[(idx + 1) % LANDSCAPES.size()])
		elif event.keycode == KEY_R:
			tabletop_root.position = Vector3(0.0, table_height_m, -0.75)
			_update_status_text("Table recentrée")
		elif event.keycode == KEY_TAB and unit_order.size() > 0:
			var i := unit_order.find(selected_unit_id)
			selected_unit_id = unit_order[(i + 1) % unit_order.size()]
			_compute_and_display_combat()
		elif event.keycode == KEY_E and unit_order.size() > 0:
			var i := unit_order.find(target_unit_id)
			target_unit_id = unit_order[(i + 1) % unit_order.size()]
			_compute_and_display_combat()
		elif event.keycode == KEY_SPACE:
			_compute_and_display_combat()
		elif event.keycode == KEY_A:
			recommend_ai_move()


func _s() -> float:
	return INCH_TO_M * board_scale


func _board_to_local(bx: float, by: float, bz: float) -> Vector3:
	var board: Dictionary = scene_data.get("board", {"width_in": 30.0, "height_in": 22.0})
	var cx: float = float(board["width_in"]) * 0.5
	var cz: float = float(board["height_in"]) * 0.5
	return Vector3((bx - cx) * _s(), by * _s(), (bz - cz) * _s())


func _load_army_data() -> void:
	if not FileAccess.file_exists(army_json_path):
		push_warning("Fichier armée introuvable : " + army_json_path)
		scene_data = {"board": {"width_in": 30, "height_in": 22}, "terrain": [], "units": []}
		return
	var txt := FileAccess.get_file_as_string(army_json_path)
	var parsed = JSON.parse_string(txt)
	if typeof(parsed) == TYPE_DICTIONARY:
		scene_data = parsed
	else:
		push_error("JSON d'armée invalide : " + army_json_path)


func _add_dynamic(node: Node) -> void:
	tabletop_root.add_child(node)
	dynamic_nodes.append(node)


func _build_tabletop() -> void:
	tabletop_root.position = Vector3(0.0, table_height_m, -0.75)
	var s := _s()
	var board: Dictionary = scene_data.get("board", {"width_in": 30.0, "height_in": 22.0})
	var bw := float(board["width_in"]) * s
	var bd := float(board["height_in"]) * s

	# Ground slab (Martian red gravel for Red-Forge or dark slate for Cathedral)
	var table_mesh := BoxMesh.new()
	table_mesh.size = Vector3(bw, 0.016, bd)
	var table_mat := StandardMaterial3D.new()
	table_mat.albedo_color = Color.from_string(String(board.get("ground_color", "#1f1d22")), Color(0.60, 0.21, 0.14))
	table_mat.roughness = 0.92
	var table_inst := MeshInstance3D.new()
	table_inst.mesh = table_mesh
	table_inst.material_override = table_mat
	table_inst.position = Vector3(0, -0.008, 0)
	_add_dynamic(table_inst)

	# Industrial floor walkways / bronze grating bands
	var grate_col := Color.from_string(String(board.get("grate_color", "#524136")), Color(0.32, 0.25, 0.21))
	for wk in board.get("walkways", []):
		var wm := BoxMesh.new()
		wm.size = Vector3(float(wk["w"]) * s, 0.003, float(wk["d"]) * s)
		var wmat := StandardMaterial3D.new()
		wmat.albedo_color = grate_col
		wmat.metallic = 0.35
		wmat.roughness = 0.78
		var wi := MeshInstance3D.new()
		wi.mesh = wm
		wi.material_override = wmat
		wi.position = _board_to_local(float(wk["x"]), 0.04, float(wk["z"]))
		_add_dynamic(wi)

	# Terrain (ruin walls, fan/turbine barricades, crates)
	for t in scene_data.get("terrain", []):
		var holder := Node3D.new()
		var w := float(t.get("w", 4.0))
		var d := float(t.get("d", 4.0))
		var h := float(t.get("h", 4.0))
		holder.position = _board_to_local(float(t["x"]), 0.0, float(t["z"]))
		holder.rotation.y = float(t.get("rot", 0.0))

		var node := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(w * s, h * s, d * s)
		node.mesh = box
		node.position = Vector3(0, h * 0.5 * s, 0)
		var kind := String(t.get("kind", ""))
		var mat := StandardMaterial3D.new()
		if kind == "fan_barricade":
			mat.albedo_color = Color(0.58, 0.56, 0.52)
			mat.metallic = 0.45
			mat.roughness = 0.65
		elif kind == "crate_stack":
			mat.albedo_color = Color(0.45, 0.30, 0.22)
			mat.roughness = 0.90
		else:
			mat.albedo_color = Color(0.42, 0.38, 0.35)
			mat.roughness = 0.92
		node.material_override = mat
		holder.add_child(node)

		# Industrial fan/turbine detail on fan_barricade pieces
		if kind == "fan_barricade":
			var cyl := CylinderMesh.new()
			cyl.top_radius = minf(h, maxf(w, d)) * 0.34 * s
			cyl.bottom_radius = cyl.top_radius
			cyl.height = (minf(w, d) + 0.14) * s
			var fan := MeshInstance3D.new()
			fan.mesh = cyl
			fan.position = Vector3(0, h * 0.48 * s, 0)
			if w >= d:
				fan.rotation.x = PI * 0.5
			else:
				fan.rotation.z = PI * 0.5
			var fmat := StandardMaterial3D.new()
			fmat.albedo_color = Color(0.24, 0.22, 0.21)
			fmat.metallic = 0.7
			fmat.roughness = 0.45
			fan.material_override = fmat
			holder.add_child(fan)

		_add_dynamic(holder)
		terrain_boxes.append(t)

	# Miniatures on standardized bases (25/32/40/60/90 mm)
	var first_faction := ""
	for u in scene_data.get("units", []):
		var uid := String(u["id"])
		var holder := Node3D.new()
		holder.name = uid
		holder.position = _board_to_local(float(u["x"]), 0.0, float(u["z"]))

		var radius_in: float = (float(u.get("base_mm", 32.0)) / 25.4) * 0.5
		var base_r := maxf(radius_in, 0.55) * s
		var base_mesh := CylinderMesh.new()
		base_mesh.top_radius = base_r
		base_mesh.bottom_radius = base_r * 1.06
		base_mesh.height = 0.16 * s
		var base_inst := MeshInstance3D.new()
		base_inst.mesh = base_mesh
		base_inst.position = Vector3(0, 0.08 * s, 0)
		var base_mat := StandardMaterial3D.new()
		base_mat.albedo_color = Color.from_string(String(u.get("color", "#4f8ec4")), Color.STEEL_BLUE)
		base_inst.material_override = base_mat
		holder.add_child(base_inst)

		var arch := String(u.get("archetype", "infantry"))
		var bh := (2.4 if arch == "leader" else 3.2 if arch == "walker" else 1.9) * s
		var mini_fig := _build_sculpted_grimdark_mini(u, s, base_mat.albedo_color)
		mini_fig.position = Vector3(0, 0.16 * s, 0)
		holder.add_child(mini_fig)

		var hit_body := StaticBody3D.new()
		hit_body.set_meta("unit_id", uid)
		var col_shape := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = maxf(base_r * 1.15, 0.02)
		cyl.height = maxf(bh, 0.04)
		col_shape.shape = cyl
		col_shape.position = Vector3(0, cyl.height * 0.5, 0)
		hit_body.add_child(col_shape)
		holder.add_child(hit_body)

		_add_dynamic(holder)
		unit_nodes[uid] = {"node": holder, "data": u}
		unit_order.append(uid)

		var fac := String(u.get("faction", ""))
		if first_faction == "":
			first_faction = fac
		if selected_unit_id == "" and fac == first_faction:
			selected_unit_id = uid
		elif target_unit_id == "" and fac != first_faction:
			target_unit_id = uid

	_compute_and_display_combat()


func _seg_blocked(ax: float, az: float, bx: float, bz: float) -> bool:
	for t in terrain_boxes:
		if float(t.get("h", 0.0)) < 3.0:
			continue
		var tx := float(t["x"])
		var tz := float(t["z"])
		var rot := -float(t.get("rot", 0.0))
		var cr := cos(rot)
		var sr := sin(rot)
		var x0 := (ax - tx) * cr - (az - tz) * sr
		var y0 := (ax - tx) * sr + (az - tz) * cr
		var x1 := (bx - tx) * cr - (bz - tz) * sr
		var y1 := (bx - tx) * sr + (bz - tz) * cr
		var hx := float(t.get("w", 2.0)) * 0.5
		var hy := float(t.get("d", 2.0)) * 0.5
		var t0 := 0.0
		var t1 := 1.0
		var dx := x1 - x0
		var dy := y1 - y0
		var blocked := true
		for pq in [[-dx, x0 + hx], [dx, hx - x0], [-dy, y0 + hy], [dy, hy - y0]]:
			var p: float = pq[0]
			var q: float = pq[1]
			if absf(p) < 1e-6:
				if q < 0.0:
					blocked = false
					break
			else:
				var r := q / p
				if p < 0.0:
					if r > t1:
						blocked = false
						break
					if r > t0:
						t0 = r
				else:
					if r < t0:
						blocked = false
						break
					if r < t1:
						t1 = r
		if blocked and t0 <= t1:
			return true
	return false


func _compute_and_display_combat() -> void:
	if not unit_nodes.has(selected_unit_id) or not unit_nodes.has(target_unit_id):
		return
	var att: Dictionary = unit_nodes[selected_unit_id]["data"]
	var def: Dictionary = unit_nodes[target_unit_id]["data"]
	var ax := float(att["x"])
	var az := float(att["z"])
	var dx := float(def["x"])
	var dz := float(def["z"])
	var dist_in := Vector2(ax - dx, az - dz).length()
	var blocked := _seg_blocked(ax, az, dx, dz)
	var mh: Dictionary = MathhammerLib.compute_expected(att, def)
	var line := "%s → %s | %.1f\" | %s | Blesse %d+ | Dégâts: %.2f PV (%.2f fig.)" % [
		String(att["name"]), String(def["name"]), dist_in,
		"LoS BLOQUÉE" if blocked else "LoS OK",
		int(mh["wound_target"]), float(mh["expected_damage"]), float(mh["expected_kills"])
	]
	_update_status_text(line)
	var col := Color(0.95, 0.35, 0.30) if blocked else Color(0.35, 0.90, 0.58)
	_draw_los_ray(_board_to_local(ax, 1.6, az), _board_to_local(dx, 1.6, dz), col)


func _draw_los_ray(a: Vector3, b: Vector3, col: Color) -> void:
	var im := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = col
	im.surface_begin(Mesh.PRIMITIVE_LINES, mat)
	im.surface_add_vertex(a)
	im.surface_add_vertex(b)
	im.surface_end()
	los_mesh_inst.mesh = im


func _update_status_text(msg: String) -> void:
	if status_label:
		status_label.text = msg
