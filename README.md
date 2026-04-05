# Amazon Air Optimization

This project implements a linear programming solution in Python for an Amazon Air cargo distribution optimization problem. The model minimizes total shipping cost while satisfying fulfillment center demand and respecting hub and focus city capacity constraints.

## Project Overview

The optimization problem is based on an Amazon Air network with:

- two hubs
- focus cities
- fulfillment centers with monthly cargo demand
- transportation costs between locations

The objective is to determine how much cargo should be shipped along each valid route in order to minimize overall transportation cost.

## Optimization Approach

The solution uses linear programming with the PuLP library in Python.

### Decision Variables

- `x[i,j]`: cargo shipped from hub `i` to focus city `j`
- `y[i,k]`: cargo shipped from hub `i` directly to center `k`
- `z[j,k]`: cargo shipped from focus city `j` to center `k`

### Objective Function

Minimize total transportation cost across all valid shipping routes.

### Constraints

- hub capacity constraints
- focus city capacity constraints
- flow conservation at focus cities
- demand satisfaction at fulfillment centers

## Repository Contents

- `main.py` — optimization model and solver
- `requirements.txt` — Python dependencies
- `README.md` — project overview and instructions

## Setup Instructions

1. Create and activate a virtual environment.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv311
.venv311\Scripts\Activate.ps1

- `output/` — generated chart images from the optimization results
The program also generates chart images in the `output` folder to visualize shipment flows, cost distribution, node throughput, and demand satisfaction.