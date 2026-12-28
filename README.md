# tod2-recomp

to-recomp/tod2-recomp

Static recompilation of Tales of Destiny 2 (PlayStation 2, Namco 2002), through `ps2recomp` (R5900). The game is translated once from your own disc image, then runs without it. Known dumps and their status: `dumps.toml`. Decisions: `docs/adr/`. Findings per milestone: `docs/platforms.md`.

Status: analysis. `ps2-gen` translates the Japanese executable and a run starts the game's IOP side; see `docs/platforms.md` for how far it gets and what is next.

## Scratch build from your own image

```
scripts/ps2-scratch.sh ps2-jp "Tales of Destiny 2 (Japan, Asia).iso"
```

Builds `ps2-gen` and the runner from `ps2recomp` (next to this repository, or `PS2RECOMP=`), translates the executable named in `config/ps2-jp.cfg` (`SLPS_251.72`) and builds `game_run` under `/var/tmp/tod2-ps2-jp`. Nothing game-derived is written inside the repository; delete that folder when finished.

Not affiliated with or endorsed by Bandai Namco Entertainment, Sony Interactive Entertainment or any game publisher or developer. This project contains no game files; you bring your own copy of the game.

## AI assistance

This project is developed with the help of AI coding assistants (large language models). A large part of the code, tests, documentation and issues is written by AI agents; the maintainer directs the work and reviews it. The result can still contain mistakes: check what matters to you before relying on it. Generated code is under the same licence as the rest of the repository.

License: GPL v3 (`LICENSE`). Contributions: `CONTRIBUTING.md`.
