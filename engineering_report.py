
import streamlit as st
import pandas as pd

from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4

from diagnostics import analyze_process

from cycle import simulate_cycle

from reference import (
    REFERENCE_CONDITIONS,
    compare_with_dwsim
)


# ==========================================
# PDF GENERATOR
# ==========================================

def generate_report(
    results,
    perf,
    diagnostics,
    comparison,
    optimization=None
):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()

    elements = []

    def paragraph(text):

        elements.append(
            Paragraph(
                escape(str(text)),
                styles["Normal"]
            )
        )

        elements.append(Spacer(1, 8))

    def heading(text):

        elements.append(
            Paragraph(
                text,
                styles["Heading2"]
            )
        )

        elements.append(Spacer(1, 10))

    def add_table(headers, rows, widths=None):

        data = [headers] + rows

        table = Table(
            data,
            colWidths=widths,
            repeatRows=1
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#164E63")),

            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),

            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),

            ("FONTSIZE", (0, 0), (-1, -1), 8),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),

            ("TOPPADDING", (0, 0), (-1, -1), 7),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#EAF2F5")]),

            ("GRID", (0, 0), (-1, -1),
             0.3, colors.lightgrey)

        ]))

        elements.append(table)
        elements.append(Spacer(1, 15))

    # Title

    elements.append(
        Paragraph(
            "THERMOCYCLE 3D",
            styles["Title"]
        )
    )

    elements.append(
        Paragraph(
            "Automatic Engineering Report",
            styles["Heading2"]
        )
    )

    paragraph(
        "Process and Chemical Engineering - FST Settat"
    )

    paragraph(
        "Generated: "
        + datetime.now().strftime("%d/%m/%Y %H:%M")
    )

    # Introduction

    heading("1. Process Description")

    paragraph(
        "Simulation of an ammonia Rankine cycle "
        "using the Peng-Robinson equation of state "
        "for ocean thermal energy conversion."
    )

    # Material streams

    heading("2. Material Streams")

    rows = []

    for _, row in results.iterrows():

        rows.append([

            str(row["Stream"]),

            f"{row['Temperature (C)']:.3f}",

            f"{row['Pressure (atm)']:.4f}",

            f"{row['Mass flow (kg/s)']:.3f}",

            f"{row['Vapor fraction']:.4f}"

        ])

    add_table(

        ["Stream", "T (C)", "P (atm)",
         "Flow (kg/s)", "Vapor fraction"],

        rows,

        [65, 90, 100, 120, 125]
    )

    # Energy performance

    heading("3. Energy Performance")

    rows = [

        [str(key), f"{value:.6f}"]

        for key, value in perf.items()

    ]

    add_table(
        ["Indicator", "Value"],
        rows,
        [330, 170]
    )

    # DWSIM validation

    heading("4. DWSIM Model Validation")

    rows = []

    for _, row in comparison.iterrows():

        rows.append([

            str(row["Parameter"]),

            f"{row['DWSIM']:.4f}",

            f"{row['Python']:.4f}",

            f"{row['Relative error (%)']:.3f}",

            str(row["Status"])

        ])

    add_table(

        ["Parameter", "DWSIM", "Python",
         "Error (%)", "Status"],

        rows,

        [200, 75, 75, 75, 75]
    )

    # Diagnostics

    heading("5. Intelligent Diagnostics")

    for _, row in diagnostics.iterrows():

        paragraph(
            f"{row['Equipment']} - {row['Status']}"
        )

        paragraph(row["Diagnosis"])

        paragraph(
            "Recommendation: "
            + row["Recommendation"]
        )

    # Optimization

    heading("6. Process Optimization")

    if optimization and optimization.get("solution"):

        solution = optimization["solution"]

        before = optimization["before"]

        after = solution["result"]

        rows = []

        indicators = [

            "Plant net power (kW)",

            "Plant efficiency (%)",

            "Total heat transfer area (m²)",

            "Minimum approach (°C)"

        ]

        for key in indicators:

            rows.append([

                key.replace("²", "2"),

                f"{before.get(key, float('nan')):.4f}",

                f"{after.get(key, float('nan')):.4f}"

            ])

        add_table(

            ["Indicator", "Before", "After"],

            rows,

            [280, 110, 110]
        )

        heading("Optimized Operating Conditions")

        rows = [

            [key, f"{value:.5f}"]

            for key, value in solution["parameters"].items()

        ]

        add_table(

            ["Parameter", "Optimized value"],

            rows,

            [300, 200]
        )

        paragraph(
            "All configured constraints were satisfied "
            "by the selected candidate. A global optimum "
            "is not guaranteed."
        )

        paragraph(
            "Surface pump head: "
            + str(optimization["surface_head"])
            + " m; depth pump head: "
            + str(optimization["depth_head"])
            + " m."
        )

    else:

        paragraph(
            "No feasible optimization result "
            "available in the current session."
        )

    # Conclusion

    heading("7. Conclusion and Limitations")

    paragraph(
        "THERMOCYCLE 3D provides independent "
        "thermodynamic simulation, DWSIM comparison, "
        "process visualization, sensitivity analysis "
        "and engineering optimization."
    )

    paragraph(
        "Diagnostic thresholds are illustrative "
        "engineering screening criteria. Hydraulic "
        "parameters and heat transfer coefficients "
        "require industrial validation."
    )

    paragraph(
        "Optimization results represent a separate "
        "saved design scenario and may differ from "
        "the current cycle operating conditions."
    )

    document.build(elements)

    buffer.seek(0)

    return buffer.getvalue()


# ==========================================
# STREAMLIT DASHBOARD
# ==========================================

def render_engineering_report(results, perf):

    st.subheader(
        "Intelligent Diagnostics & Engineering Report"
    )

    st.caption(
        "Automatic Process Assessment | PDF Reporting"
    )

    diagnostics = analyze_process(
        results,
        perf
    )

    normal = (
        diagnostics["Status"] == "NORMAL"
    ).sum()

    warnings = (
        diagnostics["Status"] == "WARNING"
    ).sum()

    critical = (
        diagnostics["Status"] == "CRITICAL"
    ).sum()

    a, b, c = st.columns(3)

    a.metric("Normal", int(normal))

    b.metric("Warnings", int(warnings))

    c.metric("Critical", int(critical))

    st.divider()

    st.subheader("Automatic Process Diagnostics")

    for _, row in diagnostics.iterrows():

        message = (

            f"**{row['Equipment']}** — "

            f"{row['Diagnosis']}\n\n"

            f"Recommendation: {row['Recommendation']}"

        )

        if row["Status"] == "CRITICAL":

            st.error(message)

        elif row["Status"] == "WARNING":

            st.warning(message)

        else:

            st.success(message)

    st.caption(
        "Rule-based diagnostic screening. "
        "Thresholds are configurable engineering assumptions."
    )

    st.divider()

    st.subheader("Automatic Engineering Report")

    reference_results, reference_perf = simulate_cycle(
        **REFERENCE_CONDITIONS
    )

    comparison = compare_with_dwsim(
        reference_results,
        reference_perf
    )

    saved = st.session_state.get(
        "optimization_output"
    )

    optimization = (
        saved.get("output") if saved else None
    )

    if optimization and optimization.get("solution"):

        st.info(
            "The latest saved feasible optimization "
            "scenario is available for the report."
        )

    else:

        st.info(
            "Run Process Optimization to include "
            "optimized conditions in the report."
        )

    include_optimization = st.checkbox(
        "Include latest saved optimization scenario",
        value=True,
        key="report_include_optimization"
    )

    pdf = generate_report(

        results,

        perf,

        diagnostics,

        comparison,

        optimization if include_optimization else None

    )

    st.download_button(

        label="Download Engineering Report (PDF)",

        data=pdf,

        file_name="THERMOCYCLE_Engineering_Report.pdf",

        mime="application/pdf",

        use_container_width=True

    )

    st.download_button(

        label="Download Diagnostics (CSV)",

        data=diagnostics.to_csv(index=False),

        file_name="THERMOCYCLE_Diagnostics.csv",

        mime="text/csv",

        use_container_width=True

    )
