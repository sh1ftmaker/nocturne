# source this: sets up the Isaac Gym Preview 4 / Python 3.8 / torch 2.4.1+cu118 env
PHYS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export UV_PYTHON_INSTALL_DIR="$PHYS/env/python" UV_CACHE_DIR="$PHYS/env/uv-cache"
source "$PHYS/env/ig/bin/activate"
export LD_LIBRARY_PATH="$(dirname "$(readlink -f "$PHYS/env/ig/bin/python")")/../lib:${LD_LIBRARY_PATH:-}"
export PHYS
