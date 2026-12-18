from HiggsAnalysis.CombinedLimit.PhysicsModel import PhysicsModel

#
# Polarization fractions model, TL and TT merged into TX
#
#   POI: mu, f_LL       (f_TX = f_TL + f_TT = 1 - f_LL)
#
# Processes are assigned to a polarization state from their name suffix:
#
#     <anything>_LL                          ->  LL
#     <anything>_TL (or _LT), <anything>_TT  ->  TX (at least one transverse boson)
#     anything else                          ->  not scaled (background)
#
# The templates in the datacard are the SM predictions. Each one is scaled as
#
#     N_LL    = mu * f_LL / f_LL^SM * N_LL^SM
#     N_TL,TT = mu * (1 - f_LL) / (1 - f_LL^SM) * N_TL,TT^SM
#
# where mu = sigma / sigma^SM and f_LL^SM is the SM fraction (where the fraction
# is measured, e.g. fiducial/gen level, NOT the reco yields fraction):
#
#     --PO fLL_SM=0.06
#
# NB: TL and TT are scaled by the same factor, i.e. their SM ratio is assumed.
#
# With --PO relative the POIs are the multipliers of the SM fractions,
#     r_AA = f_AA / f_AA^SM      (r_AA = 1 is the SM, range [0, 1/f_AA^SM])
# instead of the fractions f_AA (same model, only reparametrized).
#
# Run:
#     text2workspace.py datacard.txt -P HiggsAnalysis.PolarizationModel.PolarizationFractionsTX:polarizationFractionsTX \
#                       --PO fLL_SM=0.06 -o model.root
#


def getPolarization(process):
  if process.endswith("_LL"):
    return "LL"
  for pol in ["TL", "LT", "TT"]:
    if process.endswith("_" + pol):
      return "TX"
  return None


class PolarizationFractionsTX(PhysicsModel):

  def __init__(self):
    PhysicsModel.__init__(self)
    self.relative = False
    self.fLL_SM = None

  def setPhysicsOptions(self, physOptions):
    for po in physOptions:
      if po == "relative":
        self.relative = True
      if po.startswith("fLL_SM="):
        self.fLL_SM = float(po.replace("fLL_SM=", ""))

  def doParametersOfInterest(self):

    if self.fLL_SM is None:
      raise RuntimeError("PolarizationFractionsTX: SM fraction required, use --PO fLL_SM=x")
    if self.fLL_SM <= 0 or self.fLL_SM >= 1:
      raise RuntimeError("PolarizationFractionsTX: fLL_SM must be in (0,1)")

    fTX_SM = 1. - self.fLL_SM
    print (" SM fractions: f_LL = ", self.fLL_SM, " f_TX = ", fTX_SM)

    self.modelBuilder.doVar("mu[1,0,10]")
    pois = ["mu"]
    pois.append(self.doFraction("f_LL", self.fLL_SM))

    self.modelBuilder.factory_(f'expr::scale_LL("@0*@1/{self.fLL_SM}", mu, f_LL)')
    self.modelBuilder.factory_(f'expr::scale_TX("@0*(1-@1)/{fTX_SM}", mu, f_LL)')

    self.modelBuilder.doSet("POI", ",".join(pois))

  def doFraction(self, name, fSM):
    # fraction POI f_AA, or (--PO relative) multiplier of the SM fraction r_AA = f_AA / f_AA^SM
    if not self.relative:
      self.modelBuilder.doVar(f"{name}[{fSM},0,1]")
      return name
    rName = "r" + name[1:]
    # upper edge rounded down, so that r_AA * f_AA^SM <= 1 (rounding up would give f_AA > 1 and negative yields)
    rMax = int(1e6 / fSM) / 1e6
    self.modelBuilder.doVar(f"{rName}[1,0,{rMax}]")
    self.modelBuilder.factory_(f'expr::{name}("@0*{fSM}", {rName})')
    return rName

  def getYieldScale(self, bin, process):
    pol = getPolarization(process)
    if pol is None:
      return 1
    print (" bin = ", bin, " process = ", process, " -> scale_" + pol)
    return "scale_" + pol


polarizationFractionsTX = PolarizationFractionsTX()
