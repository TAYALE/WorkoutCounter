import QtQuick 2.0
import Sailfish.Silica 1.0

/*
 * MainPage - settings (FR8/FR9), preset history (FR10), mute (FR11)
 * and the start button. The actual session runs on WorkoutPage.
 */
Page {
    id: mainPage

    property var workoutController

    /* Sliders lose their value binding once the user drags them, so
     * re-apply the controller values explicitly when needed. */
    function syncFromController() {
        initialSlider.value = workoutController.initialDuration
        exerciseSlider.value = workoutController.exerciseDuration
        restSlider.value = workoutController.restDuration
        repsSlider.value = workoutController.repetitions
    }

    function presetText(p) {
        return qsTr("%1s prep, %2s exercise, %3s rest, %4 reps")
                .arg(p.initial).arg(p.exercise).arg(p.rest).arg(p.reps)
    }

    onStatusChanged: {
        if (status === PageStatus.Activating) {
            syncFromController()
            errorLabel.text = ""
        }
    }

    SilicaFlickable {
        anchors.fill: parent
        contentHeight: column.height + 2 * Theme.paddingLarge

        PullDownMenu {
            MenuItem {
                text: workoutController.muted ? qsTr("Unmute") : qsTr("Mute")
                onClicked: workoutController.toggleMute()
            }
        }

        PageHeader {
            id: header
            title: qsTr("WorkoutCounter")
        }

        Column {
            id: column
            width: parent.width - 2 * Theme.paddingLarge
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: header.bottom
            spacing: Theme.paddingLarge

            Slider {
                id: initialSlider
                width: parent.width
                label: qsTr("Preparation period")
                minimumValue: 0
                maximumValue: 200
                stepSize: 1
                value: workoutController.initialDuration
                valueText: value + " " + qsTr("s")
                onValueChanged: workoutController.initialDuration = Math.round(value)
            }

            Slider {
                id: exerciseSlider
                width: parent.width
                label: qsTr("Exercise period")
                minimumValue: 1
                maximumValue: 200
                stepSize: 1
                value: workoutController.exerciseDuration
                valueText: value + " " + qsTr("s")
                onValueChanged: workoutController.exerciseDuration = Math.round(value)
            }

            Slider {
                id: restSlider
                width: parent.width
                label: qsTr("Rest period")
                minimumValue: 0
                maximumValue: 200
                stepSize: 1
                value: workoutController.restDuration
                valueText: value === 0 ? qsTr("off") : value + " " + qsTr("s")
                onValueChanged: workoutController.restDuration = Math.round(value)
            }

            Slider {
                id: repsSlider
                width: parent.width
                label: qsTr("Repetitions")
                minimumValue: 1
                maximumValue: 200
                stepSize: 1
                value: workoutController.repetitions
                valueText: value + " " + qsTr("reps")
                onValueChanged: workoutController.repetitions = Math.round(value)
            }

            Label {
                width: parent.width
                visible: workoutController.presets.length > 0
                text: qsTr("Recent presets")
                color: Theme.highlightColor
                font.pixelSize: Theme.fontSizeSmall
            }

            Repeater {
                model: workoutController.presets

                delegate: ListItem {
                    width: column.width
                    contentHeight: Theme.itemSizeSmall
                    showMenuOnPressAndHold: false

                    Label {
                        x: Theme.paddingLarge
                        width: parent.width - 2 * Theme.paddingLarge
                        anchors.verticalCenter: parent.verticalCenter
                        text: mainPage.presetText(modelData)
                        truncationMode: TruncationMode.Fade
                    }

                    onClicked: {
                        workoutController.applyPreset(modelData)
                        mainPage.syncFromController()
                    }
                }
            }

            Label {
                id: errorLabel
                width: parent.width
                visible: text.length > 0
                color: Theme.highlightColor
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }

            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Start workout")
                onClicked: {
                    if (workoutController.startWorkout()) {
                        pageStack.push(Qt.resolvedUrl("WorkoutPage.qml"),
                                       { "workoutController": workoutController })
                    }
                }
            }
        }
    }

    Connections {
        target: workoutController
        onConfigError: errorLabel.text = message
    }
}
