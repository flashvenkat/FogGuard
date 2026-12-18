# Known Limitations — FogGuard

1. **No Live Indian Railways API:** CRIS/NTES does not provide an open public REST API. Live delay figures in real journeys must be entered manually by the passenger from official NTES/RailOne, while demonstration journeys use explicitly labelled `DEMO` synthetic data.
2. **Heuristic Risk Index:** The 0–100 `heuristicRiskIndex` is a deterministic engineering heuristic, not a statistically calibrated probability derived from historical railway delay distributions.
3. **Schedule-Based Alternatives:** Alternative trains are drawn from the local catalog and labelled *"Schedule-based alternative — availability not verified"*. Seat availability and fares are not queried.
4. **Local vs. Cloud Deployment:** AWS SAM infrastructure (`infrastructure/template.yaml`) is authored and ready, but `aws` and `sam` CLIs are not installed in the local audit environment, so cloud provisioning requires running `sam deploy` from an authenticated AWS environment.
5. **Weather Grid Resolution:** Open-Meteo provides grid-model hourly visibility, which may differ from hyper-local platform fog conditions at a specific railway yard.
