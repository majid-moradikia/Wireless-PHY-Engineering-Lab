# Optional experiment notebooks

The main technical reference is the [project guide](../README.md). These three notebooks provide short executable investigations rather than repeating all eight lessons.

- [Constellation and AWGN](01_constellation_and_awgn.ipynb)
- [BER, EVM and diagnostics](02_ber_evm_diagnostics.ipynb)
- [Adaptation and integrated link](03_adaptation_and_link.ipynb)

From the repository root, run `python -m pip install -r requirements-notebooks.txt`, then `python -m jupyter lab` and open these files. Saved numerical outputs and figures were produced by sequential execution in separate Python namespaces; the review environment did not have a native Jupyter kernel. The notebook schemas were validated using nbformat. The Python regression suite, numerical experiment runner and static lab do not require Jupyter.
