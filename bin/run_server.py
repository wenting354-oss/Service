from __future__ import annotations

import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    # 约定优先使用项目根目录的 .venv，保证依赖版本一致。
    # 若本地不存在 .venv，则回退到当前解释器。
    root = Path(__file__).resolve().parents[1]
    venv_python = root / ".venv" / "Scripts" / "python.exe"
    python_exec = str(venv_python if venv_python.exists() else Path(sys.executable))

    project = Path(__file__).resolve().parents[1] / "cerebra"
    subprocess.run([python_exec, "main.py"], cwd=project, check=True)
