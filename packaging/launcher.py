"""PyInstaller entry point for the standalone Custos app."""
import multiprocessing

from custos.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
