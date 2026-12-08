## Como rodar

```
pip install -r requirements.txt
python instancia.py
```

é pra salvar num resultado.json

## Dados

- pátios 1, 4, 6 e 7 já existem, 2, 3 e 5 são candidatos
- comprimento inicial 3 km (o 6 tem 2 km), candidatos 0
- apto se tiver pelo menos 2,5 km (trem de 2,2 km + 0,3 km de folga)
- distâncias: 20, 14, 8, 16, 14 e 16 km, a 40 km/h
- k = 0,8, t_lic = 10 min, t_ind = 0
- demanda: 6, 7,5 e 10 pares de trens por dia (anos 1, 2 e 3)
- α = 0,90
- custos: g = 9 kk, f = 1 kk, c = 2,8 kk por km
- taxa de desconto de 10% ao ano

## Resultado

- ano 1: nada
- ano 2: ampliar o pátio 6 em 0,5 km (R$ 2,18 mi)
- ano 3: construir o pátio 2 (R$ 14,05 mi)

custo total: R$ 16,23 mi
