import MoserWorm.Common.Audit
import MoserWorm.UpperBound.Certificate.GeometricSound
import MoserWorm.UpperBound.Certificate.Generated.Assembly

/-! The concrete upper bound, instantiated with the kernel-checked certificate. -/

open MeasureTheory

namespace MoserWorm

open UpperBound UpperBound.Certificate

/-- Upper bound for the constant 13a (rigid motions only: rotations and translations,
no reflections): `Kquad` is a convex set containing a rigid copy of every unit arc. -/
theorem upper_bound :
    IsConvexRigidUniversalCover Kquad ∧
      volume Kquad = ENNReal.ofReal (areaK : ℝ) :=
  checkCert_upper_bound Generated.theCert Generated.certOK Generated.rotOK

theorem optimalArea_upper_bound :
    optimalRigidArea ≤ ENNReal.ofReal (areaK : ℝ) :=
  checkCert_optimalArea_upper_bound Generated.theCert Generated.certOK Generated.rotOK

end MoserWorm

audit_axioms MoserWorm.upper_bound MoserWorm.optimalArea_upper_bound
