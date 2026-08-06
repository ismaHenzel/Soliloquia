pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The three languages, each named in its own tongue. Both the password scroll
// and the appearance panel show this one component: a language offered in two
// places by two controls is two controls that will disagree one day.
Row {
    id: root

    spacing: 14

    Repeater {
        model: Preferences.languages

        Pick {
            required property var modelData

            label: modelData.name
            chosen: Preferences.language === modelData.id

            onChose: Preferences.language = modelData.id
        }
    }
}
