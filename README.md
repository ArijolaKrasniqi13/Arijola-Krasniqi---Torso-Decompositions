# Dekompozimi Torso me NSGA-II

**Studentja:** Arijola Krasniqi  
**Lënda:** Design and Analysis of Algorithms (DAA) / Projekt Semestral  
**Problemi:** ESA SpOC-3 Challenge 1 — Torso Decompositions

## Përmbledhje

Projekti kërkon renditje të kulmeve të grafit dhe pragun `t`. Torsoja përmban kulmet nga pozicioni `t` deri në fund të renditjes. Kërkohen dy objektiva njëkohësisht: minimizimi i `t` dhe minimizimi i gjerësisë së torzos. Një zgjidhje e mirë për njërin objektiv mund të jetë më e dobët për tjetrin, prandaj algoritmi kthen një front Pareto me kompromiset e gjetura.

NSGA-II krijon popullata zgjidhjesh, i krahason sipas dominimit, ruan shumëllojshmërinë me crowding distance dhe krijon pasardhës me kryqëzim e mutacion. NSGA-II standard mbetet parazgjedhja. Me `--heuristic-init` mund të nisë një pjesë e popullatës me renditje Minimum Degree; kjo është opsionale dhe nuk ndryshon vlerësuesin apo operatorët gjenetikë.

## Struktura

- `torso_decomposition/graph.py` — përfaqësimi dhe leximi i grafit.
- `torso_decomposition/evaluation.py` — ndërtimi i torzos dhe llogaritja e objektivave.
- `torso_decomposition/nsga2.py` — algoritmi NSGA-II dhe operatorët gjenetikë.
- `torso_decomposition/exporter.py` — përzgjedhja dhe eksportimi i zgjidhjeve JSON.
- `torso_decomposition/scoring.py` — llogaritja e hypervolume-it dhe score-it ESA.
- `torso_decomposition/main.py` — komandat për nisjen e programit.
- `requirements.txt` — deklaron se nuk kërkohen paketa të jashtme.
- `data/official/` — instancat zyrtare easy, medium dhe hard.
- `examples/small_graph.txt` — graf i vogël për demonstrim.
- `tests/` — teste njësie dhe integrimi.
- `benchmarks/run_benchmarks.py` — ekzekutim i përsëritshëm dhe raportim CSV.
- `benchmarks/run_heuristic_count_experiments.py` — krahason numrin e renditjeve Minimum Degree.
- `benchmarks/run_experiments.py` — krahason normat e mutacionit.
- `benchmarks/run_heuristic_init_experiments.py` — krahason inicializimin rastësor me Minimum Degree.
- `benchmarks/run_pop_gen_experiments.py` — krahason madhësinë e popullatës dhe numrin e gjeneratave.
- `results/` — benchmark-et dhe eksportet ekzistuese.

## Grafet

Dosjet zyrtare i emërtojnë instancat easy, medium dhe hard. Faqet e problemit ESA përdorin emrat small, medium dhe large. Projekti i lidh kështu:

| Skedari | Kategoria në dosjen ESA | ID e problemit ESA | Kulme | Brinjë |
|---|---|---|---:|---:|
| `easy.gr` | easy / small | `small-graph` | 1,357 | 2,280 |
| `medium.gr` | medium | `medium-graph` | 1,399 | 13,799 |
| `hard.gr` | hard / large | `large-graph` | 2,426 | 253,895 |

Grafet janë marrë nga [dosja zyrtare e të dhënave ESA](https://github.com/esa/SpOC3/tree/main/Challenge%201%20Torso%20Decompositions/data). Përshkrimi i problemit gjendet te [faqja e sfidës ESA](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About).

Skedarët lexohen si lista brinjësh: çdo rresht ka dy ID kulmesh. Lexuesi mbështet rreshta bosh dhe komente me `#`. Grafi ruhet si i padrejtuar.

## Si vlerësohet një zgjidhje

Një zgjidhje është permutacioni `π` dhe pragu `t`. Kulmet nga `π(t)` e tutje janë torsoja, me madhësi `n-t`. Gjatë skanimit të renditjes, fqinjët e mëvonshëm të kulmit që eliminohet lidhen mes tyre me brinjë plotësuese. Gjerësia është shkalla maksimale e eliminimit në hapat nga `t` e tutje.

Vlerësuesi zbaton kufirin ESA: nëse shkalla e eliminimit në cilindo hap kalon 500, rezultati i gjerësisë është 501. Kjo vlen edhe nëse hapi është para `t`; shkalla saktësisht 500 mbetet 500. Objektivat që përdor NSGA-II janë `(t, gjerësia)` dhe të dy minimizohen.

## Instalimi dhe ekzekutimi

Kërkohet Python 3.10 ose më i ri. Projekti përdor vetëm bibliotekën standarde të Python-it; `requirements.txt` nuk ka paketa të jashtme.

Nga folderi kryesor i projektit, krijo dhe aktivizo një mjedis të veçantë Python në PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nëse PowerShell nuk lejon aktivizimin e mjedisit, mund t'i ekzekutosh komandat me interpretuesin e tij pa aktivizim, për shembull `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

Nis shembullin e vogël:

```bash
python -m torso_decomposition.main
```

Nis një nga grafet zyrtare me konfigurim të caktuar:

```bash
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --seed 2026
```

Argumentet e kërkimit janë `--population`, `--generations` dhe `--seed`. Ekzekutimi standard i programit përdor popullatë 40 dhe 50 gjenerata; komanda e mësipërme i cakton shprehimisht vlerat 32 dhe 20.

Probabiliteti i mutacionit mund të caktohet me `--mutation-rate` (vlerë nga 0 deri në 1). Nëse nuk jepet, NSGA-II përdor vlerën ekzistuese `1 / numri i kulmeve`.

Për inicializimin opsional Minimum Degree, shto `--heuristic-init`. Pa këtë flamur, nisja mbetet tërësisht e rastësishme.
Me `--heuristic-count N` caktohet numri i renditjeve Minimum Degree; ky argument kërkon `--heuristic-init`. Nëse nuk jepet, përdoret parazgjedhja ekzistuese (një e katërta e popullatës, me minimum 2).

## Pikët zyrtare ESA

Funksioni `esa_score` merr çiftet lokale `(t, gjerësi)`, i kthen në rendin ESA `(gjerësi, t)`, llogarit hypervolume-in me pikën referente `(n, n)` dhe kthen pikën negative. Kjo përputhet me `combine_scores` dhe `_perm2fitness` në [vlerësuesin zyrtar ESA](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-small-graph-1711380312223.py). Vlerësimi i integrimit përmban edhe kontroll të pavarur me bashkësi për të njëjtat zgjidhje në të tri grafet.

Moduli origjinal i evaluatorit nuk u importua drejtpërdrejt, sepse kërkon PyTorch dhe PyGMO, të cilat nuk janë instaluar në këtë mjedis. Përputhja u kontrollua duke krahasuar kodin burimor zyrtar me implementimin dhe duke ekzekutuar oracle-in e pavarur në teste. Projekti vetë përdor vetëm bibliotekën standarde të Python-it.

## Eksportimi për ESA

Për të ruajtur zgjidhjet në formatin ESA:

```bash
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --seed 2026 --problem-id small-graph --export-json results/my_submission.json
```

Eksportuesi prodhon listë JSON me një objekt që përmban `decisionVector`, `problem`, `challenge`, `name` dhe `description`, si ndihmësi zyrtar i ESA-s. `decisionVector` është listë vektorësh; secili vektor përmban permutacionin e kulmeve dhe pragun `t` në fund. Eksportuesi kontrollon zgjidhjet dhe mban maksimumi 20 vektorë.

Struktura përputhet me [ndihmësin zyrtar të ESA-s](https://api.optimize.esa.int/data/tools/submission_helper.py). Emri dhe përshkrimi mund të jepen me `--submission-name` dhe `--submission-description`; parazgjedhja për të dyja është tekst bosh. ID-ja nxirret nga emri i grafit: `easy.gr` → `small-graph`, `medium.gr` → `medium-graph`, `hard.gr` → `large-graph`. Mund të mbishkruhet me `--problem-id`.

Për grafet Medium dhe Large, mund të eksportosh kështu; ID-ja caktohet automatikisht:

```bash
python -m torso_decomposition.main data/official/hard.gr --population 32 --generations 20 --seed 5 --heuristic-init --export-json results/large_submission.json --submission-name "NSGA-II Large"
```

Për formatin ndihmës të projektit, shto `--export-format project`. Ai nuk është formati ESA i dorëzimit.

## Testet

Ekzekuto testet me:

```bash
python -m unittest discover -s tests -v
```

Testet mbulojnë leximin dhe ndërtimin e grafit, llogaritjen e torzos dhe kufirin 500/501, komponentët e NSGA-II, inicializimin Minimum Degree, eksportimin JSON, sigurinë e daljes së benchmark-ut, CLI-në, hypervolume-in dhe integrimin me tri instancat zyrtare. Suita aktuale ka 36 teste.

## Benchmark-et

Për të ekzekutuar algoritmin mbi të tri grafet dhe për të shtuar rezultatet në CSV:

```bash
python benchmarks/run_benchmarks.py --population 32 --generations 20 --seed 2026
```

Benchmark-u përdor seed-et 2026, 2027 dhe 2028 për easy, medium dhe hard. Rezultatet shtohen te `results/official_benchmark.csv` pa hequr rreshtat e mëparshëm; run-et e reja regjistrojnë edhe ESA score-in. Shto `--export-json` për të krijuar skedarë dorëzimi në `results/submissions/`.


Skedari CSV ruan edhe rreshta historikë me etiketën `memetic` nga eksperimente të mëparshme. Versioni aktual i CLI-së nuk e ofron atë strategji; për rezultatet e NSGA-II standard filtro rreshtat me `strategy=standard`.

Rezultatet e ruajtura për konfigurimin 32 × 20:

| Grafi | Seed | Koha (sekonda) | Fronti Pareto `(t, gjerësi)` |
|---|---:|---:|---|
| easy | 2026 | 14.816013 | `(2, 56)`, `(1233, 18)` |
| medium | 2027 | 14.841410 | `(1, 501)` |
| hard | 2028 | 94.975747 | `(116, 501)` |

Këto janë rezultate të një ekzekutimi të regjistruar, jo garanci për optimum global ose për renditjen në leaderboard. Koha varet nga kompjuteri. Skedari CSV përmban edhe konfigurimin, objektivat, statusin dhe zgjidhjet e ruajtura.

### Eksperimenti me Minimum Degree

U kryen 10 seed-e (`0–9`) për secilin graf me popullatë 32, 20 gjenerata dhe normë mutacioni `0.05`. Çdo score u llogarit me hypervolume zyrtar dhe u ruajt te `benchmarks/heuristic_init_experiments.csv`.

| Grafi | Score më i mirë (seed) | Mesatarja | Mediana | Koha mesatare (s) | Gjerësia e pikës me `t=0` |
|---|---:|---:|---:|---:|---:|
| Easy | −1,814,910 (6) | −1,814,519.50 | −1,814,491.50 | 33.148 | 20 |
| Medium | −1,608,209 (1) | −1,600,546.30 | −1,601,305.50 | 157.543 | 269 |
| Hard | −4,792,839 (5) | −4,775,478.10 | −4,774,176.50 | 387.492 | 499 |

Score-i më negativ është më i mirë. Me `t=0`, gjerësia nën 501 u arrit në të tri grafet; në Hard gjerësia ishte 499. Frontet e plota të run-eve më të mira janë në CSV. Krahasuar me rezultatet historike të NSGA-II standard në tabelën më sipër, hypervolume-i më i mirë u rrit për Easy me 47,343, për Medium me 352,805 dhe për Hard me 346,089. Ky është krahasim orientues mes run-eve të ruajtura, jo provë e optimumit global.

### Eksperimenti me numrin e renditjeve heuristike

U krahasuan 2, 4 dhe 8 renditje Minimum Degree, me popullatë 32, 20 gjenerata, mutacion 0.05 dhe seed-e `0–9`. Rezultatet ruhen te `benchmarks/heuristic_count_experiments.csv`. Count=8 u mor nga eksperimenti i mëparshëm me të njëjtët parametra dhe seed-e; count=2 dhe count=4 u ekzekutuan rishtas. Score/HV u verifikuan për të 90 rreshtat.

| Grafi | Count | HV më i mirë (seed) | Mesatarja HV | Mediana HV |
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

Count=8 dha hypervolume mesatar më të lartë në Medium dhe Hard; në Easy ndryshimi mesatar kundrejt count=2 ishte i vogël (75.4). Kohët nuk duhen trajtuar si krahasim i kontrolluar: run-et count=2/4 u kryen me ngarkesë dhe numër worker-ash të ndryshëm, ndërsa count=8 u ripërdor nga eksperimenti i mëparshëm. Përfundimi i sigurt këtu është vetëm për score-in, jo për shpejtësinë.


### Riprodhimi i run-eve me score-in më të mirë të ruajtur

Komandat më poshtë përdorin parametrat e eksperimentit dhe seed-et që dhanë score-in më të mirë të regjistruar për secilin graf. Ato nuk garantojnë vend në top 3.

```powershell
python -m torso_decomposition.main data/official/easy.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 6
python -m torso_decomposition.main data/official/medium.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 1
python -m torso_decomposition.main data/official/hard.gr --population 32 --generations 20 --mutation-rate 0.05 --heuristic-init --heuristic-count 8 --seed 5
```

Koha mesatare e matur në eksperiment ishte rreth 32 sekonda për Easy, 85 për Medium dhe 387 për Hard. Koha varet nga kompjuteri.


### Krahasimi me leaderboard-in ESA

Në rezultatet e publikuara të leaderboard-it, vendi i tretë ka score `-1,829,891` për Small dhe `-5,479,264` për Large. Rezultatet më të mira të ruajtura këtu janë përkatësisht `-1,814,910` dhe `-4,792,839`; meqë score më negativ është më i mirë, rezultatet tona nuk janë në top 3 për këto dy instanca. Burimet: [leaderboard-i Small](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) dhe [leaderboard-i Large](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph).

Nuk u verifikua top 3 për Medium. Platforma nuk ishte e disponueshme për provë dorëzimi, ndaj JSON-i kontrollohet vetëm strukturorisht kundrejt ndihmësit zyrtar, jo përmes pranimit në platformë.

## Kufizimet

- NSGA-II është algoritëm heuristik; fronti i gjetur nuk provon se është fronti optimal global.
- Gjerësitë mbi 500 paraqiten të gjitha si 501 sipas kufirit të përdorur nga vlerësuesi ESA.
- Grafi hard kushton më shumë kohë sepse ka shumë më tepër brinjë dhe kërkimi vlerëson shumë permutacione.
- Benchmark-u standard te `results/official_benchmark.csv` përmban një run për graf; CSV-të e eksperimenteve të veçanta përmbajnë run-e me shumë seed-e.
- Pranimi i JSON-it në platformën ESA nuk u verifikua, sepse platforma ishte e mbyllur; formati u kontrollua strukturorisht kundrejt ndihmësit zyrtar.
