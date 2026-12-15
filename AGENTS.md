# Working on GridMind

- Report only observed data, commands and results. Document the source and units of future measurements. Never invent data, metrics or successful checks.
- Prevent time-series leakage. For a forecast made today, use only information available at the issue time. Tomorrow's measured temperature is a future observation. A weather forecast issued by the cutoff can be a valid input. Split evaluation periods chronologically and fit preprocessing on training periods only.
- Explain each important mathematical concept in plain language. Define symbols, units and assumptions, and explain how to interpret the result.
- Preserve raw files exactly as received. Write derived datasets under `data/processed/`.
- Write tests for new behavior and run the relevant checks before reporting completion.
- Use project-relative paths. Resolve them from the project location in code where needed, and keep machine-specific settings out of source files.
- Work only on the assigned stage. Record its outcome in the research log and stop at the stage boundary.
