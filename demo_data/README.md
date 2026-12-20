# Interview demo fixture

This directory is `data/` plus one extra transaction for the live "new
transaction" test:

```text
22,Thao,2020-09-19 20:45,9000000,Apple,38.897300,-77.037500,156.33.242.12,A8:20:66:58:8D:41
```

Run it with:

```bash
python -m geofraud --data-dir demo_data
```

It is a fixture, not the case data. The default run (`python -m geofraud`) still
reads `data/`. The main README lists what changes with row #22.
