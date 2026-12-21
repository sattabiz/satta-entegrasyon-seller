"""Tekrar kullanılabilir arayüz bileşenleri.

Ekranlar Qt widget'larını doğrudan stillendirmez; buradaki fabrikaları kullanır.
Bileşenler görünümü yalnızca variant/role property'si ile seçer (stylesheet.py).
"""
from app.ui.components.buttons import button, flash_feedback, nav_button  # noqa: F401
from app.ui.components.dialogs import ask, confirm, show_error, show_info, show_warning  # noqa: F401
from app.ui.components.form import FormGroup  # noqa: F401
from app.ui.components.inputs import SearchField, combo, password_field, text_field  # noqa: F401
from app.ui.components.labels import badge, label  # noqa: F401
from app.ui.components.layout import HeaderStrip, Panel, hbox, vbox  # noqa: F401
from app.ui.components.steps_dialog import StepsDialog  # noqa: F401
from app.ui.components.tables import configure_list, configure_table  # noqa: F401
