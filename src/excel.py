"""Build the two Excel workbooks (Spanish) from outputs/:
excel/84_Teoria_EMV_Chi2.xlsx        - máxima verosimilitud paso a paso (exponencial, lognormal, Weibull), bondad de ajuste χ²; trampas, traductor y funciones
excel/84_Esqueleto_Calibrador.xlsx   - los 73 tiempos entre caídas, estimadores, perfil de ln L, tablas observados vs esperados con DISTR.CHICUAD.CD y ejercicios
Formulas are stored in Excel's internal (English) form; Excel in Spanish shows them as DISTR.EXP.N, DISTR.LOGNORM, etc., with ';'.
"""
import datetime
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
XL = ROOT / "excel"
F = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="1F2430")
SOFT = PatternFill("solid", fgColor="EEF4F6")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
SRC = "Fuente: Yahoo Finance, 76 acciones de mi universo con diez años de datos (índice de igual peso), ene 2016 - dic 2026."


def font(cell, color=BLACK, bold=False, size=10, italic=False):
    cell.font = Font(name=F, color=color, bold=bold, size=size, italic=italic)


def title(ws, text, sub=None):
    ws["A1"] = text
    font(ws["A1"], bold=True, size=14)
    if sub:
        ws["A2"] = sub
        font(ws["A2"], color="5B6475", italic=True)


def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t)
        c.fill = HEAD
        font(c, WHITE, bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def put(ws, ref, v, color=BLACK, fmt=None, bold=False, fill=None, wrap=False):
    c = ws[ref]
    c.value = v
    font(c, color, bold)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def rows(ws, start, data, wrap=True, fmts=None):
    for i, r in enumerate(data):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=1 + j, value=v)
            font(c)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if fmts and fmts[j]:
                c.number_format = fmts[j]


import math  # noqa: E402

from openpyxl.chart import LineChart, Reference  # noqa: E402

NAMES = {"exponential": "Exponencial", "lognormal": "Lognormal", "weibull": "Weibull"}


def teoria(m):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapa"
    title(ws, "Proyecto 84 · Máxima verosimilitud y bondad de ajuste χ²: teoría masticada", "Probabilidad y Estadística (IIND2106) · Bloque 4: estimación puntual y pruebas de bondad de ajuste")
    rows(ws, 4, [
        ["Hoja", "Qué hay"],
        ["Derivacion", "ln L(θ) paso a paso para la exponencial y la lognormal (derivar, igualar a 0, despejar) y por qué la Weibull no tiene fórmula cerrada. Con un ejemplo de 8 datos que puedes cambiar."],
        ["Chi2", "La prueba de bondad de ajuste: celdas, esperados ≥ 5, estadístico, grados de libertad (restando parámetros estimados), valor p y valor crítico."],
        ["Trampas", "σ̂ de EMV divide por n, DISTR.EXP.N recibe λ, restar los parámetros en los gl, cola derecha, corrección para datos enteros, 'no rechazar' no es 'aceptar'."],
        ["Traductor", "Frases del enunciado → qué calcular → fórmula en Excel."],
        ["Excel_ES", "DISTR.EXP.N, DISTR.LOGNORM, DISTR.WEIBULL, DISTR.CHICUAD.CD, INV.CHICUAD.CD, LN, SUMAPRODUCTO, CONTAR.SI.CONJUNTO."],
        ["Cómo se evalúa", "Parciales en computador (opción múltiple e insertar valor) con Excel en español, Wolfram, GeoGebra y hoja de fórmulas. Redondea solo al final."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    widths(ws, [18, 110])

    ws = wb.create_sheet("Derivacion")
    title(ws, "Derivar ln L(θ), igualar a cero, despejar", "Ejemplo vivo: 8 tiempos entre caídas (días hábiles). Cambia los datos azules")
    sample = [1, 2, 4, 9, 15, 33, 60, 140]
    put(ws, "A4", "Datos x_i", bold=True)
    for i, v in enumerate(sample):
        put(ws, f"A{5 + i}", v, BLUE)
        put(ws, f"B{5 + i}", f"=LN(A{5 + i})", fmt="0.0000")
    put(ws, "B4", "ln x_i", bold=True)
    put(ws, "A13", "n")
    put(ws, "B13", "=COUNT(A5:A12)")
    put(ws, "A14", "Σ x")
    put(ws, "B14", "=SUM(A5:A12)")
    put(ws, "A15", "Σ ln x")
    put(ws, "B15", "=SUM(B5:B12)", fmt="0.0000")
    header(ws, 4, ["Paso", "Exponencial f(x) = λe^(−λx)", "Lognormal f(x) = exp(−(ln x − μ)²/(2σ²)) / (xσ√(2π))"], col=4)
    steps = [
        ["1. Verosimilitud", "L(λ) = Π λe^(−λx_i) = λⁿ e^(−λΣx)", "L(μ,σ) = Π f(x_i)"],
        ["2. Logaritmo", "ln L = n ln λ − λ Σx", "ln L = −Σ ln x − (n/2) ln(2πσ²) − Σ(ln x − μ)²/(2σ²)"],
        ["3. Derivar", "d ln L/dλ = n/λ − Σx", "∂/∂μ = Σ(ln x − μ)/σ² ; ∂/∂σ = −n/σ + Σ(ln x − μ)²/σ³"],
        ["4. Igualar a 0 y despejar", "λ̂ = n / Σx = 1 / x̄", "μ̂ = promedio de ln x ; σ̂² = Σ(ln x − μ̂)²/n"],
        ["5. Segunda derivada (máximo)", "−n/λ² < 0 ✓", "matriz hessiana negativa ✓"],
        ["6. Weibull", "No hay fórmula cerrada: k̂ resuelve 1/k + promedio(ln x) − Σxᵏ ln x / Σxᵏ = 0 (Solver o bisección); luego escala = (promedio de xᵏ)^(1/k)", ""],
    ]
    for i, r in enumerate(steps):
        for j, v in enumerate(r):
            c = ws.cell(row=5 + i, column=4 + j, value=v)
            font(c, bold=j == 0)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = THIN
        ws.row_dimensions[5 + i].height = 34
    header(ws, 12, ["Con los datos", "Exponencial", "Lognormal"], col=4)
    res = [("Estimador(es)", "=B13/B14", "=B15/B13"), ("σ̂ (lognormal, divide por n)", "", "=SQRT(SUMPRODUCT((B5:B12-F13)^2)/B13)"),
           ("ln L en el máximo", "=B13*LN(E13)-E13*B14", "=-B15-B13/2*LN(2*PI()*F14^2)-SUMPRODUCT((B5:B12-F13)^2)/(2*F14^2)"),
           ("ln L sumando ln f(x_i) una a una", "=SUMPRODUCT(LN(_xlfn.EXPON.DIST(A5:A12,E13,FALSE)))", "=SUMPRODUCT(LN(_xlfn.LOGNORM.DIST(A5:A12,F13,F14,FALSE)))"),
           ("Derivada en el máximo (debe ser 0)", "=B13/E13-B14", "=SUMPRODUCT(B5:B12-F13)/F14^2"),
           ("AIC = 2k − 2 ln L", "=2*1-2*E15", "=2*2-2*F15")]
    for i, (lab, a, b) in enumerate(res):
        r = 13 + i
        put(ws, f"D{r}", lab, bold=True)
        if a:
            put(ws, f"E{r}", a, fmt="0.0000")
        if b:
            put(ws, f"F{r}", b, fmt="0.0000")
    put(ws, "D20", "Lectura: las dos maneras de calcular ln L dan lo mismo y la derivada vale 0 en el estimador. El modelo con menor AIC explica mejor los datos (penalizando parámetros).", wrap=True)
    ws.merge_cells("D20:F20")
    ws.row_dimensions[20].height = 30
    widths(ws, [10, 10, 3, 30, 44, 56])

    ws = wb.create_sheet("Chi2")
    title(ws, "Prueba χ² de bondad de ajuste", "H₀: los datos vienen de la distribución ajustada. Se rechaza si χ² es grande")
    rows(ws, 4, [
        ["Paso", "Qué hacer", "En Excel"],
        ["1. Ajustar", "Estimar los parámetros por máxima verosimilitud.", "ver Derivacion"],
        ["2. Celdas", "Partir los datos en intervalos. Unir celdas hasta que cada una espere al menos 5 datos.", "—"],
        ["3. Observados", "Contar los datos de cada celda.", "CONTAR.SI.CONJUNTO(datos;\">\"&a;datos;\"<=\"&b)"],
        ["4. Esperados", "n × P(a < X ≤ b) con el modelo ajustado. Para datos enteros (días) usar a + 0,5 y b + 0,5.", "n*(DISTR.EXP.N(b+0,5;λ;VERDADERO)-DISTR.EXP.N(a-0,5;λ;VERDADERO))"],
        ["5. Estadístico", "χ² = Σ (O − E)² / E", "SUMA de las contribuciones"],
        ["6. Grados de libertad", "gl = celdas − 1 − parámetros estimados (1 en la exponencial, 2 en la lognormal y la Weibull).", "celdas-1-k"],
        ["7. Valor p", "P(χ²_gl > χ² observado): cola DERECHA.", "DISTR.CHICUAD.CD(χ²;gl)"],
        ["8. Decisión", "Si p < α, se rechaza H₀. Equivalente: χ² > valor crítico.", "INV.CHICUAD.CD(α;gl)"],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    widths(ws, [22, 70, 60])

    ws = wb.create_sheet("Trampas")
    title(ws, "Trampas de enunciado y cómo no caer", "Las que más aparecen en EMV y χ²")
    header(ws, 4, ["Trampa", "Cómo aparece", "Cómo detectarla", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["σ̂ de máxima verosimilitud", "\"estime σ por EMV\".", "Divide por n, no por n − 1. DESVEST.M da el insesgado (n − 1); DESVEST.P da el de EMV.", "n = 8: factor", "=SQRT(7/8)"],
        ["DISTR.EXP.N recibe λ", "\"tiempo medio entre caídas 37,5 días\".", "λ = 1/37,5. No pongas 37,5.", "P(T ≤ 10)", "=_xlfn.EXPON.DIST(10,1/37.5,TRUE)"],
        ["Grados de libertad", "χ² con parámetros estimados de los mismos datos.", "gl = celdas − 1 − k. Con 9 celdas y una exponencial: 7.", "Valor crítico 5%, gl 7", "=_xlfn.CHISQ.INV.RT(0.05,7)"],
        ["Cola equivocada", "DISTR.CHICUAD vs DISTR.CHICUAD.CD.", "El valor p es la cola DERECHA: DISTR.CHICUAD.CD(χ²; gl).", "χ² = 14,25, gl 7", "=_xlfn.CHISQ.DIST.RT(14.25,7)"],
        ["Esperados < 5", "Muchas celdas pequeñas.", "Une celdas vecinas antes de calcular; si no, el χ² se infla.", "—", "—"],
        ["Datos enteros", "\"días entre eventos\" con un modelo continuo.", "La celda 'de 4 a 8 días' es (3,5; 8,5] del modelo continuo.", "P(4 ≤ T ≤ 8), λ = 1/37,5", "=_xlfn.EXPON.DIST(8.5,1/37.5,TRUE)-_xlfn.EXPON.DIST(3.5,1/37.5,TRUE)"],
        ["\"No rechazo\" ≠ \"acepto\"", "\"la lognormal es la distribución correcta\".", "Solo dice que los datos no contradicen el modelo con ese α y ese n.", "—", "—"],
        ["Lognormal en Excel", "DISTR.LOGNORM(x; μ; σ; ...).", "μ y σ son de ln x, no de x.", "P(T ≤ 10), μ = 2,31, σ = 1,69", "=_xlfn.LOGNORM.DIST(10,2.31,1.69,TRUE)"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [26, 32, 58, 28, 14])

    ws = wb.create_sheet("Traductor")
    title(ws, "Traductor de palabras", "Del enunciado al cálculo")
    header(ws, 4, ["Frase en el enunciado", "Qué es", "En Excel (español)"])
    rows(ws, 5, [
        ["\"estime por máxima verosimilitud\"", "Derivar ln L, igualar a 0", "exponencial: 1/PROMEDIO(x)"],
        ["\"función de log-verosimilitud\"", "ln L(θ) = Σ ln f(x_i; θ)", "Escribe: =SUMAPRODUCTO(LN(DISTR.EXP.N(x;λ;FALSO)))"],
        ["\"¿los datos siguen una exponencial?\"", "Prueba χ² de bondad de ajuste", "DISTR.CHICUAD.CD(χ²;gl)"],
        ["\"frecuencias observadas y esperadas\"", "O = conteo ; E = n·P(celda)", "CONTAR.SI.CONJUNTO ; n*(F(b)−F(a))"],
        ["\"valor crítico al 5%\"", "χ²_{0,05; gl}", "INV.CHICUAD.CD(0,05;gl)"],
        ["\"¿qué modelo ajusta mejor?\"", "Mayor ln L o menor AIC = 2k − 2 ln L", "Escribe: =2*k-2*lnL"],
    ])
    widths(ws, [44, 40, 50])

    ws = wb.create_sheet("Excel_ES")
    title(ws, "Funciones de Excel en español para este tema", "Separador ';' · VERDADERO = acumulada · FALSO = densidad")
    header(ws, 4, ["Función (español)", "Sintaxis", "Qué devuelve", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["DISTR.EXP.N", "DISTR.EXP.N(x; λ; acumulado)", "Exponencial (λ es la tasa)", "DISTR.EXP.N(10;0,0267;VERDADERO)", "=_xlfn.EXPON.DIST(10,0.0267,TRUE)"],
        ["DISTR.LOGNORM", "DISTR.LOGNORM(x; μ; σ; acumulado)", "Lognormal con μ, σ de ln x", "DISTR.LOGNORM(10;2,31;1,69;VERDADERO)", "=_xlfn.LOGNORM.DIST(10,2.31,1.69,TRUE)"],
        ["DISTR.WEIBULL", "DISTR.WEIBULL(x; k; escala; acumulado)", "Weibull (forma k, escala)", "DISTR.WEIBULL(10;0,61;23,8;VERDADERO)", "=_xlfn.WEIBULL.DIST(10,0.61,23.8,TRUE)"],
        ["DISTR.CHICUAD.CD", "DISTR.CHICUAD.CD(x; gl)", "Valor p (cola derecha)", "DISTR.CHICUAD.CD(14,25;7)", "=_xlfn.CHISQ.DIST.RT(14.25,7)"],
        ["INV.CHICUAD.CD", "INV.CHICUAD.CD(α; gl)", "Valor crítico", "INV.CHICUAD.CD(0,05;7)", "=_xlfn.CHISQ.INV.RT(0.05,7)"],
        ["DESVEST.P", "DESVEST.P(rango)", "Desviación dividiendo por n (la de EMV)", "—", "—"],
        ["PRUEBA.CHICUAD", "PRUEBA.CHICUAD(obs; esp)", "Valor p con gl = celdas − 1 (¡no resta parámetros!)", "—", "—"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [20, 40, 46, 38, 14])
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    return wb


def esqueleto(m, d):
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    title(ws, "Proyecto 84 · Esqueleto: calibrar el tiempo entre caídas del mercado", "Fórmulas nativas; cambia los datos y todo se recalcula.")
    rows(ws, 4, [
        ["Convención", "Significado"],
        ["Texto azul", "Dato (tiempos entre caídas) o resultado de Python que Excel no despeja solo (k de Weibull)"],
        ["Texto negro", "Fórmula"],
        ["Texto verde", "Viene de otra hoja"],
        ["Fondo amarillo", "Celda para experimentar (α)"],
        ["Hojas", "Datos → EMV → Perfil → Chi2_Exponencial → Chi2_Lognormal → Chi2_Weibull → Umbrales → Ejercicios"],
        ["Fuente", SRC + f" Caída = un día con retorno de −{m['threshold'] * 100:.0f}% o peor; tiempo = días hábiles hasta la siguiente."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    font(ws["B5"], BLUE)
    font(ws["B7"], GREEN)
    ws["B8"].fill = YELLOW
    widths(ws, [18, 110])

    ws = wb.create_sheet("Datos")
    title(ws, f"Las {m['main']['events']} caídas y los {m['main']['gaps']} tiempos entre ellas", SRC)
    header(ws, 4, ["#", "Fecha de la caída", "Días hábiles hasta la siguiente", "ln(días)"])
    ev = m["event_dates"]
    g = d["gaps"]
    for i, x in enumerate(g):
        r = 5 + i
        put(ws, f"A{r}", i + 1)
        put(ws, f"B{r}", datetime.date.fromisoformat(ev[i]), BLUE, "yyyy-mm-dd")
        put(ws, f"C{r}", int(x), BLUE)
        put(ws, f"D{r}", f"=LN(C{r})", fmt="0.0000")
    L = 4 + len(g)
    X, LX = f"Datos!$C$5:$C${L}", f"Datos!$D$5:$D${L}"
    widths(ws, [6, 16, 26, 12])

    ws = wb.create_sheet("EMV")
    title(ws, "Estimadores de máxima verosimilitud y comparación de modelos", "Fórmulas cerradas para la exponencial y la lognormal; la Weibull se resuelve numéricamente")
    W = m["main"]["weibull"]["params"]
    rr = [("n (tiempos)", f"=COUNT({X})", "0"), ("Σ x", f"=SUM({X})", "#,##0"), ("x̄ (días entre caídas)", f"=AVERAGE({X})", "0.00"),
          ("λ̂ = 1/x̄", "=1/B6", "0.00000"), ("μ̂ = promedio de ln x", f"=AVERAGE({LX})", "0.0000"),
          ("σ̂ = √(Σ(ln x − μ̂)²/n)  (= DESVEST.P)", f"=SQRT(SUMPRODUCT(({LX}-B8)^2)/B4)", "0.0000"),
          ("k̂ Weibull (Python, bisección)", W["k"], "0.0000"), ("escala Weibull = (promedio de x^k)^(1/k)", f"=SUMPRODUCT({X}^B10)/B4", "0.0000")]
    for i, (lab, f, fm) in enumerate(rr):
        put(ws, f"A{4 + i}", lab)
        put(ws, f"B{4 + i}", f, BLUE if i == 6 else BLACK, fm, bold=i in (3, 4, 5, 6))
    ws["B11"].value = f"=(SUMPRODUCT({X}^B10)/B4)^(1/B10)"
    header(ws, 13, ["Modelo", "Parámetros", "ln L", "AIC = 2k − 2 ln L", "Comprobación: derivada en el máximo"])
    put(ws, "A14", "Exponencial", bold=True)
    put(ws, "B14", 1)
    put(ws, "C14", f"=B4*LN(B7)-B7*B5", fmt="0.00")
    put(ws, "E14", "=B4/B7-B5", fmt="0.000000")
    put(ws, "A15", "Lognormal", bold=True)
    put(ws, "B15", 2)
    put(ws, "C15", f"=-SUM({LX})-B4/2*LN(2*PI()*B9^2)-SUMPRODUCT(({LX}-B8)^2)/(2*B9^2)", fmt="0.00")
    put(ws, "E15", f"=SUM({LX})-B4*B8", fmt="0.000000")
    put(ws, "A16", "Weibull", bold=True)
    put(ws, "B16", 2)
    put(ws, "C16", f"=B4*(LN(B10)-B10*LN(B11))+(B10-1)*SUM({LX})-SUMPRODUCT(({X}/B11)^B10)", fmt="0.00")
    put(ws, "E16", f"=1/B10+B8-SUMPRODUCT({X}^B10,{LX})/SUMPRODUCT({X}^B10)", fmt="0.000000")
    for r in (14, 15, 16):
        put(ws, f"D{r}", f"=2*B{r}-2*C{r}", fmt="0.00")
    put(ws, "A18", "Mejor modelo por AIC")
    put(ws, "B18", "=INDEX(A14:A16,MATCH(MIN(D14:D16),D14:D16,0))", bold=True, fill=SOFT)
    put(ws, "A20", "Lectura: k̂ < 1 en la Weibull significa que el riesgo de otra caída es mayor justo después de una caída. La exponencial (k = 1) supone que el mercado no tiene memoria.", wrap=True)
    ws.merge_cells("A20:E20")
    ws.row_dimensions[20].height = 30
    widths(ws, [42, 14, 12, 18, 30])

    ws = wb.create_sheet("Perfil")
    title(ws, "ln L(λ) de la exponencial: el máximo está en 1/x̄", "Tabla de λ y su log-verosimilitud; el gráfico muestra la curva")
    put(ws, "A4", "n")
    put(ws, "B4", "=EMV!B4", GREEN)
    put(ws, "A5", "Σ x")
    put(ws, "B5", "=EMV!B5", GREEN)
    put(ws, "A6", "λ̂")
    put(ws, "B6", "=EMV!B7", GREEN, "0.00000")
    header(ws, 8, ["λ", "ln L(λ) = n ln λ − λ Σx", "¿Dentro del intervalo 95%? (ln L ≥ máx − 1,92)"])
    for i in range(41):
        r = 9 + i
        put(ws, f"A{r}", f"=$B$6*(0.4+{i}*0.04)", fmt="0.00000")
        put(ws, f"B{r}", f"=$B$4*LN(A{r})-A{r}*$B$5", fmt="0.00")
        put(ws, f"C{r}", f"=IF(B{r}>=$B$4*LN($B$6)-$B$6*$B$5-1.92,\"Sí\",\"\")")
    ch = LineChart()
    ch.title = "ln L(λ)"
    ch.height, ch.width = 8, 16
    ch.add_data(Reference(ws, min_col=2, min_row=8, max_row=49), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=9, max_row=49))
    ch.x_axis.number_format = "0.000"
    ws.add_chart(ch, "E8")
    widths(ws, [12, 24, 36])

    for key, sheet, cdf in (("exponential", "Chi2_Exponencial", "_xlfn.EXPON.DIST({x},EMV!$B$7,TRUE)"),
                            ("lognormal", "Chi2_Lognormal", "_xlfn.LOGNORM.DIST({x},EMV!$B$8,EMV!$B$9,TRUE)"),
                            ("weibull", "Chi2_Weibull", "_xlfn.WEIBULL.DIST({x},EMV!$B$10,EMV!$B$11,TRUE)")):
        res = m["main"][key]
        ws = wb.create_sheet(sheet)
        title(ws, f"Observados vs esperados: {NAMES[key]}", "Celdas unidas hasta que cada una espere al menos 5 tiempos. Días enteros: la celda a..b es (a − 0,5; b + 0,5] del modelo; la primera empieza en 0")
        put(ws, "A4", "α")
        put(ws, "B4", 0.05, BLUE, "0%", fill=YELLOW)
        put(ws, "A5", "n")
        put(ws, "B5", "=EMV!B4", GREEN)
        header(ws, 7, ["Desde (días)", "Hasta (días)", "Observados", "P(celda)", "Esperados", "(O − E)²/E"])
        cells = res["cells"]
        for i, c in enumerate(cells):
            r = 8 + i
            put(ws, f"A{r}", c["from"], BLUE)
            last = c["to"] is None
            put(ws, f"B{r}", "∞" if last else c["to"], BLUE)
            if last:
                put(ws, f"C{r}", f"=COUNTIFS({X},\">=\"&A{r})")
                put(ws, f"D{r}", "=1-" + cdf.format(x=f"A{r}-0.5"), fmt="0.0000")
            else:
                put(ws, f"C{r}", f"=COUNTIFS({X},\">=\"&A{r},{X},\"<=\"&B{r})")
                if i == 0:      # the first cell starts at 0 so the cells cover the whole model
                    put(ws, f"D{r}", "=" + cdf.format(x=f"B{r}+0.5"), fmt="0.0000")
                else:
                    put(ws, f"D{r}", "=" + cdf.format(x=f"B{r}+0.5") + "-" + cdf.format(x=f"A{r}-0.5"), fmt="0.0000")
            put(ws, f"E{r}", f"=$B$5*D{r}", fmt="0.00")
            put(ws, f"F{r}", f"=(C{r}-E{r})^2/E{r}", fmt="0.00")
        T = 8 + len(cells)
        put(ws, f"A{T}", "Total", bold=True)
        put(ws, f"C{T}", f"=SUM(C8:C{T - 1})", bold=True)
        put(ws, f"E{T}", f"=SUM(E8:E{T - 1})", fmt="0.00", bold=True)
        put(ws, f"F{T}", f"=SUM(F8:F{T - 1})", fmt="0.00", bold=True)
        out = [("χ² calculado", f"=F{T}", "0.00"), ("Parámetros estimados (k)", res["k"], "0"), ("gl = celdas − 1 − k", f"={len(cells)}-1-H9", "0"),
               ("Valor p = DISTR.CHICUAD.CD(χ²; gl)", "=_xlfn.CHISQ.DIST.RT(I8,I10)", "0.00E+00"), ("Valor crítico = INV.CHICUAD.CD(α; gl)", "=_xlfn.CHISQ.INV.RT(B4,I10)", "0.00"),
               ("Decisión", "=IF(I11<B4,\"Rechazo H₀: los datos no siguen esta distribución\",\"No rechazo H₀\")", None)]
        for i, (lab, f, fm) in enumerate(out):
            put(ws, f"H{8 + i}", lab, bold=i in (0, 5))
            if i == 1:
                put(ws, f"I{8 + i}", f, BLUE)
                ws[f"H{9}"].value = lab
                ws["H9"].value = "Parámetros estimados (k)"
            else:
                put(ws, f"I{8 + i}", f, fmt=fm, bold=i in (0, 5), fill=SOFT if i == 5 else None)
        ws["I10"].value = f"={len(cells)}-1-I9"
        widths(ws, [12, 12, 12, 10, 11, 11, 3, 36, 40])

    ws = wb.create_sheet("Umbrales")
    title(ws, "¿Cambia la conclusión con el tamaño de la caída?", "Resultados de Python (src/run.py) para el mismo índice")
    header(ws, 4, ["Caída mínima", "Caídas", "Tiempo medio (días)", "p exponencial", "p lognormal", "p Weibull", "k̂ Weibull", "Mejor AIC"])
    for i, (th, v) in enumerate(m["thresholds"].items()):
        r = 5 + i
        best = min(("exponential", "lognormal", "weibull"), key=lambda k: v[k]["aic"])
        vals = [float(th), v["events"], v["mean_gap"], v["exponential"]["p"], v["lognormal"]["p"], v["weibull"]["p"], v["weibull_k"], NAMES[best]]
        fm = ["0.0%", "0", "0.0", "0.00E+00", "0.0000", "0.0000", "0.000", None]
        for j, (x, f) in enumerate(zip(vals, fm)):
            put(ws, f"{get_column_letter(1 + j)}{r}", x, BLUE, f)
    widths(ws, [12, 9, 18, 14, 13, 12, 11, 14])
    return wb


def ejercicios(wb):
    ws = wb.create_sheet("Ejercicios")
    title(ws, "Ejercicios tipo parcial (con respuesta)", "Intenta primero sin mirar; los datos en azul vienen del enunciado.")
    ex = [
        ("1. EMV exponencial", "En 10 años hubo 73 tiempos entre caídas que suman 2.737 días hábiles. Si el tiempo es exponencial, ¿cuál es el estimador de máxima verosimilitud de λ? 5 decimales.",
         [("n", 73), ("Σ x", 2737)], "=ROUND(B{0}/B{1},5)", "Trampa: λ̂ = n/Σx = 1/x̄, no x̄."),
        ("2. Log-verosimilitud", "Con los datos del punto 1, ¿cuál es ln L(λ̂)? 2 decimales.",
         [("n", 73), ("Σ x", 2737)], "=ROUND(B{0}*LN(B{0}/B{1})-B{0},2)", "Trampa: en el máximo, λ̂Σx = n, así que ln L = n ln λ̂ − n."),
        ("3. σ̂ de EMV", "Los logaritmos de 5 tiempos son 0; 1,1; 2,3; 3,0; 4,1. ¿Cuál es σ̂ de máxima verosimilitud de la lognormal? 4 decimales.",
         [("ln x₁", 0), ("ln x₂", 1.1), ("ln x₃", 2.3), ("ln x₄", 3.0), ("ln x₅", 4.1)], "=ROUND(_xlfn.STDEV.P(B{0}:B{4}),4)", "Trampa: DESVEST.P (divide por n), no DESVEST.M."),
        ("4. Esperado en una celda", "Con λ = 1/37,5 y n = 73, ¿cuántos tiempos de 4 a 8 días (enteros) se esperan? 2 decimales.",
         [("λ", 1 / 37.5), ("n", 73), ("Desde", 4), ("Hasta", 8)], "=ROUND(B{1}*(_xlfn.EXPON.DIST(B{3}+0.5,B{0},TRUE)-_xlfn.EXPON.DIST(B{2}-0.5,B{0},TRUE)),2)", "Trampa: la celda 4..8 es (3,5; 8,5] del modelo continuo."),
        ("5. Grados de libertad", "Una prueba χ² con 10 celdas para una lognormal ajustada con los mismos datos da χ² = 14,25. ¿Valor p? 4 decimales.",
         [("χ²", 14.25), ("Celdas", 10), ("Parámetros", 2)], "=ROUND(_xlfn.CHISQ.DIST.RT(B{0},B{1}-1-B{2}),4)", "Trampa: gl = 10 − 1 − 2 = 7, no 9."),
        ("6. Valor crítico", "¿Cuál es el valor crítico de una χ² al 5% con 7 grados de libertad? 3 decimales.",
         [("α", 0.05), ("gl", 7)], "=ROUND(_xlfn.CHISQ.INV.RT(B{0},B{1}),3)", "Trampa: INV.CHICUAD.CD (cola derecha), no INV.CHICUAD."),
    ]
    header(ws, 4, ["Ejercicio", "Dato", "Valor"])
    r = 5
    for name, text, data, formula, trap in ex:
        put(ws, f"A{r}", name, bold=True, fill=SOFT)
        ws.merge_cells(f"A{r}:F{r}")
        r += 1
        put(ws, f"A{r}", text, wrap=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 46
        r += 1
        cells = []
        for lab, v in data:
            put(ws, f"A{r}", lab)
            put(ws, f"B{r}", v, BLUE, "0.00000" if isinstance(v, float) and v < 0.1 and v > 0 else "#,##0.##")
            cells.append(r)
            r += 1
        put(ws, f"A{r}", "Respuesta", bold=True)
        put(ws, f"B{r}", formula.format(*cells), fmt="0.#####", bold=True, fill=YELLOW)
        r += 1
        put(ws, f"A{r}", trap, wrap=True)
        font(ws[f"A{r}"], color="B3412E", italic=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 30
        r += 2
    widths(ws, [48, 16, 14, 14, 14, 14])


def main():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    d = json.loads((ROOT / "outputs" / "chart_data.json").read_text())
    XL.mkdir(exist_ok=True)
    teoria(m).save(XL / "84_Teoria_EMV_Chi2.xlsx")
    wb = esqueleto(m, d)
    ejercicios(wb)
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    wb.save(XL / "84_Esqueleto_Calibrador.xlsx")


if __name__ == "__main__":
    main()
