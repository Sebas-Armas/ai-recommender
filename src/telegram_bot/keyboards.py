"""
Teclados inline para el bot de Telegram (men de destinos por comunidades autnomas)
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import List

class Keyboards:
    """Clase para manejar teclados inline funcionales del bot"""
    
    comunidades = [
        ("Andaluca", ["Almera", "Cdiz", "Crdoba", "Granada", "Huelva", "Jan", "Mlaga", "Sevilla"]),
        ("Aragn", ["Huesca", "Teruel", "Zaragoza"]),
        ("Asturias", ["Asturias"]),
        ("Islas Baleares", ["Baleares"]),
        ("Canarias", ["Las Palmas", "Santa Cruz de Tenerife"]),
        ("Cantabria", ["Cantabria"]),
        ("Castilla-La Mancha", ["Albacete", "Ciudad Real", "Cuenca", "Guadalajara", "Toledo"]),
        ("Castilla y Len", ["vila", "Burgos", "Len", "Palencia", "Salamanca", "Segovia", "Soria", "Valladolid", "Zamora"]),
        ("Catalua", ["Barcelona", "Girona", "Lleida", "Tarragona"]),
        ("Extremadura", ["Badajoz", "Cceres"]),
        ("Galicia", ["A Corua", "Lugo", "Ourense", "Pontevedra"]),
        ("La Rioja", ["La Rioja"]),
        ("Madrid", ["Madrid"]),
        ("Murcia", ["Murcia"]),
        ("Navarra", ["Navarra"]),
        ("Pas Vasco", ["lava", "Gipuzkoa", "Bizkaia"]),
        ("Comunidad Valenciana", ["Alicante", "Castelln", "Valencia"]),
        ("Ceuta", ["Ceuta"]),
        ("Melilla", ["Melilla"])
    ]

    def get_main_menu(self) -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton(" Destinos", callback_data="travel_destinations"),
                InlineKeyboardButton(" Categoras", callback_data="travel_categories")
            ],
            [
                InlineKeyboardButton(" Recomendaciones", callback_data="travel_recommendations"),
                InlineKeyboardButton(" Ayuda", callback_data="help")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    def get_destinations_menu(self) -> InlineKeyboardMarkup:
        """Men de comunidades autnomas"""
        keyboard = []
        row = []
        for i, (comunidad, provincias) in enumerate(self.comunidades):
            row.append(InlineKeyboardButton(comunidad, callback_data=f"comunidad_{comunidad}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton(" Volver", callback_data="main_menu")])
        return InlineKeyboardMarkup(keyboard)

    def get_provinces_menu(self, comunidad: str) -> InlineKeyboardMarkup:
        """Men de provincias para una comunidad autnoma"""
        provincias = dict(self.comunidades).get(comunidad, [])
        keyboard = []
        row = []
        for i, provincia in enumerate(provincias):
            row.append(InlineKeyboardButton(provincia, callback_data=f"provincia_{provincia}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton(" Comunidades", callback_data="travel_destinations")])
        return InlineKeyboardMarkup(keyboard)

    def get_categories_menu(self) -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton(" Cultura e Historia", callback_data="category_cultura"),
                InlineKeyboardButton(" Naturaleza", callback_data="category_naturaleza")
            ],
            [
                InlineKeyboardButton(" Volver", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    def get_recommendation_options(self) -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton(" Volver", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    def get_more_options(self) -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton(" Nueva bsqueda", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)