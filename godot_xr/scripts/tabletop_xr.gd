extends Node3D
## OpenGrimdark-XR — Main Mixed Reality / VR Tabletop Controller (Godot 4.7.1 + OpenXR).
## Supports:
## - Meta Quest 3S Alpha-Blend Passthrough (MR) & Virtual Reality (VR) mode toggle
## - PCVR on RTX 2070 (Link / AirLink / Virtual Desktop) & standalone Quest OpenXR APK
## - Desktop 3D fallback (mouse orbit + click select/move) when no HMD is attached
## - Real-world tabletop scale (1 inch = 0.0254 m, scaled 0.5x by default for comfort = 0.76m x 0.56m)

const INCH_TO_M: float = 0.0254
@export var board_scale: float = 0.5
@export var table_height_m: float = 0.76
@export var army_json_path: String = "res://data/sample_army.json"

@onready var xr_origin: XROrigin3D = $XROrigin3D
@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var tabletop_root: Node3D = $TabletopRoot
@onready var status_label: Label3D = $TabletopRoot/StatusLabel3D
@onready var desktop_cam: Camera3D = $DesktopCamera3D
@onready var right_controller: XRController3D = $XROrigin3D/RightController3D
@onready var los_mesh_inst: MeshInstance3D = $TabletopRoot/LosLine

var openxr_interface: XRInterface = null
var xr_active: bool = false
var passthrough_enabled: bool = false
var scene_data: Dictionary = {}
var unit_nodes: Dictionary = {}
var terrain_boxes: Array[Dictionary] = []
var selected_unit_id: String = ""
var target_unit_id: String = ""


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_init_openxr()
	_load_army_data()
	_build_tabletop()
	_update_status_text("OpenGrimdark-XR prêt")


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


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_P:
			_set_passthrough(not passthrough_enabled)
			_update_status_text("Mode : " + ("MR Passthrough" if passthrough_enabled else "VR / Bureau"))
		elif event.keycode == KEY_R:
			tabletop_root.position = Vector3(0.0, table_height_m, -0.75)
			_update_status_text("Table recentrée")
		elif event.keycode == KEY_SPACE:
			_compute_and_display_combat()


func _s() -> float:
	return INCH_TO_M * board_scale


func _board_to_local(bx: float, by: float, bz: float) -> Vector3:
	var board: Dictionary = scene_data.get("board", {"width_in": 60.0, "height_in": 44.0})
	var cx: float = float(board["width_in"]) * 0.5
	var cz: float = float(board["height_in"]) * 0.5
	return Vector3((bx - cx) * _s(), by * _s(), (bz - cz) * _s())


func _load_army_data() -> void:
	if not FileAccess.file_exists(army_json_path):
		push_warning("Fichier armée introuvable : " + army_json_path)
		scene_data = {"board": {"width_in": 60, "height_in": 44}, "terrain": [], "units": []}
		return
	var txt := FileAccess.get_file_as_string(army_json_path)
	var parsed = JSON.parse_string(txt)
	if typeof(parsed) == TYPE_DICTIONARY:
		scene_data = parsed
	else:
		push_error("JSON d'armée invalide : " + army_json_path)


func _build_tabletop() -> void:
	tabletop_root.position = Vector3(0.0, table_height_m, -0.75)
	var s := _s()
	var board: Dictionary = scene_data.get("board", {"width_in": 60.0, "height_in": 44.0})
	var bw := float(board["width_in"]) * s
	var bd := float(board["height_in"]) * s

	# Tabletop slab
	var table_mesh := BoxMesh.new()
	table_mesh.size = Vector3(bw, 0.02, bd)
	var table_mat := StandardMaterial3D.new()
	table_mat.albedo_color = Color(0.14, 0.13, 0.15)
	table_mat.roughness = 0.85
	var table_inst := MeshInstance3D.new()
	table_inst.mesh = table_mesh
	table_inst.material_override = table_mat
	table_inst.position = Vector3(0, -0.01, 0)
	tabletop_root.add_child(table_inst)

	# Terrain (gothic ruins, crates, pillars)
	terrain_boxes.clear()
	for t in scene_data.get("terrain", []):
		var node := MeshInstance3D.new()
		var box := BoxMesh.new()
		var w := float(t.get("w", 4.0))
		var d := float(t.get("d", 4.0))
		var h := float(t.get("h", 4.0))
		box.size = Vector3(w * s, h * s, d * s)
		node.mesh = box
		var mat := StandardMaterial3D.new()
		if String(t.get("kind", "")) == "crate_stack":
			mat.albedo_color = Color(0.45, 0.30, 0.22)
		else:
			mat.albedo_color = Color(0.40, 0.38, 0.36)
		mat.roughness = 0.92
		node.material_override = mat
		node.position = _board_to_local(float(t["x"]), h * 0.5, float(t["z"]))
		node.rotation.y = float(t.get("rot", 0.0))
		tabletop_root.add_child(node)
		terrain_boxes.append(t)

	# Miniatures on standardized bases (25/32/40/60/90 mm)
	unit_nodes.clear()
	for u in scene_data.get("units", []):
		var holder := Node3D.new()
		holder.name = String(u["id"])
		holder.position = _board_to_local(float(u["x"]), 0.0, float(u["z"]))

		var radius_in: float = (float(u.get("base_mm", 32.0)) / 25.4) * 0.5
		var base_mesh := CylinderMesh.new()
		base_mesh.top_radius = max(radius_in, 0.65) * s
		base_mesh.bottom_radius = base_mesh.top_radius * 1.06
		base_mesh.height = 0.16 * s
		var base_inst := MeshInstance3D.new()
		base_inst.mesh = base_mesh
		base_inst.position = Vector3(0, 0.08 * s, 0)
		var base_mat := StandardMaterial3D.new()
		base_mat.albedo_color = Color.from_string(String(u.get("color", "#4f8ec4")), Color.STEEL_BLUE)
		base_inst.material_override = base_mat
		holder.add_child(base_inst)

		var arch := String(u.get("archetype", "infantry"))
		var body := MeshInstance3D.new()
		var body_mesh := BoxMesh.new()
		if arch == "tank":
			body_mesh.size = Vector3(3.4 * s, 1.4 * s, 2.4 * s)
			body.position = Vector3(0, 0.85 * s, 0)
		elif arch == "walker":
			body_mesh.size = Vector3(1.8 * s, 3.2 * s, 1.8 * s)
			body.position = Vector3(0, 1.7 * s, 0)
		else:
			body_mesh.size = Vector3(0.9 * s, 1.9 * s, 0.9 * s)
			body.position = Vector3(0, 1.05 * s, 0)
		body.mesh = body_mesh
		var body_mat := StandardMaterial3D.new()
		body_mat.albedo_color = base_mat.albedo_color.lightened(0.15)
		body_mat.metallic = 0.35
		body_mat.roughness = 0.55
		body.material_override = body_mat
		holder.add_child(body)

		tabletop_root.add_child(holder)
		unit_nodes[String(u["id"])] = {"node": holder, "data": u}

		if selected_unit_id == "" and String(u.get("faction", "")) == "A":
			selected_unit_id = String(u["id"])
		elif target_unit_id == "" and String(u.get("faction", "")) == "B":
			target_unit_id = String(u["id"])

	_compute_and_display_combat()


func _compute_and_display_combat() -> void:
	if not unit_nodes.has(selected_unit_id) or not unit_nodes.has(target_unit_id):
		return
	var att: Dictionary = unit_nodes[selected_unit_id]["data"]
	var def: Dictionary = unit_nodes[target_unit_id]["data"]
	var dist_in := Vector2(float(att["x"]) - float(def["x"]), float(att["z"]) - float(def["z"])).length()
	var mh: Dictionary = Mathhammer.compute_expected(att, def)
	var line := "%s → %s | %.1f\" | Blessure %d+ | Dégâts esp.: %.2f PV (%.2f fig.)" % [
		String(att["name"]), String(def["name"]), dist_in,
		int(mh["wound_target"]), float(mh["expected_damage"]), float(mh["expected_kills"])
	]
	_update_status_text(line)
	_draw_los_ray(_board_to_local(float(att["x"]), 1.8, float(att["z"])), _board_to_local(float(def["x"]), 1.8, float(def["z"])))


func _draw_los_ray(a: Vector3, b: Vector3) -> void:
	var im := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.95, 0.78, 0.30)
	im.surface_begin(Mesh.PRIMITIVE_LINES, mat)
	im.surface_add_vertex(a)
	im.surface_add_vertex(b)
	im.surface_end()
	los_mesh_inst.mesh = im


func _update_status_text(msg: String) -> void:
	if status_label:
		status_label.text = msg
