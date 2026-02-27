## Environment
- jenner-measles-mcp running locally (v.0.9.2)
- jenner-mcp running locally (v1.0.?)
- claude code

## Prompt
"Using python3.11, and the /var/opt/idm/venv_measles_docs venv, and the MCP servers, and not using any local documentation or spellunking or inspecting, create a series of laser-measles models of increasing complexity and interest, checkpointing each working model with beautiful outputs, proceeding all the way to a sensitivity analysis and maybe even a scientifically interesting result. Use the features advertised in the docs and use model types suitable to the analysis."

(Note that the first part is just to save some on setup; could probably leverage claude.md more.)

## Results
<img width="75%" alt="checkpoint_01_single_patch" src="https://github.com/user-attachments/assets/757d305c-cfef-4773-9e84-b75ca9fc7088" />
<img width="75%" alt="checkpoint_02_spatial_gravity" src="https://github.com/user-attachments/assets/9c3a4194-9c42-48bb-a08e-d614c5d85e09" />
<img width="75%" alt="checkpoint_03_vital_dynamics" src="https://github.com/user-attachments/assets/500b5302-a803-49e3-b818-05a1a0fd10f9" />
<img width="75%" alt="checkpoint_04_sia_campaigns" src="https://github.com/user-attachments/assets/a87087a1-e5ee-4457-8343-116f8e835f02" />
<img width="75%" alt="checkpoint_05_sensitivity_analysis" src="https://github.com/user-attachments/assets/d5c19e3c-3c2d-4a09-a3b9-5b976aeed2f6" />


## Code Artifacts

The five AI-generated scripts from this experiment have been preserved in the repository under:

`experiments/jenner_measles_mcp_2026_12_20/`

They are pinned to commit:

[`f048fe7aef5fcd4dc4cfe8d4226cd66fadfb4959`](https://github.com/InstituteforDiseaseModeling/laser-measles/commit/f048fe7aef5fcd4dc4cfe8d4226cd66fadfb4959)

These files represent the exact outputs produced during the MCP experiment and are retained as research artifacts. They are **not maintained production examples** and may depend on the `laser-measles` API v. 0.9.0 (as of February 2026).

---

### Checkpoints

#### 1. `checkpoint_01_single_patch.py`
Baseline single-patch SEIR model. Establishes basic transmission dynamics and visualization output.

#### 2. `checkpoint_02_spatial_gravity.py`
Introduces multi-patch spatial structure with gravity mixing. Demonstrates spatial heterogeneity and cross-node transmission.

#### 3. `checkpoint_03_vital_dynamics.py`
Adds births, aging, and maternal immunity. Explores demographic turnover and long-term endemic structure.

#### 4. `checkpoint_04_sia_campaigns.py`
Implements SIA campaigns and vaccination dynamics. Demonstrates discrete intervention effects and transient susceptibility suppression.

#### 5. `checkpoint_05_sensitivity_analysis.py`
Performs a structured sensitivity analysis across key parameters. Produces comparative outputs suitable for scientific interpretation.

---

## Reproducibility Context

- Python 3.11  
- `/var/opt/idm/venv_measles_docs` virtual environment  
- `jenner-measles-mcp` (v0.9.2)  
- MCP servers running locally  
- Claude Code used as the orchestrating interface  

The scripts were generated without manual inspection of the codebase (“no spelunking”), relying strictly on documented APIs and MCP-mediated interactions.

---

## Purpose of Preservation

These files are retained to:

- Demonstrate MCP-mediated model construction  
- Provide a reproducible example of AI-guided incremental modeling  
- Serve as a historical artifact of the experiment  
- Show how complexity evolved across checkpoints  

They are intentionally stored under `experiments/` to distinguish them from maintained library examples.