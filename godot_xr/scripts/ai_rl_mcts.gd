class_name AIRlMcts
extends RefCounted
## Portage GDScript du moteur IA Hybride Bomber-Prout RL + MCTS (Godot 4.7.1 / Meta Quest 3S).
## Charge les poids entraînés depuis res://data/rl_policy_forge_rouge.json et applique
## le masquage d'actions légales (4Hammer) + Expectiminimax Mathhammer (TabletopGames).

const MathhammerLib := preload("res://scripts/mathhammer.gd")
const OBJECTIVES := [
	Vector2(15.0, 4.2),
	Vector2(15.0, 11.4),
	Vector2(15.0, 18.4),
]

var action_names: Array = ["ADVANCE_OBJ", "ADVANCE_FLANK", "SHOOT_BEST", "MELEE_BEST", "GUARD_OVERWATCH"]
var weights: Array = []
var rl_weight: float = 0.424
var mcts_weight: float = 0.576


func load_policy(path: String = "res://data/rl_policy_forge_rouge.json") -> bool:
	if not FileAccess.file_exists(path):
		return false
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY or not parsed.has("weights"):
		return false
	weights = parsed["weights"]
	if parsed.has("actions"):
		action_names = parsed["actions"]
	var st: Dictionary = parsed.get("training_stats", {}).get("adaptive_weights_final", {})
	if st.has("rl") and st.has("mcts"):
		rl_weight = float(st["rl"])
		mcts_weight = float(st["mcts"])
	return weights.size() == 5


func _softmax_masked(scores: Array[float], mask: Array[int]) -> Array[float]:
	var m := -1e9
	for i in range(scores.size()):
		if mask[i] == 1 and scores[i] > m:
			m = scores[i]
	var exps: Array[float] = []
	var s := 0.0
	for i in range(scores.size()):
		var v := exp(clampf(scores[i] - m, -25.0, 0.0)) if mask[i] == 1 else 0.0
		exps.append(v)
		s += v
	if s <= 0.0:
		s = 1.0
	var out: Array[float] = []
	for v in exps:
		out.append(v / s)
	return out


func recommend_action(unit: Dictionary, enemies: Array[Dictionary], has_los_fn: Callable, round_num: int = 1) -> Dictionary:
	var ux := float(unit.get("x", 15.0))
	var uz := float(unit.get("z", 11.0))
	var u_pos := Vector2(ux, uz)
	var rng := float(unit.get("range_in", 18.0))
	var move_in := float(unit.get("move_in", 6.0))
	var best_obj := OBJECTIVES[0]
	var d_obj := 999.0
	for o in OBJECTIVES:
		var d := u_pos.distance_to(o)
		if d < d_obj:
			d_obj = d
			best_obj = o

	var d_en := 999.0
	var can_melee := false
	var best_shot_dmg := 0.0
	var best_shot_target: Dictionary = {}
	var best_melee_dmg := 0.0
	var best_melee_target: Dictionary = {}
	for e in enemies:
		var ep := Vector2(float(e.get("x", 0.0)), float(e.get("z", 0.0)))
		var d := u_pos.distance_to(ep)
		if d < d_en:
			d_en = d
		if d <= 2.5:
			can_melee = true
			var md := float(MathhammerLib.compute_expected(unit, e)["expected_damage"])
			if md > best_melee_dmg:
				best_melee_dmg = md
				best_melee_target = e
		if d <= rng and bool(has_los_fn.call(ux, uz, ep.x, ep.y)):
			var sd := float(MathhammerLib.compute_expected(unit, e)["expected_damage"])
			if sd > best_shot_dmg:
				best_shot_dmg = sd
				best_shot_target = e

	var can_shoot := not best_shot_target.is_empty()
	var mask: Array[int] = [1, 1, 1 if can_shoot else 0, 1 if can_melee else 0, 1]
	var feats: Array[float] = [
		1.0,
		1.0,
		0.0,
		minf(1.0, d_obj / 30.0),
		minf(1.0, d_en / 30.0),
		1.0 if can_shoot else 0.0,
		minf(1.0, best_shot_dmg / 5.0),
		1.0 if can_melee else 0.0,
		0.0,
		float(round_num) / 4.0,
	]

	var rl_logits: Array[float] = [-1e9, -1e9, -1e9, -1e9, -1e9]
	if weights.size() == 5:
		for a in range(5):
			if mask[a] == 0:
				continue
			var acc := 0.0
			var row: Array = weights[a]
			for i in range(min(row.size(), feats.size())):
				acc += float(row[i]) * feats[i]
			rl_logits[a] = acc
	else:
		rl_logits = [0.5, 0.4, 1.5 if can_shoot else -1e9, 2.0 if can_melee else -1e9, 0.1]
	var rl_probs := _softmax_masked(rl_logits, mask)

	var m_scores: Array[float] = [
		(2.8 if d_obj <= move_in + 3.0 else 2.0) if d_obj > 3.0 else 0.4,
		1.7 if d_en > rng else 0.9,
		(1.4 + best_shot_dmg) if can_shoot else -1e9,
		(1.6 + best_melee_dmg) if can_melee else -1e9,
		0.3,
	]
	var m_probs := _softmax_masked(m_scores, mask)

	var best_a := 4
	var best_sc := -1.0
	for a in range(5):
		if mask[a] == 0:
			continue
		var sc := rl_weight * rl_probs[a] + mcts_weight * m_probs[a]
		if sc > best_sc:
			best_sc = sc
			best_a = a

	return {
		"action_idx": best_a,
		"action": String(action_names[best_a]),
		"rl_prob": rl_probs[best_a],
		"mcts_prob": m_probs[best_a],
		"objective": best_obj,
		"shot_target": best_shot_target,
		"melee_target": best_melee_target,
	}
