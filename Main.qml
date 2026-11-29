import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: fenetre

    required property QtObject nuit

    title: "Nuit grise"
    visible: false
    width: Kirigami.Units.gridUnit * 24
    height: Kirigami.Units.gridUnit * 21
    minimumWidth: Kirigami.Units.gridUnit * 20
    minimumHeight: Kirigami.Units.gridUnit * 18

    component Chiffres: Controls.SpinBox {
        from: 0
        editable: true
        wrap: true
        textFromValue: value => String(value).padStart(2, "0")
        valueFromText: text => parseInt(text, 10) || 0
    }

    component Heure: RowLayout {
        property alias heures: h.value
        property alias minutes: m.value
        signal modifiee()

        Chiffres { id: h; to: 23; onValueModified: parent.modifiee() }
        Controls.Label { text: ":" }
        Chiffres { id: m; to: 59; onValueModified: parent.modifiee() }
    }

    function enregistrerHeures() {
        nuit.reglerHeures(debut.heures, debut.minutes, fin.heures, fin.minutes)
    }

    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.None

    pageStack.initialPage: Kirigami.ScrollablePage {
        ColumnLayout {
            spacing: Kirigami.Units.largeSpacing

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                type: Kirigami.MessageType.Error
                text: fenetre.nuit.erreur
                visible: fenetre.nuit.erreur !== ""
            }

            Kirigami.Heading {
                text: fenetre.nuit.gris ? "Écran en niveaux de gris" : "Écran en couleurs"
            }
            Controls.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: fenetre.nuit.detail
            }
            Controls.Button {
                icon.name: "contrast"
                text: fenetre.nuit.gris ? "Remettre les couleurs" : "Passer en gris"
                onClicked: fenetre.nuit.basculer()
            }

            Kirigami.Heading {
                Layout.topMargin: Kirigami.Units.largeSpacing
                level: 3
                text: "Programmation"
            }
            Controls.CheckBox {
                text: "Passer en gris tous les jours"
                checked: fenetre.nuit.automatique
                onToggled: fenetre.nuit.reglerAutomatique(checked)
            }
            GridLayout {
                columns: 2
                columnSpacing: Kirigami.Units.largeSpacing
                enabled: fenetre.nuit.automatique

                Controls.Label { text: "Début :" }
                Heure {
                    id: debut
                    heures: fenetre.nuit.debutH
                    minutes: fenetre.nuit.debutM
                    onModifiee: fenetre.enregistrerHeures()
                }
                Controls.Label { text: "Fin :" }
                Heure {
                    id: fin
                    heures: fenetre.nuit.finH
                    minutes: fenetre.nuit.finM
                    onModifiee: fenetre.enregistrerHeures()
                }
            }

            Kirigami.Heading {
                Layout.topMargin: Kirigami.Units.largeSpacing
                level: 3
                text: "Retarder le gris"
            }
            RowLayout {
                enabled: fenetre.nuit.automatique
                Controls.Button {
                    text: "D’une heure"
                    onClicked: fenetre.nuit.reporter(1)
                }
                Controls.Button {
                    text: "De deux heures"
                    onClicked: fenetre.nuit.reporter(2)
                }
                Controls.Button {
                    text: "Pas ce soir"
                    onClicked: fenetre.nuit.reporter(0)
                }
            }
            Controls.Button {
                icon.name: "edit-undo"
                text: "Revenir à la programmation"
                enabled: fenetre.nuit.derogation
                onClicked: fenetre.nuit.reprendre()
            }
        }
    }
}
