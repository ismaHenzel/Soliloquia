"""What the diary says, in each of the three languages it speaks.

Nothing here imports Qt: the tables and the date arithmetic are testable
without a QApplication, the same way `theme.py` is.

There is no silent fallback for a missing key. A `preferences.json` can be
corrupt -- it comes off a disk -- and `preferences.py` guards every value it
reads from one. These tables come out of the repository, so a key that is
missing is a bug in the source, and falling back to English underneath would
hide exactly what has to be seen. `tests/core/test_strings.py` makes it a build
failure instead.
"""

from __future__ import annotations

import datetime
from typing import Final, TypedDict


class Language(TypedDict):
    id: str
    name: str
    locale: str


# Each language names itself in its own tongue, always -- a selector that
# translates along with the interface is a trap for whoever picked the wrong
# one. Same rule the hands follow for being proper nouns.
#
# The locale is what `CalendarPane.qml` hands to `Qt.locale()` for the month
# names and the weekday row.
LANGUAGES: Final[tuple[Language, ...]] = (
    {"id": "pt", "name": "Português", "locale": "pt_BR"},
    {"id": "en", "name": "English", "locale": "en_US"},
    {"id": "es", "name": "Español", "locale": "es_ES"},
)

# English, not Portuguese: a system in German or Japanese is likelier to be
# read in English than in the language this diary happened to be written in.
DEFAULT_LANGUAGE: Final = "en"

MONTHS: Final[dict[str, tuple[str, ...]]] = {
    "pt": (
        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ),
    "en": (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ),
    "es": (
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ),
}

# "20 July 2026" rather than "July 20, 2026": it keeps the same shape as the
# other two -- day, month, year -- and suits the diary's classical register.
DATE_FORMATS: Final[dict[str, str]] = {
    "pt": "{day} de {month} de {year}",
    "en": "{day} {month} {year}",
    "es": "{day} de {month} de {year}",
}

TEXTS: Final[dict[str, dict[str, str]]] = {
    "pt": {
        # the password scroll
        "createPassword": "Crie a senha do seu diário",
        "enterPassword": "Informe a senha",
        "confirmPassword": "confirme a senha",
        "noRecovery": (
            "Não há recuperação. Se esquecer a senha, "
            "o diário estará perdido para sempre."
        ),
        "passwordsDoNotMatch": "As senhas não coincidem",
        "closeAndQuit": "Fechar o diário e sair",
        # what the store reports
        "wrongPassword": "Senha incorreta",
        "emptyPassword": "A senha não pode ser vazia",
        "corrupted": (
            "O arquivo do diário está corrompido e não será sobrescrito. "
            "Restaure a cópia diary.enc.bak (na mesma pasta) e abra novamente."
        ),
        "readFailed": "Não foi possível ler o diário",
        "saveFailed": "Falha ao salvar o diário",
        "destroyFailed": "Não foi possível apagar o diário",
        "oldCopyNotRemoved": (
            "A senha foi trocada, mas a cópia diary.enc.bak da senha antiga "
            "continua na pasta e ainda abre o diário. Apague-a à mão."
        ),
        "alreadyOpen": "Soliloquia já está aberto em outra janela.",
        # the diary page
        "closeAndLock": "Fechar e trancar o diário",
        "previousPage": "Página anterior",
        "nextPage": "Próxima página",
        "openSearch": "Abrir a busca",
        "openAppearance": "Abrir a aparência",
        # the selection bar
        "mark": "Marcar",
        "markDescription": "Marcar o trecho selecionado",
        "createChapter": "Criar Capítulo",
        "createChapterDescription": "Criar um capítulo com o trecho selecionado",
        "unmarkChapter": "Desmarcar Capítulo",
        "unmarkChapterDescription": "Desfazer o capítulo do trecho selecionado",
        "endChapter": "Finalizar Capítulo",
        # the search scroll
        "viewDates": "Data",
        "viewWords": "Palavras",
        "viewChapters": "Capítulos",
        "searchWord": "buscar palavra",
        "foundIn": "Encontrado em:",
        "nothingFound": "Nada encontrado",
        "moreResults": "há mais ocorrências",
        "searchChapter": "buscar capítulo",
        "noChaptersYet": "Nenhum capítulo ainda",
        "noChapterNamed": "Nenhum capítulo com esse nome",
        "previousMonth": "Mês anterior",
        "nextMonth": "Próximo mês",
        "goToThisPage": "ir para esta página",
        # the appearance scroll
        "light": "Luz",
        "lightMode": "Claro",
        "nightMode": "Noturno",
        "hand": "Mão",
        "size": "Tamanho",
        "ink": "Tinta",
        "parchment": "Pergaminho",
        "edges": "Bordas",
        "tornEdges": "Recortadas",
        "straightEdges": "Retas",
        "language": "Idioma",
        "smaller": "Diminuir a letra",
        "larger": "Aumentar a letra",
        "colorNamed": "Cor",
        "exactColor": "Cor exata, em hexadecimal",
        # the diary itself
        "theDiary": "O diário",
        "changePassword": "Trocar a senha",
        "destroyDiary": "Destruir o diário",
        "destroyTitle": "Destruir o diário",
        "destroyAsk": "Informe a senha para continuar",
        "destroySure": (
            "Isto apaga tudo o que foi escrito, para sempre. "
            "Não há cópia e não há volta."
        ),
        "destroyConfirm": "Destruir",
        "changePasswordTitle": "Trocar a senha",
        "currentPasswordAsk": "Informe a senha atual",
        "newPassword": "A senha nova",
        "confirmNewPassword": "confirme a senha nova",
        "changeConfirm": "Trocar",
        "passwordChanged": "A senha foi trocada",
        "keepGoing": "Continuar",
        "goBack": "Voltar",
        "cancel": "Cancelar",
        # the launcher entry, read by the desktop environment
        "launcherComment": "Diário pessoal criptografado, em pergaminho antigo",
    },
    "en": {
        "createPassword": "Create your diary's password",
        "enterPassword": "Enter the password",
        "confirmPassword": "confirm the password",
        "noRecovery": (
            "There is no recovery. If you forget the password, "
            "the diary is lost forever."
        ),
        "passwordsDoNotMatch": "The passwords do not match",
        "closeAndQuit": "Close the diary and quit",
        "wrongPassword": "Wrong password",
        "emptyPassword": "The password cannot be empty",
        "corrupted": (
            "The diary file is corrupted and will not be overwritten. "
            "Restore the diary.enc.bak copy (in the same folder) and open it again."
        ),
        "readFailed": "Could not read the diary",
        "saveFailed": "Could not save the diary",
        "destroyFailed": "The diary could not be erased",
        "oldCopyNotRemoved": (
            "The password was changed, but the diary.enc.bak copy under the old "
            "one is still in the folder and still opens the diary. Delete it by "
            "hand."
        ),
        "alreadyOpen": "Soliloquia is already open in another window.",
        "closeAndLock": "Close and lock the diary",
        "previousPage": "Previous page",
        "nextPage": "Next page",
        "openSearch": "Open the search",
        "openAppearance": "Open the appearance",
        "mark": "Mark",
        "markDescription": "Mark the selected passage",
        "createChapter": "Create Chapter",
        "createChapterDescription": "Create a chapter with the selected passage",
        "unmarkChapter": "Unmark Chapter",
        "unmarkChapterDescription": "Undo the chapter on the selected passage",
        "endChapter": "End Chapter",
        "viewDates": "Dates",
        "viewWords": "Words",
        "viewChapters": "Chapters",
        "searchWord": "search word",
        "foundIn": "Found in:",
        "nothingFound": "Nothing found",
        "moreResults": "more occurrences",
        "searchChapter": "search chapter",
        "noChaptersYet": "No chapters yet",
        "noChapterNamed": "No chapter with that name",
        "previousMonth": "Previous month",
        "nextMonth": "Next month",
        "goToThisPage": "go to this page",
        "light": "Light",
        # "Day", not "Light": the row is already called Light, and
        # "Light: Light / Night" reads as a mistake.
        "lightMode": "Day",
        "nightMode": "Night",
        "hand": "Hand",
        "size": "Size",
        "ink": "Ink",
        "parchment": "Parchment",
        "edges": "Edges",
        "tornEdges": "Torn",
        "straightEdges": "Straight",
        "language": "Language",
        "smaller": "Make the letter smaller",
        "larger": "Make the letter larger",
        "colorNamed": "Colour",
        "exactColor": "Exact colour, in hexadecimal",
        "theDiary": "The diary",
        "changePassword": "Change the password",
        "destroyDiary": "Destroy the diary",
        "destroyTitle": "Destroy the diary",
        "destroyAsk": "Enter the password to go on",
        "destroySure": (
            "This erases everything written, for good. "
            "There is no copy and no way back."
        ),
        "destroyConfirm": "Destroy",
        "changePasswordTitle": "Change the password",
        "currentPasswordAsk": "Enter the current password",
        "newPassword": "The new password",
        "confirmNewPassword": "confirm the new password",
        "changeConfirm": "Change",
        "passwordChanged": "The password was changed",
        "keepGoing": "Continue",
        "goBack": "Back",
        "cancel": "Cancel",
        # the launcher entry, read by the desktop environment
        "launcherComment": "An encrypted personal diary on old parchment",
    },
    "es": {
        "createPassword": "Cree la contraseña de su diario",
        "enterPassword": "Escriba la contraseña",
        "confirmPassword": "confirme la contraseña",
        "noRecovery": (
            "No hay recuperación. Si olvida la contraseña, "
            "el diario estará perdido para siempre."
        ),
        "passwordsDoNotMatch": "Las contraseñas no coinciden",
        "closeAndQuit": "Cerrar el diario y salir",
        "wrongPassword": "Contraseña incorrecta",
        "emptyPassword": "La contraseña no puede estar vacía",
        "corrupted": (
            "El archivo del diario está dañado y no será sobrescrito. "
            "Restaure la copia diary.enc.bak (en la misma carpeta) y ábralo de nuevo."
        ),
        "readFailed": "No se pudo leer el diario",
        "saveFailed": "No se pudo guardar el diario",
        "destroyFailed": "No se pudo borrar el diario",
        "oldCopyNotRemoved": (
            "La contraseña fue cambiada, pero la copia diary.enc.bak de la "
            "contraseña anterior sigue en la carpeta y todavía abre el diario. "
            "Bórrela a mano."
        ),
        "alreadyOpen": "Soliloquia ya está abierto en otra ventana.",
        "closeAndLock": "Cerrar y trancar el diario",
        "previousPage": "Página anterior",
        "nextPage": "Página siguiente",
        "openSearch": "Abrir la búsqueda",
        "openAppearance": "Abrir la apariencia",
        "mark": "Marcar",
        "markDescription": "Marcar el fragmento seleccionado",
        "createChapter": "Crear Capítulo",
        "createChapterDescription": "Crear un capítulo con el fragmento seleccionado",
        "unmarkChapter": "Desmarcar Capítulo",
        "unmarkChapterDescription": "Deshacer el capítulo del fragmento seleccionado",
        "endChapter": "Finalizar Capítulo",
        "viewDates": "Fecha",
        "viewWords": "Palabras",
        "viewChapters": "Capítulos",
        "searchWord": "buscar palabra",
        "foundIn": "Encontrado en:",
        "nothingFound": "Nada encontrado",
        "moreResults": "más ocurrencias",
        "searchChapter": "buscar capítulo",
        "noChaptersYet": "Ningún capítulo todavía",
        "noChapterNamed": "Ningún capítulo con ese nombre",
        "previousMonth": "Mes anterior",
        "nextMonth": "Mes siguiente",
        "goToThisPage": "ir a esta página",
        "light": "Luz",
        "lightMode": "Claro",
        "nightMode": "Nocturno",
        "hand": "Mano",
        "size": "Tamaño",
        "ink": "Tinta",
        "parchment": "Pergamino",
        "edges": "Bordes",
        "tornEdges": "Recortados",
        "straightEdges": "Rectos",
        "language": "Idioma",
        "smaller": "Reducir la letra",
        "larger": "Agrandar la letra",
        "colorNamed": "Color",
        "exactColor": "Color exacto, en hexadecimal",
        "theDiary": "El diario",
        "changePassword": "Cambiar la contraseña",
        "destroyDiary": "Destruir el diario",
        "destroyTitle": "Destruir el diario",
        "destroyAsk": "Escriba la contraseña para continuar",
        "destroySure": (
            "Esto borra todo lo escrito, para siempre. No hay copia ni vuelta atrás."
        ),
        "destroyConfirm": "Destruir",
        "changePasswordTitle": "Cambiar la contraseña",
        "currentPasswordAsk": "Escriba la contraseña actual",
        "newPassword": "La contraseña nueva",
        "confirmNewPassword": "confirme la contraseña nueva",
        "changeConfirm": "Cambiar",
        "passwordChanged": "La contraseña fue cambiada",
        "keepGoing": "Continuar",
        "goBack": "Volver",
        "cancel": "Cancelar",
        # the launcher entry, read by the desktop environment
        "launcherComment": "Diario personal cifrado, en pergamino antiguo",
    },
}


# Built once: `Preferences.locale` is a Property the QML reads by binding, and
# it comes through here.
_LANGUAGES_BY_ID: Final = {language["id"]: language for language in LANGUAGES}


def language_by_id(language_id: str) -> Language:
    """The language with this id, or the default -- an id nobody offers any
    more must not leave the diary with no words at all.

    A missing default raises rather than falling back again:
    `test_the_three_languages_are_offered` already makes that a red build, and
    a third layer of defence would only hide it.
    """

    return _LANGUAGES_BY_ID.get(language_id, _LANGUAGES_BY_ID[DEFAULT_LANGUAGE])


def language_for_locale(locale_name: str) -> str:
    """The language a system locale asks for, or English.

    Takes the name rather than reading `QLocale` itself, so this file keeps
    importing no Qt and the fallback is testable without a system to fake.
    """

    spoken = locale_name.split("_")[0].lower()
    for language in LANGUAGES:
        if language["id"] == spoken:
            return language["id"]

    return DEFAULT_LANGUAGE


def text_for(language: str) -> dict[str, str]:
    """Every phrase in this language."""

    return TEXTS.get(language, TEXTS[DEFAULT_LANGUAGE])


def format_date(iso_date: str, language: str) -> str:
    """An ISO date written out: "20 de julho de 2026", "20 July 2026"."""

    date = datetime.date.fromisoformat(iso_date)
    chosen = language if language in MONTHS else DEFAULT_LANGUAGE

    return DATE_FORMATS[chosen].format(
        day=date.day, month=MONTHS[chosen][date.month - 1], year=date.year
    )
