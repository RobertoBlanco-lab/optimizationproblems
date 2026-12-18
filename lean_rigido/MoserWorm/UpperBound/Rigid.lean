import MoserWorm.Common.Defs
import Mathlib.Analysis.Complex.Isometry
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring

/-! Elementary facts about rigid motions `z ↦ u * z + t`, `‖u‖ = 1` (no reflections).
Added for the rigid (13a) version of the upper bound. -/

open Set

noncomputable section

namespace MoserWorm

theorem isRigidMotion_refl : IsRigidMotion (IsometryEquiv.refl Plane) :=
  ⟨1, 0, by simp, fun z => by change z = 1 * z + 0; ring⟩

theorem isRigidMotion_addRight (c : Plane) : IsRigidMotion (IsometryEquiv.addRight c) :=
  ⟨1, c, by simp, fun z => by change z + c = 1 * z + c; ring⟩

theorem IsRigidMotion.trans {g h : Plane ≃ᵢ Plane} (hg : IsRigidMotion g)
    (hh : IsRigidMotion h) : IsRigidMotion (g.trans h) := by
  obtain ⟨u, t, hu, hgz⟩ := hg
  obtain ⟨v, s, hv, hhz⟩ := hh
  refine ⟨v * u, v * t + s, by rw [norm_mul, hu, hv, one_mul], fun z => ?_⟩
  change h (g z) = _
  rw [hhz, hgz]
  ring

theorem IsRigidMotion.symm {g : Plane ≃ᵢ Plane} (hg : IsRigidMotion g) :
    IsRigidMotion g.symm := by
  obtain ⟨u, t, hu, hgz⟩ := hg
  have hu0 : u ≠ 0 := by
    intro h
    rw [h, norm_zero] at hu
    exact zero_ne_one hu
  refine ⟨u⁻¹, -(u⁻¹ * t), by rw [norm_inv, hu, inv_one], fun z => ?_⟩
  have h := hgz (g.symm z)
  rw [g.apply_symm_apply] at h
  -- h : z = u * g.symm z + t
  have hw : u * g.symm z = z - t := by linear_combination -h
  have : g.symm z = u⁻¹ * (z - t) := by
    rw [← hw, ← mul_assoc, inv_mul_cancel₀ hu0, one_mul]
  rw [this]
  ring

theorem isRigidMotion_rotation (u : Circle) :
    IsRigidMotion (rotation u).toIsometryEquiv :=
  ⟨u, 0, Circle.norm_coe u, fun z => by
    rw [LinearIsometryEquiv.coe_toIsometryEquiv, rotation_apply, add_zero]⟩

/-- The rigid motion `x ↦ u * (x - x₀) + t`. -/
def rigidMotionOf (u : Plane) (hu : ‖u‖ = 1) (x₀ t : Plane) : Plane ≃ᵢ Plane :=
  let c : Circle := ⟨u, by
    simpa [Submonoid.unitSphere, Metric.mem_sphere, dist_zero_right] using hu⟩
  ((IsometryEquiv.addRight (-x₀)).trans (rotation c).toIsometryEquiv).trans
    (IsometryEquiv.addRight t)

theorem rigidMotionOf_apply (u : Plane) (hu : ‖u‖ = 1) (x₀ t x : Plane) :
    rigidMotionOf u hu x₀ t x = u * (x - x₀) + t := by
  change u * (x + -x₀) + t = _
  ring

theorem isRigidMotion_rigidMotionOf (u : Plane) (hu : ‖u‖ = 1) (x₀ t : Plane) :
    IsRigidMotion (rigidMotionOf u hu x₀ t) :=
  ⟨u, t - u * x₀, hu, fun z => by rw [rigidMotionOf_apply]; ring⟩

end MoserWorm
