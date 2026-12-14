# Mochi Defender – boot.py fuer das Fahrzeug-Core-Board (Receiver Shield).
# Ersetzt das originale boot.py. Die CyberBrick-Dateien in /app und /bbl bleiben
# unveraendert auf dem Board, mochi_main.py nutzt sie.
import bbl_product
import sys

bbl_product.set_app_name("RC")
bbl_product.set_app_version("01.00.01.01")
del bbl_product

sys.path.append('/app')
import mochi_main

mochi_main.main()
