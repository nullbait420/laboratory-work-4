# Лабораторная работа Р4 (`r4-maze`)

### 1. Переход в рабочий каталог лабораторной работы

```bash
cd r4-maze
```

### 2. Прогон публичных и больших автотестов (повышенный уровень, пункт 1)

Запускает проверяющий скрипт курса из родительского каталога на базовых публичных тестах (включая проверку обработки некорректных входов) и на больших лабиринтах `tests/large-public`, подтверждая работоспособность итеративного DFS на явном односвязном стеке.

```bash
(cd .. && python3 check.py r4-maze && python3 check.py r4-maze --public --tests r4-maze/tests/large-public)
```

### 3. Сверка итеративного и рекурсивного DFS на `personal.in` и проверка эталона

Выполняет поиск пути на персональном варианте в режиме явного стека (`out_stack.txt`) и в рекурсивном режиме (`out_rec.txt`), после чего проверяет их побайтовую идентичность между собой и с зафиксированным эталонным файлом `personal.out`.

```bash
python3 src/solution.py personal.in out_stack.txt && \
python3 src/solution.py --recursive personal.in out_rec.txt && \
diff -u out_stack.txt out_rec.txt && diff -u out_stack.txt personal.out
```

### 4. Генерация статических изображений и анимации обходов (повышенный уровень, пункт 4)

Строит статические BMP-изображения лабиринта с маршрутами DFS и BFS (`img/personal_both.bmp`, `img/personal_dfs.bmp`, `img/personal_bfs.bmp`), а также генерирует последовательность кадров поиска и движения по пути в `anim/dfs/` и `anim/bfs/` (с автоматической сборкой `dfs.mp4` и `bfs.mp4` при наличии `ffmpeg`).

```bash
python3 src/solution.py personal.in out_stack.txt --draw img/personal --animate anim && \
ls -lh img/personal_*.bmp anim/dfs/ anim/bfs/
```

### 5. Запуск протокольного бенчмарка и демонстрация предела рекурсии

Снимает замеры чистого времени работы стекового DFS, рекурсивного DFS и BFS на серии лабиринтов с удвоением площади, выводит таблицу отношений `t / (V + E)` для проверки линейной сложности $O(V + E)$, фиксирует размер поля с падением рекурсивной версии (`RecursionError`) и обновляет векторный график `bench_results/time_vs_cells.svg`.

```bash
python3 src/benchmark.py --gen
```

### 6. Просмотр векторного графика зависимости времени от числа клеток

Открывает построенный график `bench_results/time_vs_cells.svg` для демонстрации линейного роста времени выполнения DFS и BFS.

```bash
xdg-open bench_results/time_vs_cells.svg 2>/dev/null || open bench_results/time_vs_cells.svg
```

### 7. Очистка временных файлов после демонстрации

```bash
rm -rf out_stack.txt out_rec.txt anim
```