# MOHR example (v5, confirmed working on a real TI-84 Plus CE)

- `MOHR.txt`: the program source. `MOHR.8xp`: built file.
- `MOHRDBG.txt`: numbered debug program for the circle drawing.
- `cases_mohr.py`: 46 key-press test cases with independent expected answers.
- `guide_shots.py` and `guide_insert.py`: make screenshots for each study-guide problem and insert "Use your calculator" sections into a study-guide page.

Run the tests:
```bash
python3 ../../scripts/build.py MOHR.txt --name MOHR
python3 ../../scripts/run_cases.py MOHR.8xp cases_mohr.py
```
