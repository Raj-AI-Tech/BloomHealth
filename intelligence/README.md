# BloomHealth Intelligence Package

Contains domain-pure Python modules independent of FastAPI/SQLAlchemy:
- `data_generation/generator.py`: Reproducible synthetic hospital dataset generator (`seed=42`).
- `preprocessing/features.py`: Strictly causal time-series lag, rolling, and cyclical feature builder.
- `forecasting/admission_forecaster.py`: Scikit-learn training, chronological evaluation, and recursive multi-step forecasting.
- `inventory_prediction/inventory_forecaster.py`: Exponential smoothing consumption & reorder calculations.
- `optimization/resource_optimizer.py`: Google OR-Tools CP-SAT constrained staffing allocator.
- `simulation/crisis_simulator.py`: Non-mutating crisis stress-test simulator.
- `evaluation/evaluator.py`: Saved evaluation report reader.
