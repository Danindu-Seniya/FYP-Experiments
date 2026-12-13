# Dataset register

Only public datasets are used; no new data is collected from people. Raw data is
never committed (see `data/README.md`). Checked 13 Dec 2026.

| Dataset | People | Sessions per person | Licence and access | Used for | Loader |
| --- | --- | --- | --- | --- | --- |
| [SapiMouse](https://www.ms.sapientia.ro/~manyi/sapimouse/sapimouse.html) | 120 (118 usable) | 2 (3 min, 1 min) | Free download; no licence stated, cite the paper | Main linkage benchmark (enrol 3 min, probe 1 min) | `sapimouse` |
| [Bogazici](https://data.mendeley.com/datasets/w6cxr8yc7p) | 24 | Many days | CC BY 4.0 | Long-term linkage | `bogazici` (column names assumed, verify) |
| [Balabit Mouse Challenge](https://github.com/balabit/Mouse-Dynamics-Challenge) | 10 | Several training sessions | Public on GitHub; no licence file, citation requested | Sanity check | `balabit` |
| [ReMouse](https://ieee-dataport.org/documents/remouse-mouse-dynamic-dataset) | 100 | Dozens | CC BY 4.0, IEEE DataPort subscription | Web-like linkage, if access is available | not yet |
| [Attentive Cursor](https://pmc.ncbi.nlm.nih.gov/articles/PMC7701271) | 2,909 | 1 | From the authors on request | Analytics utility on real web pages | not yet |
| [BeCAPTCHA-Mouse](https://github.com/BiDAlab/BeCAPTCHA-Mouse) | 58 + synthetic | n/a | Licence signed by permanent staff | Humanness check | not yet |

## Provenance of the copies used for `docs/results`

* **Balabit**: `git clone` of the official GitHub repository.
* **SapiMouse**: the official host was unreachable from the build machine, so
  the raw logs were taken from a copy inside
  [jjmatthiesen/trajectoryAnimation_SapiMouse](https://github.com/jjmatthiesen/trajectoryAnimation_SapiMouse)
  at commit `fc670c1` (`python scripts/download_data.py sapimouse-mirror`). It
  holds 122 user folders with the same columns as the official files, renamed
  `session_3min.csv` and `session_1min.csv`. Before the final report, download the
  official zip and re-run, or check a few users file by file.
* Checksums of both are in `docs/data-manifest.txt`.

## Citations

* Antal, M., Fejér, N. and Buza, K. (2021) "SapiMouse: Mouse dynamics-based user
  authentication using deep feature learning", SACI 2021.
* Kılıç, A. A., Yıldırım, M. and Anarım, E. (2021) "Bogazici mouse dynamics
  dataset", *Data in Brief*, 36.
* Fülöp, Á., Kovács, L., Kurics, T. and Windhager-Pokol, E. (2016) *Balabit Mouse
  Dynamics Challenge data set*. https://github.com/balabit/Mouse-Dynamics-Challenge

## Notes for the ethics declaration

* All data is secondary and pseudonymous; user ids are folder numbers.
* Linkage is measured only between pseudonymous ids inside a dataset. No attempt
  is made to find real identities.
* Licence gaps (SapiMouse, Balabit) are recorded here; both are distributed by
  their authors for research use.
