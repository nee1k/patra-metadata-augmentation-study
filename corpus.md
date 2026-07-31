# Evaluation Corpus Manifests

## HuggingFace corpus: 20 records

The twenty HuggingFace records with Hub download count at fetch time. Records
were selected stratified by popularity — the five most-downloaded and five
sparse (fewer than 1,000 downloads) per asset type. Datasheets are additionally
filtered to repositories that expose associated metadata.

### Model cards

| # | HuggingFace repository | Downloads |
|---|---|---|
| 1 | `sentence-transformers/all-MiniLM-L6-v2` | 230,082,244 |
| 2 | `Qwen/Qwen3-VL-2B-Instruct` | 186,238,424 |
| 3 | `google-bert/bert-base-uncased` | 59,153,489 |
| 4 | `google/electra-base-discriminator` | 53,385,313 |
| 5 | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | 43,084,303 |
| 6 | `WasamiKirua/Hexis-Vesper-12B` | 0 |
| 7 | `donaldsebleung/fashion-mnist-mlp` | 0 |
| 8 | `Haerim/en_child_mlm_42_english8192` | 0 |
| 9 | `Shagufta/ilyes-wav2vec2-large-xlsr-53-km-indomain5-withoutac` | 0 |
| 10 | `aryanshh/littercam-yolov9c` | 0 |

### Datasheets

| # | HuggingFace repository | Downloads |
|---|---|---|
| 11 | `huggingface/documentation-images` | 3,014,233 |
| 12 | `Benjy/typed_digital_signatures` | 2,038,624 |
| 13 | `KakologArchives/KakologArchives` | 2,021,416 |
| 14 | `banned-historical-archives/banned-historical-archives` | 1,508,429 |
| 15 | `Salesforce/wikitext` | 1,317,628 |
| 16 | `adaptive-classifier/ai-detector-data` | 671 |
| 17 | `meta13sphere/meta13sphere_IRS_DCE_..._Physics` | 596 |
| 18 | `GSMS-B/indian-legal-sections-bns-bnss-bsa-2023` | 168 |
| 19 | `pmrozo/mvtec-ad` | 0 |
| 20 | `BobDerBaum/reefnet_species_images` | 0 |

## Unfiltered HuggingFace datasheet sample: 10 records (manifest pending)

A third datasheet corpus used in the paper's three-corpus range comparison:
an unfiltered, randomly selected sample of 10 HuggingFace datasets (no
stratification by popularity and no filtering for exposed metadata), used to
bound the low end of the metadata-quality range against the curated corpus
above and the NCAR GDEX corpus below. The specific repository identifiers for
this sample were not retained alongside the run and are **pending addition**
here; the aggregate trust-distribution figures for this corpus (40.0% high
confidence, 0.88 accuracy in that tier, 40.0% unmapped) are reported in
[`aggregate-results.md`](aggregate-results.md).

## NCAR GDEX corpus: 16 AI-Ready datasets

The sixteen AI-Ready datasets from the NSF NCAR Global Data Exchange (GDEX)
used in the structured-source evaluation, with total volume.

| # | Dataset | Volume |
|---|---|---|
| 1 | `d010092` Community Earth System Model v2 Large Ensemble (CESM2 LENS) Zarr Subset | 340.7 TB |
| 2 | `d010096` CMIP subset of the Coupled Model Intercomparison Project model | 150.01 MB |
| 3 | `d113001` ECMWF IFS High-Resolution Operational Forecasts | 279.35 TB |
| 4 | `d316009` NA-CORDEX North American component of the Coordinated Regional Climate Downscaling Experiment | 55.5 TB |
| 5 | `d316010` The Zarr store of NCAR NA-CORDEX Daily Data | 9.87 TB |
| 6 | `d345001` CAM6 Data Assimilation Research Testbed (DART) Reanalysis | 2.8 TB |
| 7 | `d559000` Four-kilometer long-term regional hydroclimate reanalysis over the CONUS | 815.67 TB |
| 8 | `d616000` Multi-decadal Convection-permitting Simulation of Current Climate | 427.65 TB |
| 9 | `d633000` ERA5 Reanalysis (0.25 Degree Latitude-Longitude Grid) | 907.05 TB |
| 10 | `d633006` ERA5 Reanalysis Model Level Data | 394.79 TB |
| 11 | `d633008` ERA5-Land hourly data from 1950 to present (GDEX Subset) | 8.89 TB |
| 12 | `d640000` Japanese Reanalysis for Three Quarters of a Century (JRA-3Q) | 475.38 TB |
| 13 | `d651030` MESACLIP Nominal 1-degree CESM (low-resolution) simulations | 136.71 TB |
| 14 | `d841006` GridRad-Severe Three-Dimensional Gridded NEXRAD WSR-88D Radar | 36.51 TB |
| 15 | `d850001` Data to support OSDF example workflows | 530.23 MB |
| 16 | `d916909` CESM1.2 global simulations with water isotopic tracers and water diffusion | 44.63 TB |
