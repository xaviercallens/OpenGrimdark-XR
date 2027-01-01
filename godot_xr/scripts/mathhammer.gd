extends Node
## OpenGrimdark-XR — Exact probability calculator (MIT).
## Ported from tools/mathhammer.py (generic tabletop D6 mechanics, no proprietary text).


static func wound_target(strength: int, toughness: int) -> int:
	if strength >= 2 * toughness:
		return 2
	if strength > toughness:
		return 3
	if strength == toughness:
		return 4
	if 2 * strength <= toughness:
		return 6
	return 5


static func d6_prob(target: int) -> float:
	if target <= 2:
		return 5.0 / 6.0
	if target > 6:
		return 0.0
	return float(7 - target) / 6.0


static func apply_reroll(p: float, reroll: String) -> float:
	if reroll == "1":
		return p + (1.0 / 6.0) * p
	if reroll == "all":
		return p + (1.0 - p) * p
	return p


static func compute_expected(att: Dictionary, def: Dictionary) -> Dictionary:
	var attacks: float = float(att.get("attacks", 1))
	var bs: int = int(att.get("bs", 4))
	var strength: int = int(att.get("strength", 4))
	var ap: int = int(att.get("ap", 0))
	var damage: float = float(att.get("damage", 1))
	var toughness: int = int(def.get("toughness", 4))
	var save_val: int = int(def.get("save", 4))
	var invuln_raw = def.get("invuln", null)
	var fnp_raw = def.get("fnp", null)
	var wounds: float = max(1.0, float(def.get("wounds", 1)))

	var p_hit: float = d6_prob(bs)
	var w_target: int = wound_target(strength, toughness)
	var p_wound: float = d6_prob(w_target)

	var mod_save: int = save_val - ap if ap < 0 else save_val
	var best_save: int = mod_save
	if invuln_raw != null:
		best_save = min(mod_save, int(invuln_raw))
	var p_save: float = d6_prob(best_save) if best_save <= 6 else 0.0

	var p_unsaved: float = p_hit * p_wound * (1.0 - p_save)
	var p_fnp_fail: float = 1.0 - d6_prob(int(fnp_raw)) if fnp_raw != null else 1.0

	var eff_dmg_per_unsaved: float = damage * p_fnp_fail
	var exp_unsaved: float = attacks * p_unsaved
	var exp_damage: float = exp_unsaved * eff_dmg_per_unsaved
	var shots_to_kill: float = max(1.0, ceil(wounds / max(1.0, damage))) if fnp_raw == null else max(1.0, wounds / max(0.0001, eff_dmg_per_unsaved))
	var exp_kills: float = exp_unsaved / shots_to_kill

	return {
		"wound_target": w_target,
		"best_save": best_save,
		"expected_hits": attacks * p_hit,
		"expected_wounds": attacks * p_hit * p_wound,
		"expected_unsaved": exp_unsaved,
		"expected_damage": exp_damage,
		"expected_kills": exp_kills,
	}
