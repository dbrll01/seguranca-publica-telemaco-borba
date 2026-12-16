"""Roda o projeto inteiro: originais -> CSV -> bases processadas.

    python main.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import converter_cape
import converter_ibge
import converter_outros
import montar_base_parana
import montar_base_telemaco

if __name__ == "__main__":
    converter_cape.main()
    converter_ibge.main()
    converter_outros.main()
    montar_base_parana.main()
    montar_base_telemaco.main()
