# Contributing to AgentShield 🛡️

We welcome community contributions from developers, researchers, and AI builders worldwide!

## How to Get Involved

1. **Fork & Clone**:
   ```bash
   git clone https://github.com/somaliabdalla734-arch/Agentshield.git
   cd Agentshield
   ```

2. **Set up Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Or `venv\Scripts\activate` on Windows
   pip install -e ".[dev]"
   ```

3. **Run Tests**:
   ```bash
   pytest -v
   ```

4. **Submit a Pull Request**:
   - Create a feature branch (`git checkout -b feature/awesome-guardrail`).
   - Ensure all unit tests pass.
   - Open a PR describing your improvement.

## Areas Where We Need Help
- Adding support for more local inference engines (vLLM, Ollama, LM Studio).
- Extended regex & semantic heuristics for PII and adversarial jailbreaks.
- Real-time WebSockets streaming support for the embedded dashboard.
- Native SDK wrappers (TypeScript, Rust, Go).
