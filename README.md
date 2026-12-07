
# ⚙️ THERMOCYCLE 3D

### Advanced Industrial Process Simulation & Optimization

## 📌 Project Overview

THERMOCYCLE 3D is an interactive engineering application
dedicated to the simulation and optimization of an ammonia
Rankine cycle applied to Ocean Thermal Energy Conversion
(OTEC).

The project reproduces a DWSIM reference flowsheet through
an independent Python thermodynamic model based on the
Peng-Robinson equation of state.

## 🚀 Main Features

- Interactive 3D Digital Twin
- Dynamic process instrumentation
- Material stream analysis
- Energy performance and energy balances
- T-S and P-H thermodynamic diagrams
- DWSIM vs Python model validation
- Interactive 3D Equipment Explorer
- Heat transfer and exchanger sizing
- Sensitivity analysis
- Intelligent process optimization
- Automatic process diagnostics
- Engineering PDF report generation

## 🛠️ Technologies

- Python
- Streamlit
- Thermo
- NumPy
- Pandas
- SciPy
- Plotly
- Three.js
- ReportLab

## 📥 Installation

Install the required Python libraries:

```bash
pip install -r requirements.txt
```

## ▶️ Run the Application

```bash
python -m streamlit run app.py
```

## 🔬 Thermodynamic Model

- Working fluid: Ammonia (NH3)
- Equation of state: Peng-Robinson
- Thermodynamic cycle: Rankine
- Application: Ocean Thermal Energy Conversion
- Optimization algorithm: Differential Evolution

## 📊 Reference DWSIM Project

https://dwsim.fossee.in/flowsheeting-project/dwsim-flowsheet-run/1084

## ⚠️ Model Limitations

The hydraulic parameters, heat transfer coefficients
and diagnostic thresholds are engineering assumptions
requiring further industrial validation.

The 3D visualization is illustrative and does not
represent a CFD simulation.

## 🎓 Academic Context

- Process and Chemical Engineering
- Faculty of Sciences and Technologies of Settat
- Hassan First University, Morocco
- Academic Year: 2026/2027

---

**THERMOCYCLE 3D — From Thermodynamic Simulation
to Intelligent Process Engineering.**
