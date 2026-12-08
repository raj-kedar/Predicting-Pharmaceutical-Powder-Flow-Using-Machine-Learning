# data/raw - source datasets (immutable)

Never edit, overwrite or delete these files. All cleaning writes to `data/interim/` or `data/processed/`.

| File | Rows | Contents | Origin |
|---|---|---|---|
| `DATASET_V2_balanced_3996.xlsx` | 3,996 | 18 powders x 222 rows: weight, bulk and tapped density, angle of repose, Carr's index, Hausner ratio, USP flow character, data-source flag. The **Notes** sheet describes the dataset. | 270 rows measured in the Pharmacy Laboratory of MIT Vishwaprayag University, Solapur (15 replicates per powder) plus 3,726 synthetic rows generated from each powder's mean and covariance |
| `flowability_excipients_600_dataset.csv` | 420 | 50 excipients: bulk and tapped density, angle of repose, Carr's index, Hausner ratio, flow rate, moisture, mean particle size, flow class | Compiled secondary data (not measured at MIT-VPU) |
| `flowability_api_granules_600_dataset.csv` | 180 | 20 API granules, same columns as above | Compiled secondary data (not measured at MIT-VPU) |

Notes:

- Aspirin in `DATASET_V2_balanced_3996.xlsx` is physically invalid (tapped density lower than bulk density in
  every row) and is excluded from all modelling.
- Synthetic rows (`Data source = Synthetic`) add rows but no new information about unseen powders; test scores are
  computed on the original laboratory rows only.
- The pharmacopoeial limits used for labelling are in `data/metadata/Flowability_Standards_Limits.docx`.
- `data/processed/cleaned_modelling_data.csv` is the cleaned modelling set produced by `notebooks/mini_project.ipynb`.
