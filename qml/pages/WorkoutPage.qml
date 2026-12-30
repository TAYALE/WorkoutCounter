import QtQuick 2.0
import Sailfish.Silica 1.0

/*
 * WorkoutPage - the running session: phase label, countdown (FR1),
 * repetition counter (FR2), pause/resume/stop (FR6) and mute (FR11).
 * Navigating back aborts the session.
 */
Page {
    id: workoutPage

    property var workoutController

    property string phaseText: {
        switch (workoutController.phase) {
        case "initial":   return qsTr("Get ready")
        case "exercise":  return qsTr("Exercise")
        case "rest":      return qsTr("Rest")
        case "complete":  return qsTr("Workout complete!")
        default:          return ""
        }
    }

    property string repText: {
        if (workoutController.phase === "exercise" ||
                workoutController.phase === "rest") {
            return qsTr("Rep %1 of %2")
                    .arg(workoutController.currentRep)
                    .arg(workoutController.totalReps)
        }
        return ""
    }

    // Navigating back aborts the running session.
    onStatusChanged: {
        if (status === PageStatus.Deactivating && workoutController.sessionActive) {
            workoutController.stopWorkout()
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

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: workoutPage.phaseText
                color: Theme.highlightColor
                font.pixelSize: Theme.fontSizeLarge
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: workoutController.remainingSeconds
                font.pixelSize: Theme.fontSizeHuge
                font.bold: true
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: workoutPage.repText
                visible: text.length > 0
                font.pixelSize: Theme.fontSizeLarge
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Paused")
                visible: workoutController.paused
                color: Theme.highlightColor
                font.pixelSize: Theme.fontSizeMedium
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: Theme.paddingLarge
                visible: workoutController.sessionActive

                Button {
                    text: workoutController.paused ? qsTr("Resume") : qsTr("Pause")
                    onClicked: workoutController.pauseResume()
                }

                Button {
                    text: qsTr("Stop")
                    onClicked: {
                        workoutController.stopWorkout()
                        pageStack.pop()
                    }
                }
            }

            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Done")
                visible: workoutController.phase === "complete"
                onClicked: pageStack.pop()
            }
        }
    }
}
