# (Ant)Arctic Sea Ice Energy Budget Retrieval

## One-line Description

Developing an observation-based synthesis of the Arctic sea ice energy budget to investigate changes in sea ice and the ocean mixed layer, and their implications for the Arctic environment and ecosystem.

## Collaborators

| Name | Role |
|------|------|
| Benjamin Mellor | Team leader |
| Fabiana Lauro | Team member |
| Leonardo Rezza | EO Scientist |

## Planning

- **Hackathon:** ESA EarthCODE Hackathon 2026
- **Slack channel:** #eh26-seaiceenergybudget
- **GitHub repository:** https://github.com/leorezza/eh26_seaiceenergybudget
- **Final presentation:** To be added

## Background

Sea ice plays a fundamental role in the polar climate system by regulating exchanges of heat and energy between the atmosphere and ocean.

Changes in sea ice thickness, concentration, and volume influence the surface energy balance and the underlying ocean mixed layer, with potential implications for Arctic environmental conditions and ecosystems.

By combining satellite observations, reanalysis products, and in-situ measurements, this project aims to investigate the processes governing sea ice energy exchanges and their relationship with changes in sea ice volume.

## Goals

The main objective is to develop an observation-based synthesis of the Arctic sea ice energy budget.

Specific goals include:

1. Investigate changes in sea ice volume associated with thermodynamic processes.
2. Combine observational and reanalysis datasets to estimate relevant components of the surface energy budget.
3. Explore the relationship between sea ice changes and ocean mixed-layer temperature.
4. Compare the results with available in-situ measurements, including ice mass balance buoys.
5. Develop a reproducible, follow-along Jupyter notebook documenting the workflow in accordance with FAIR and Open Science principles.

## Datasets

The project will explore the following datasets and observational products:

| Dataset / Source | Variables / Information | Purpose |
|------------------|-------------------------|---------|
| Mellor et al. (2026) | Sea ice volume change associated with thermodynamics | Reference for sea ice volume changes derived from Heorton et al., (2025) methodology and Bocquet et al., (2024) SIT dataset part of SO-SIMBA |
| ArcticSummIT (EarthCODE) | Sea ice and physical oceanography variables | Characterisation of sea ice and ocean conditions |
| Reanalysis / Satellite observations | Net shortwave radiation, net longwave radiation, sensible and latent heat fluxes | Estimation of surface energy budget components |
| 4DAtlantic-OHC | Mixed-layer temperature and depth | Investigation of ocean mixed-layer conditions |
| Ice Mass Balance Buoys (Dartmouth) | In-situ sea ice measurements | Comparison with observational estimates |

Dataset availability, spatial and temporal coverage, and compatibility will be assessed during the hackathon.

## Workflow / Roadmap

The proposed workflow consists of the following steps:

### 1. Data discovery and access
- Identify relevant datasets available through EarthCODE and other open data sources.
- Explore spatial and temporal coverage.
- Retrieve the required variables.

### 2. Data preparation
- Harmonise spatial and temporal resolutions where necessary.
- Select a common study region and period.
- Prepare datasets for comparison and analysis.

### 3. Energy budget analysis
- Investigate the main surface energy flux components:
  - Net shortwave radiation
  - Net longwave radiation
  - Sensible heat flux
  - Latent heat flux
- Explore their relationship with thermodynamic sea ice volume changes.
- Investigate potential connections with mixed-layer temperature.

### 4. Comparison with in-situ observations
- Explore available ice mass balance buoy measurements.
- Compare observational estimates with in-situ measurements where feasible.

### 5. Open Science and reproducibility
- Develop a follow-along Jupyter notebook.
- Document data sources, processing steps, and assumptions.
- Share code and results through GitHub, following FAIR principles.

## Results / Findings

*To be updated during the hackathon.*

Expected outputs include:

- An initial observational synthesis of the Arctic sea ice energy budget.
- Maps and/or time series of relevant energy budget components.
- An exploration of relationships between surface energy fluxes, sea ice volume changes, and mixed-layer conditions.
- Comparison with available in-situ measurements, where feasible.
- A reproducible Jupyter notebook documenting the analysis.

## Lessons Learned

*To be completed during and after the hackathon.*

This section will document:
- Challenges in accessing and combining heterogeneous datasets.
- Limitations and uncertainties of the observational approach.
- Opportunities for further scientific investigation.
- Lessons related to reproducibility and Open Science.

## References

- Heorton, H., Tsamados, M., Landy, J. and Holland, P.R., 2025. Observationally constrained estimates of the annual Arctic sea-ice volume budget 2010–2022. Annals of Glaciology, 66, p.e9.
- Mellor, B., Tsamados, M., Heorton, H., Holland, P.R. and Brierley, C., 2026. A sustained high growth regime after collapse of the Arctic sea ice volume feedback. Geophysical Research Letters, 53(22), p.e2026GL125585.
- Bocquet, M., Fleury, S., Rémy, F. and Piras, F., 2024. Arctic and Antarctic sea ice thickness and volume changes from observations between 1994 and 2023. Journal of Geophysical Research: Oceans, 129(11), p.e2023JC020848.
- ArcticSummIT - EarthCODE sea ice and physical oceanography datasets.
- 4DAtlantic-OHC - Ocean heat content and mixed-layer information.
- Dartmouth Ice Mass Balance Buoy Programme.

*Additional references and dataset links will be added as the project develops.*
