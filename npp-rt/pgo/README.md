# pgo

notepad++ rt 8.9.9.1 is built with these profiles (`profiles/`, made by `pack-profiles.py`):

| file | what | sha256 of the zip |
|---|---|---|
| `notepad++-rt-8.9.9.1-arm32-profiles.zip` | notepad++.profdata + 97 plugins | `059889cd17ecbf425fe9ea652725959768859439c32f192340d857b21c930956` |
| `notepad++-rt-8.9.9.1-x64-profiles.zip` | notepad++.profdata + 5 plugins | `fec60f7c2001517003937aeb16a466b6413c9662f91775b6e01c443ab4731a34` |

the arm32 counts come from a real run of pgo kit 1 on a surface 2 (2026-11-28, 36 minutes): notepad++ ran 54% of
its functions. the x64 counts come from the same training on the build pc.

how it's made:
- `build.py instr` and `plugall.py --variant instr` make an instrumented notepad++.exe and plugins (llvm-rt 2.4,
  `-fprofile-generate`). each run writes `pgo\npp-*.profraw` next to notepad++.exe, the plugins write
  `pgo\plugins-*\<plugin>.profraw` (`plugin-profile.cpp`).
- `trainer/npp-trainer.exe` drives notepad++ only by window messages, no input: every language with the samples of
  `make-samples.py`, editing, find and replace, macros, the looks and colours, preferences, the panels and every
  plugin's menu commands. each round has its own settings folder. a watchdog answers message boxes.
- `pgo-merge.py <pgo folder>` merges them (`llvm-profdata merge`). a plugin keeps a profile only if the training ran
  at least 10% and 15 of its functions; the others are thinlto only (pgo would make the parts the training didn't
  reach slower).
- `build.py pgo --profile notepad++.profdata` and `plugall.py --variant pgo --profiles <folder>\plugins` = pgo +
  thinlto. arm32 needs `-mllvm -pgo-instr-select=false` in both steps (an llvm-rt 2.4 isel trap; build.py sets it).
