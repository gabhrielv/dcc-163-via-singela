"""
rodar:  python instancia.py
saida: imprime a solução e grava resultado.json na mesma pasta deste arquivo
"""
import json
from pathlib import Path

import pulp

OUT = Path(__file__).resolve().parent

# conjuntos
N = [1, 2, 3, 4, 5, 6, 7]          # pátios, no sentido exportação
N1 = [1, 4, 6, 7]                  # existentes
N2 = [2, 3, 5]                     # candidatos
H = [1, 2, 3]                      # períodos (em anos)

# parâmetros
# estimativas
ell = {1: 3.0, 2: 0.0, 3: 0.0, 4: 3.0, 5: 0.0, 6: 2.0, 7: 3.0}   # comprimento inicial (em km); 6 = pátio antigo
TREM, FOLGA = 2.2, 0.3                                            # maior trem (em km) e margem δ (em km tb)
L = {(h, j): TREM + FOLGA for h in H for j in N}                  # eq. (2): min{Lexp, Limp} + δ

# distância entre j-1 e j, percorrida a 40 km/h; u_{h,1} = 0
VEL = 40
dist = {2: 20, 3: 14, 4: 8, 5: 16, 6: 14, 7: 16}
u_trecho = {1: 0, **{j: round(km / VEL * 60, 6) for j, km in dist.items()}}   # minutos
uexp = {(h, j): u_trecho[j] for h in H for j in N}
uimp = {(h, j): u_trecho[j] for h in H for j in N}
tlic = {(h, j): 10 for h in H for j in N}                         # licenciamento (eh em min)
k = {(h, j): 0.8 for h in H for j in N}                           # eficiencia operacional

# tempo de indisponibilidade t^ind = 0: a restrição (21) do artigo usa 1440 no lugar de (1440 - t^ind)
dem = {1: 6.0, 2: 7.5, 3: 10.0}                                   # pares de trens/dia
d = {(h, j): (dem[h] if j > 1 else 0.0) for h in H for j in N}
alpha = 0.90

# taxa de desconto de 10% ao ano
taxa = 0.10                                                       # custos em valor presente
desc = {h: 1 / (1 + taxa) ** (h - 1) for h in H}
G, F, CKM = 9.0, 1.0, 2.8                                         # em kk, pátio novo de 2,5 km = 17
g = {(h, j): G * desc[h] for h in H for j in N2}                  # fixo de construção (kk)
f = {(h, j): F * desc[h] for h in H for j in N}                   # fixo de ampliação (kk)
c = {(h, j): CKM * desc[h] for h in H for j in N}                 # por km (R$ mi/km)

M_w, M_v, M_sat = 5.0, 10.0, 10.0                                 # big-M (limites validos)

#modelo
m = pulp.LpProblem("expansao_via_singela", pulp.LpMinimize)
V = m.add_variable
z = {(h, j): V(f"z_{h}_{j}", cat="Binary") for h in H for j in N2}
x = {(h, j): V(f"x_{h}_{j}", cat="Binary") for h in H for j in N}
w = {(h, j): V(f"w_{h}_{j}", lowBound=0) for h in H for j in N}
v = {(h, j): V(f"v_{h}_{j}", lowBound=0) for h in H for j in N}
y = {(h, j): V(f"y_{h}_{j}", cat="Binary") for h in H for j in N}
s = {(h, j, i): V(f"s_{h}_{j}_{i}", cat="Binary") for h in H for j in N for i in N if i <= j}
texp = {(h, j): V(f"texp_{h}_{j}", lowBound=0) for h in H for j in N}
timp = {(h, j): V(f"timp_{h}_{j}", lowBound=0) for h in H for j in N}

m += (pulp.lpSum(g[h, j] * z[h, j] for h in H for j in N2)
      + pulp.lpSum(f[h, j] * x[h, j] + c[h, j] * w[h, j] for h in H for j in N))          # (5)

for j in N2:
    m += pulp.lpSum(z[h, j] for h in H) <= 1                                              # (6)
    for h in H:
        m += x[h, j] <= pulp.lpSum(z[kk, j] for kk in H if kk <= h)                       # (7)
        m += x[h, j] - z[h, j] >= 0                                                       # (8)
for h in H:
    for j in N:
        m += w[h, j] <= M_w * x[h, j]                                                     # (9)
        if h == 1:
            m += v[1, j] == ell[j] + w[1, j]                                              # (10)
        else:
            m += v[h, j] == v[h - 1, j] + w[h, j]                                         # (11)
        m += v[h, j] >= L[h, j] * x[h, j]                                                 # (12)
        m += v[h, j] - L[h, j] <= M_v * y[h, j]                                           # (13)
        m += v[h, j] - L[h, j] >= -M_v * (1 - y[h, j])                                    # (14)
        m += s[h, j, j] - y[h, j] == 0                                                    # (15)
        for i in N:
            if i < j:
                m += s[h, j, i] >= s[h, j, i + 1] - y[h, i]                               # (16)
                m += s[h, j, i] - s[h, j, i + 1] <= 0                                     # (17)
                m += s[h, j, i] <= 1 - y[h, i]                                            # (18)
        m += texp[h, j] == pulp.lpSum(uexp[h, i] * s[h, j, i] for i in N if i <= j)       # (19)
        m += timp[h, j] == pulp.lpSum(uimp[h, i] * s[h, j, i] for i in N if i <= j)       # (20)
        for i in N:
            if i <= j:
                m += alpha >= (d[h, i] / (1440 * k[h, i])) * (texp[h, j] + timp[h, j] + tlic[h, j]) \
                    - M_sat * (1 - s[h, j, i])                                            # (21)

stats = m.solve(pulp.HiGHS(msg=False))
status = pulp.LpSolveStatus(getattr(stats, "status", stats)).name
print("status:", status, "| custo ótimo:", round(pulp.value(m.objective), 2))

#relatório
def saturacoes(aptos, h):
    """Saturação de Colson em cada trecho entre pátios aptos consecutivos, com a demanda do período h."""
    out = []
    for a, b in zip(aptos, aptos[1:]):
        T = sum(uexp[h, i] + uimp[h, i] for i in N if a < i <= b)
        out.append({"de": a, "ate": b, "T": T, "saturacao": round(dem[h] * (T + tlic[h, b]) / (1440 * k[h, b]), 3)})
    return out


res = {"status": status, "custo": round(pulp.value(m.objective), 4), "periodos": {},
       "dados": {"u_trecho": u_trecho, "dist_km": dist, "vel": VEL, "ell": ell, "trem": TREM, "folga": FOLGA,
                 "L": TREM + FOLGA, "k": 0.8, "tlic": 10, "tind": 0, "alpha": alpha,
                 "demanda": dem, "taxa_desconto": taxa, "g": G, "f": F, "c": CKM}}
aptos_antes = [j for j in N1 if ell[j] >= L[1, j]]
for h in H:
    aptos = [j for j in N if y[h, j].value() > 0.5]
    obras = []
    for j in N:
        if x[h, j].value() > 0.5:
            tipo = "construção" if (j in N2 and z[h, j].value() > 0.5) else "ampliação"
            custo = (g[h, j] if tipo == "construção" else 0) + f[h, j] + c[h, j] * w[h, j].value()
            obras.append({"patio": j, "tipo": tipo, "km": round(w[h, j].value(), 3), "custo": round(custo, 2)})
    trechos = []
    for a, b in zip(aptos, aptos[1:]):
        T = texp[h, b].value() + timp[h, b].value()
        sat = dem[h] * (T + tlic[h, b]) / (1440 * k[h, b])
        trechos.append({"de": a, "ate": b, "T": round(T, 1), "saturacao": round(sat, 3)})
    comp = {j: round(v[h, j].value(), 3) for j in N}
    sem_obra = saturacoes(aptos_antes, h)
    aptos_antes = aptos
    res["periodos"][h] = {"demanda": dem[h], "aptos": aptos, "obras": obras, "trechos": trechos,
                          "trechos_sem_obra": sem_obra, "comprimentos": comp}
    print(f"\nperíodo {h} | demanda {dem[h]} pares/dia | aptos: {aptos}")
    for o in obras:
        print(f"   {o['tipo']} do pátio {o['patio']}: {o['km']} km, custo {o['custo']}")
    for t in trechos:
        print(f"   trecho {t['de']}–{t['ate']}: T = {t['T']} min, saturação = {t['saturacao']:.3f}")
    print("   sem obra nova:", ", ".join(f"{t['de']}–{t['ate']}: {t['saturacao']:.3f}" for t in sem_obra))

OUT.mkdir(exist_ok=True)
(OUT / "resultado.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
