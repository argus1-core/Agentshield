"""PyInstaller entry point for the standalone AgentShield app."""
import multiprocessing

from agentshield.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
