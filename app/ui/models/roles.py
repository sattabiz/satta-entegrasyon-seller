from app.core.qt import Qt

# Modellerden ham nesneyi (Order, OrderLine, CatalogItem) almak için ortak rol.
OBJECT_ROLE = Qt.UserRole + 1
# Satırın eşleşme rengi (koyu, açık) ya da None.
PAIR_COLOR_ROLE = Qt.UserRole + 2
