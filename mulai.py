"""Titik masuk. Jendela OSIRIS tidak memuat Qt, jadi dipisah sebelum impor aplikasi."""
import sys

if len(sys.argv) == 3 and sys.argv[1] == "--osiris":
    import osiris
    sys.exit(osiris.jendela(sys.argv[2]))

import aplikasi

sys.exit(aplikasi.utama())
