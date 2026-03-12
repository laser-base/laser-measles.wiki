## Environment
- jenner MCP service (laser-core)
- Jenner-measles MCP service (laser-measles)
- Claude Code 

(MCP Servers running locally out of docker)

## Prompt

_Using python3.11, and the /var/opt/idm/venv_measles_doc venv, and using ONLY the mcp servers to learn about laser-core and laser-measles, I want you to find the most interesting laser-measles disease model such that versions of each of the 3 base models (ABM, Compartmental, and Biweekly) mostly converge in terms of their behavior._

## Results

<img width="878" height="871" alt="image" src="https://github.com/user-attachments/assets/654958b5-92e8-4cd3-b136-60af1f580aea" />

## Observation

Claude managed to get all 3 models to recreate the classic measles biennial epidemic phenomenon, with similar parameter inputs. This is indeed an interesting result. These is not in the docs was an example.

## Code
[Script](https://github.com/InstituteforDiseaseModeling/laser-mcp/blob/experiments/workspace/2026-02-23/three_model_convergence.py)