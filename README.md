# Dekompozimi Torso me NSGA-II

**Studentja:** Arijola Krasniqi  
**Lenda:** Design and Analysis of Algorithms (DAA) / Projekt Semestral  
**Problemi:** ESA SpOC-3 Challenge 1 - Torso Decompositions

## Permbledhje

Ky projekt perdor NSGA-II per te gjetur renditje te kulmeve dhe pragje `t` per grafet e sfides ESA. Torsoja permban kulmet nga pozita `t` deri ne fund te renditjes. Algoritmi kerkon njekohesisht `t` sa me te vogel dhe gjeresi torsoje sa me te vogel. Meqenese keto objektiva mund te kene kompromis, rezultati eshte nje front Pareto me zgjidhje jo te dominuara.

NSGA-II krijon popullata zgjidhjesh dhe i permireson ato me selektim, kryqezim dhe mutacion. Opsioni `--heuristic-init` nis nje pjese te popullates me renditje Minimum Degree; pa kete opsion perdoret inicializimi standard i rastesishem.

## Struktura

- `torso_decomposition/graph.py` - lexon dhe ruan grafet.
- `torso_decomposition/evaluation.py` - nderton torso-n dhe llogarit objektivat.
- `torso_decomposition/nsga2.py` - implementon NSGA-II dhe operatoret gjenetike.
- `torso_decomposition/scoring.py` - llogarit hypervolume-in dhe ESA score-in.
- `torso_decomposition/exporter.py` - kontrollon dhe eksporton zgjidhjet JSON.
- `torso_decomposition/main.py` - nderfaqja nga terminali.
- `data/official/` - tri instancat zyrtare.
- `examples/` - grafi i vogel demonstrues.
- `tests/` - testet e projektit.
- `benchmarks/` - skriptet per benchmark dhe eksperimente.
- `results/` - rezultatet CSV dhe eksportet e ruajtura.

## Grafet

Dosjet ESA i quajne instancat `easy`, `medium` dhe `hard`; ne faqen e sfides shfaqen si `small`, `medium` dhe `large`.

| Skedari | Emri ne ESA | ID e problemit | Kulme | Brinje |
|---|---|---|---:|---:|
| `easy.gr` | Small | `small-graph` | 1,357 | 2,280 |
| `medium.gr` | Medium | `medium-graph` | 1,399 | 13,799 |
| `hard.gr` | Large | `large-graph` | 2,426 | 253,895 |

Grafet vijne nga [te dhenat zyrtare te ESA](https://github.com/esa/SpOC3/tree/main/Challenge%201%20Torso%20Decompositions/data). Pershkrimi i problemit eshte te [faqja e sfides](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About). Skedaret permbajne brinje te grafit te padrejtuar; lexuesi pranon edhe rreshta bosh dhe komente me `#`.

## Vleresimi

Nje zgjidhje perbehet nga nje permutacion `pi` i kulmeve dhe pragu `t`. Torsoja perfshin kulmet nga `pi(t)` e tutje, pra ka `n-t` kulme. Gjate eliminimit, fqinjet qe mbeten te nje kulmi lidhen mes tyre me brinje plotesuese. Gjeresia merret nga shkalla maksimale e eliminimit ne hapat e vleresuar.

Vleresimi zbaton kufirin ESA: nese shkalla kalon 500 ne cilindo hap te renditjes, edhe para `t`, gjeresia kthehet ne 501. Shkalla 500 nuk kapercehet ne kete kufi. NSGA-II minimizon `(t, gjeresia)`.

Per score-in, projekti i paraqet objektivat ne rendin ESA `(gjeresia, t)` dhe llogarit hypervolume-in me piken referente `(n, n)`. `esa_score` kthen vleren negative, keshtu qe score me negativ eshte me i mire. Logjika u krahasua me kodin burimor te evaluatorit ESA dhe testohet edhe me llogaritje te pavarur. Evaluatori origjinal nuk u ekzekutua drejtpersedrejti, sepse kerkon PyTorch dhe PyGMO.

## Instalimi dhe Ekzekutimi

Nevojitet Python 3.10 ose me i ri. Projekti perdor vetem bibliotekat standarde te Python-it.

Ne PowerShell, nga folderi kryesor:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nis grafikun e vogel shembull:

```powershell
python -m torso_decomposition.main
```

Nis nje graf zyrtar:

```powershell
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --seed 2026
```

Parametrat `--population`, `--generations` dhe `--seed` caktojne madhesine e popullates, numrin e gjeneratave dhe seed-in. Mund te caktohet edhe `--mutation-rate` nga 0 deri ne 1; parazgjedhja eshte `1 / n`.

Per inicializim Minimum Degree:

```powershell
python -m torso_decomposition.main data/official/medium.gr --population 32 --generations 20 --seed 1 --mutation-rate 0.05 --heuristic-init --heuristic-count 8
```

Per eksport JSON me ID-ne e problemit te caktuar automatikisht nga emri i grafit:

```powershell
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --seed 2026 --export-json results/my_submission.json
```

Per `hard.gr`, ID-ja automatike eshte `large-graph`. Mund te caktohet shprehimisht me `--problem-id`. Eksportuesi kontrollon zgjidhjet dhe kufizon eksportin ne 20. Formati kontrollohet sipas [ndihmesit zyrtar te ESA](https://api.optimize.esa.int/data/tools/submission_helper.py), por pranimi real ne platforme nuk u testua.

## Testet

Ekzekuto te gjitha testet:

```powershell
python -m unittest discover -s tests -v
```

Ne kontrollin e fundit kaluan 36 teste. Ato mbulojne grafet, vleresimin dhe kufirin 500/501, komponentet NSGA-II, inicializimin heuristik, eksportin, score-in, CLI-ne dhe instancat zyrtare.

## Rezultatet

### Benchmark standard: 32 individe, 20 gjenerata

Keto jane rezultate te ruajtura per nga nje run per graf. Koha varet nga kompjuteri.

| Grafi | Seed | Koha (sekonda) | Fronti Pareto `(t, gjeresia)` |
|---|---:|---:|---|
| Easy | 2026 | 14.816013 | `(2, 56)`, `(1233, 18)` |
| Medium | 2027 | 14.841410 | `(1, 501)` |
| Hard | 2028 | 94.975747 | `(116, 501)` |

Run-e te reja ruhen ne `results/official_benchmark.csv`. Skripti perdor seed-et 2026, 2027 dhe 2028 per easy, medium dhe hard.

### Inicializimi Minimum Degree

Eksperimenti perdori 32 individe, 20 gjenerata, mutacion `0.05`, 10 seed-e (`0-9`) per cdo graf dhe 8 renditje heuristike. Rezultatet e plota jane ne `benchmarks/heuristic_init_experiments.csv`.

| Grafi | Score me i mire (seed) | Mesatarja | Mediana | Koha mesatare (s) | Gjeresia kur `t=0` |
|---|---:|---:|---:|---:|---:|
| Easy | -1,814,910 (6) | -1,814,519.50 | -1,814,491.50 | 33.148 | 20 |
| Medium | -1,608,209 (1) | -1,600,546.30 | -1,601,305.50 | 157.543 | 269 |
| Hard | -4,792,839 (5) | -4,775,478.10 | -4,774,176.50 | 387.492 | 499 |

Score me negativ eshte me i mire. Ne kete eksperiment u gjet gjeresi nen 501 me `t=0` ne te tri grafet. Krahasuar me benchmark-un standard me siper, score-i me i mire i ruajtur u permiresua me 47,343 per Easy, 352,805 per Medium dhe 346,089 per Hard. Keto jane krahasime mes run-eve te ruajtura dhe nuk deshmojne optimum global.

### Numri i renditjeve heuristike

U krahasuan 2, 4 dhe 8 renditje Minimum Degree, me 32 individe, 20 gjenerata, mutacion `0.05` dhe seed-e `0-9`. Rezultatet jane ne `benchmarks/heuristic_count_experiments.csv`. Vlerat jane paraqitur si madhesi pozitive e hypervolume-it; me e larta eshte me e mire.

| Grafi | Renditje | HV me i mire (seed) | Mesatarja HV | Mediana HV |
|---|---:|---:|---:|---:|
| Easy | 2 | 1,814,644 (1) | 1,814,444.1 | 1,814,454 |
| Easy | 4 | 1,814,690 (6) | 1,814,482.4 | 1,814,512 |
| Easy | 8 | 1,814,910 (6) | 1,814,519.5 | 1,814,491.5 |
| Medium | 2 | 1,601,135 (0) | 1,591,518.7 | 1,592,451.5 |
| Medium | 4 | 1,604,204 (9) | 1,595,626.2 | 1,595,283.5 |
| Medium | 8 | 1,608,209 (1) | 1,600,546.3 | 1,601,305.5 |
| Hard | 2 | 4,781,501 (4) | 4,767,713.9 | 4,772,272.5 |
| Hard | 4 | 4,779,182 (9) | 4,768,959.4 | 4,770,938.5 |
| Hard | 8 | 4,792,839 (5) | 4,775,478.1 | 4,774,176.5 |

Count 8 dha mesataren me te larte te HV-se ne Medium dhe Hard. Ne Easy, ndryshimi ndaj count 2 ishte i vogel. Kohet e ketij eksperimenti nuk jane krahasim i kontrolluar, sepse run-et u kryen me ngarkesa dhe numra worker-ash te ndryshem.

Per te perseritur run-et me score-in me te mire te ruajtur:

```powershell
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 6
python -m torso_decomposition.main data/official/medium.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 1
python -m torso_decomposition.main data/official/hard.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 5
```

### Krahasimi me leaderboard-in ESA

Ne leaderboard-in e publikuar, score-i i vendit te trete ishte `-1,829,891` per Small dhe `-5,479,264` per Large. Rezultatet me te mira te ruajtura ketu jane `-1,814,910` per Easy/Small dhe `-4,792,839` per Hard/Large. Meqenese score me negativ eshte me i mire, keto rezultate jane me te dobeta se vlerat e vendit te trete. Per Medium nuk u verifikua vlera e vendit te trete.

Burimet: [leaderboard Small](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) dhe [leaderboard Large](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph). Platforma ESA nuk ishte e disponueshme per testim te dorezimit; perputhja e JSON-it u kontrollua strukturorisht, jo me nje ngarkim real.

## Kufizimet

- NSGA-II eshte heuristike; nuk garanton zgjidhjen optimale globale.
- Kufiri ESA paraqet gjeresite mbi 500 si 501.
- Inicializimi Minimum Degree permiresoi score-et e ruajtura, por rriti kohen e ekzekutimit, vecanerisht per Medium dhe Hard.
- Benchmark-et jane run-e te kufizuara me seed-e te caktuara; rezultatet mund te ndryshojne me seed ose konfigurim tjeter.
- Pranimi i eksportit ne platformen ESA nuk u verifikua.
