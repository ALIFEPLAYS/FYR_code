#!/bin/zsh
cd "${0:A:h}" || exit 1
export SETUPTOOLS_USE_DISTUTILS=stdlib
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python run_all.py "$@"
elif [[ -x /opt/miniconda3/envs/thesis-pyomo/bin/python ]]; then
  exec /opt/miniconda3/envs/thesis-pyomo/bin/python run_all.py "$@"
else
  exec python3 run_all.py "$@"
fi
