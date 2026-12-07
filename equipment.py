
from thermodynamics import flasher


# ==========================================
# 1. TURBINE X-1
# ==========================================

def turbine(inlet, P_out, mass_flow, efficiency=0.75):

    # Detente isentropique theorique
    ideal = flasher.flash(
        P=P_out,
        S=inlet.S()
    )

    # Enthalpie reelle de sortie (J/mol)
    H_out = inlet.H() - efficiency * (
        inlet.H() - ideal.H()
    )

    # Etat thermodynamique reel
    outlet = flasher.flash(
        P=P_out,
        H=H_out
    )

    # Puissance produite (kW)
    power = mass_flow * (
        inlet.H_mass() - outlet.H_mass()
    ) / 1000

    return outlet, power


# ==========================================
# 2. CONDENSEUR HX-3
# ==========================================

def condenser(inlet, mass_flow):

    # Condensation complete a pression constante
    outlet = flasher.flash(
        P=inlet.P,
        VF=0
    )

    # Chaleur rejetee (kW)
    heat = mass_flow * (
        inlet.H_mass() - outlet.H_mass()
    ) / 1000

    return outlet, heat


# ==========================================
# 3. POMPE PUMP-1
# ==========================================

def pump(inlet, P_out, mass_flow, efficiency=0.75):

    # Compression isentropique theorique
    ideal = flasher.flash(
        P=P_out,
        S=inlet.S()
    )

    # Enthalpie reelle de sortie (J/mol)
    H_out = inlet.H() + (
        ideal.H() - inlet.H()
    ) / efficiency

    # Etat thermodynamique reel
    outlet = flasher.flash(
        P=P_out,
        H=H_out
    )

    # Puissance consommee (kW)
    power = mass_flow * (
        outlet.H_mass() - inlet.H_mass()
    ) / 1000

    return outlet, power


# ==========================================
# 4. EVAPORATEUR HX-2
# ==========================================

def evaporator(inlet, mass_flow):

    # Vaporisation complete a pression constante
    outlet = flasher.flash(
        P=inlet.P,
        VF=1
    )

    # Chaleur recue (kW)
    heat = mass_flow * (
        outlet.H_mass() - inlet.H_mass()
    ) / 1000

    return outlet, heat
