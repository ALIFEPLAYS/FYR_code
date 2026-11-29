"""Shared file locations for the four-section project layout."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUPERPRO_DIR = ROOT / '01_SuperPro'
LCA_DIR = ROOT / '02_LCA'
SEQUENTIAL_DIR = ROOT / '03_Sequential_Modelling'
JOINT_DIR = ROOT / '05_Joint_MILP'
