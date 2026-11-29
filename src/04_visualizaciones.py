"""Generación reproducible de visualizaciones de riesgo crediticio (LendingClub)."""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

DATA_FILE = Path("data/lending_club_limpio.csv")
IMG_DIR = Path("img")

COLOR_BAR = "#4A4A4A"
COLOR_BLUE = "#1F4E79"
COLOR_RED = "#C0392B"
COLOR_GRAY = "#95A5A6"


def cargar_datos(ruta: Path) -> pd.DataFrame:
    """Carga el dataset limpio y valida las columnas requeridas."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró '{ruta}'. Ejecuta primero 01_limpieza_datos.ipynb."
        )
    cols = ["grade", "purpose", "issue_d", "default_flag"]
    df = pd.read_csv(ruta, usecols=cols, parse_dates=["issue_d"])
    return df


def plot_pareto_grade(df: pd.DataFrame, output_path: Path) -> None:
    """Genera el gráfico de Pareto de morosos absolutos y % acumulado por grade."""
    pareto = (
        df.groupby("grade", as_index=False)["default_flag"]
        .sum()
        .rename(columns={"default_flag": "morosos"})
        .sort_values("morosos", ascending=False)
        .reset_index(drop=True)
    )
    pareto["pct_acumulado"] = 100.0 * pareto["morosos"].cumsum() / pareto["morosos"].sum()

    fig, ax1 = plt.subplots(figsize=(11, 6), dpi=150)

    ax1.bar(pareto["grade"], pareto["morosos"], color=COLOR_BAR, width=0.72)
    ax1.set_xlabel("Grade", fontsize=11)
    ax1.set_ylabel("Morosos absolutos", fontsize=11, color=COLOR_BAR)
    ax1.tick_params(axis="y", labelcolor=COLOR_BAR)
    ax1.set_ylim(0, pareto["morosos"].max() * 1.12)

    ax2 = ax1.twinx()
    ax2.plot(
        pareto["grade"],
        pareto["pct_acumulado"],
        color=COLOR_BLUE,
        marker="o",
        linewidth=2.2,
    )
    ax2.set_ylabel("% acumulado de la mora", fontsize=11, color=COLOR_BLUE)
    ax2.tick_params(axis="y", labelcolor=COLOR_BLUE)
    ax2.set_ylim(0, 108)

    ax2.axhline(80, color=COLOR_RED, linestyle="--", linewidth=1, alpha=0.8)
    ax2.text(
        len(pareto) - 1.35,
        82,
        "80%",
        color=COLOR_RED,
        fontsize=10,
        ha="right",
    )

    for idx, row in pareto.iterrows():
        offset = 3.5 if idx < len(pareto) - 1 else -5.5
        weight = "bold" if row["grade"] == "B" else "normal"
        ax2.annotate(
            f"{row['pct_acumulado']:.1f}%",
            xy=(idx, row["pct_acumulado"]),
            xytext=(0, offset),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            fontweight=weight,
            color=COLOR_BLUE,
        )

    ax1.set_title(
        "Concentración de la mora por grade (Pareto)",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def plot_cohortes_anual(df: pd.DataFrame, output_path: Path) -> None:
    """Genera la evolución anual de la tasa de mora con detección de cohortes no confiables."""
    cohortes = (
        df.assign(anio=df["issue_d"].dt.year)
        .groupby("anio", as_index=False)
        .agg(cantidad=("default_flag", "size"), tasa=("default_flag", "mean"))
        .sort_values("anio")
        .reset_index(drop=True)
    )
    cohortes["tasa_pct"] = cohortes["tasa"] * 100.0
    cohortes["delta"] = cohortes["tasa_pct"].diff()
    tasa_base = df["default_flag"].mean() * 100.0

    anios_no_confiables = {cohortes["anio"].min(), cohortes["anio"].max()}

    fig, ax = plt.subplots(figsize=(11, 6), dpi=150)

    ax.plot(
        cohortes["anio"],
        cohortes["tasa_pct"],
        color=COLOR_BAR,
        linewidth=2,
        zorder=2,
    )

    for _, row in cohortes.iterrows():
        anio = int(row["anio"])
        if anio in anios_no_confiables:
            color = COLOR_GRAY
        elif np.isfinite(row["delta"]) and row["delta"] > 0:
            color = COLOR_RED
        else:
            color = COLOR_BLUE
        ax.scatter(anio, row["tasa_pct"], color=color, s=75, zorder=3)

    # Leyenda sin superposición en zona superior central
    legend_handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_RED, markersize=8, label="Subió (deterioro)"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_BLUE, markersize=8, label="Bajó (mejora)"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_GRAY, markersize=8, label="Dato no confiable"),
    ]
    ax.legend(handles=legend_handles, loc="upper center", frameon=True, ncol=3, fontsize=9.5)

    # Línea de tasa base
    ax.axhline(tasa_base, color=COLOR_GRAY, linestyle=":", linewidth=1.2)
    ax.text(
        cohortes["anio"].min() + 0.1,
        tasa_base + 0.4,
        f"Base {tasa_base:.1f}%",
        color=COLOR_GRAY,
        fontsize=9.5,
    )

    # Quiebre 2014
    ax.axvline(2014, color=COLOR_RED, linestyle="--", linewidth=1, alpha=0.75)
    ax.text(2014.12, cohortes["tasa_pct"].min() + 0.3, "Quiebre 2014", color=COLOR_RED, fontsize=9.5)

    # Anotaciones explícitas para ambos extremos no confiables (2007 y 2018)
    fila_ini = cohortes.iloc[0]
    ax.annotate(
        f"Muestra inicial reducida\n(n={int(fila_ini['cantidad']):,})",
        xy=(fila_ini["anio"], fila_ini["tasa_pct"]),
        xytext=(fila_ini["anio"] + 1.0, fila_ini["tasa_pct"] - 1.5),
        arrowprops=dict(arrowstyle="->", color=COLOR_GRAY),
        fontsize=9,
        color="#555555",
    )

    fila_fin = cohortes.iloc[-1]
    ax.annotate(
        "Cohorte incompleta\n(no confiable)",
        xy=(fila_fin["anio"], fila_fin["tasa_pct"]),
        xytext=(fila_fin["anio"] - 1.9, fila_fin["tasa_pct"] - 1.5),
        arrowprops=dict(arrowstyle="->", color=COLOR_GRAY),
        fontsize=9,
        color="#555555",
        ha="center",
    )

    ax.set_title(
        "Evolución de la tasa de mora por cohorte anual",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Año de emisión", fontsize=11)
    ax.set_ylabel("Tasa de default (%)", fontsize=11)
    ax.set_ylim(cohortes["tasa_pct"].min() - 1.8, cohortes["tasa_pct"].max() + 2.5)
    ax.grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def plot_tail_risk(df: pd.DataFrame, output_path: Path, min_n: int = 500) -> None:
    """Genera el heatmap de tasa de mora por Grade x Purpose filtrando grupos >= min_n."""
    resumen = (
        df.groupby(["grade", "purpose"], as_index=False)
        .agg(cantidad=("default_flag", "size"), tasa=("default_flag", "mean"))
    )
    resumen = resumen[resumen["cantidad"] >= min_n].copy()
    resumen["tasa_pct"] = resumen["tasa"] * 100.0

    pivot = (
        resumen.pivot(index="grade", columns="purpose", values="tasa_pct")
        .reindex(["A", "B", "C", "D", "E", "F", "G"])
        .dropna(axis=1, how="all")
    )

    fig, ax = plt.subplots(figsize=(12, 6), dpi=150)
    sns.heatmap(
        pivot,
        annot=True,
        fmt=".1f",
        cmap="Reds",
        linewidths=0.6,
        linecolor="white",
        cbar_kws={"label": "Tasa de default (%)"},
        ax=ax,
    )
    ax.set_title(
        f"Tail Risk: tasa de mora (%) por Grade × Purpose (n ≥ {min_n})",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Purpose (propósito del préstamo)", fontsize=11)
    ax.set_ylabel("Grade", fontsize=11)
    plt.xticks(rotation=35, ha="right")
    plt.yticks(rotation=0)

    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    df = cargar_datos(DATA_FILE)

    plot_pareto_grade(df, IMG_DIR / "01_pareto_grade.png")
    plot_cohortes_anual(df, IMG_DIR / "02_cohortes_anual.png")
    plot_tail_risk(df, IMG_DIR / "03_tail_risk.png")
    print(f"Gráficos regenerados correctamente en '{IMG_DIR}/'.")


if __name__ == "__main__":
    main()