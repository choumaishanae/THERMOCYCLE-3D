
from thermo import (
    ChemicalConstantsPackage,
    CEOSGas,
    CEOSLiquid,
    PRMIX,
    FlashPureVLS
)

# ==========================================
# THERMOCYCLE
# Modele thermodynamique Peng-Robinson
# ==========================================

# 1. Proprietes physiques de l'ammoniac

constants, correlations = (
    ChemicalConstantsPackage.from_IDs(["ammonia"])
)

# 2. Parametres de Peng-Robinson

eos_kwargs = {
    "Tcs": constants.Tcs,
    "Pcs": constants.Pcs,
    "omegas": constants.omegas
}

# 3. Modele de la phase vapeur

gas = CEOSGas(
    PRMIX,
    eos_kwargs=eos_kwargs,
    HeatCapacityGases=correlations.HeatCapacityGases
)

# 4. Modele de la phase liquide

liquid = CEOSLiquid(
    PRMIX,
    eos_kwargs=eos_kwargs,
    HeatCapacityGases=correlations.HeatCapacityGases
)

# 5. Moteur de calcul Flash

flasher = FlashPureVLS(
    constants,
    correlations,
    gas=gas,
    liquids=[liquid],
    solids=[]
)

# 6. Fonction de calcul thermodynamique

def ammonia_properties(T_C, VF):

    state = flasher.flash(
        T=T_C + 273.15,
        VF=VF
    )

    return {
        "Temperature_C": state.T - 273.15,
        "Pressure_Pa": state.P,
        "Pressure_atm": state.P / 101325,
        "Enthalpy_kJ_kg": state.H_mass() / 1000,
        "Entropy_kJ_kg_K": state.S_mass() / 1000,
        "Vapor_fraction": state.VF
    }

# 7. Test du courant 1 de DWSIM

if __name__ == "__main__":

    result = ammonia_properties(20, 1)

    print("=" * 45)
    print("THERMOCYCLE - Peng-Robinson")
    print("=" * 45)

    for key, value in result.items():
        print(f"{key}: {value:.6f}")

    print("=" * 45)

    P_dwsim = 8.43441
    P_python = result["Pressure_atm"]

    error = abs(P_python - P_dwsim) / P_dwsim * 100

    print(f"Pression DWSIM : {P_dwsim:.6f} atm")
    print(f"Pression Python : {P_python:.6f} atm")
    print(f"Ecart relatif : {error:.4f} %")
