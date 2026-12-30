import QtQuick 2.0
import Sailfish.Silica 1.0

import "pages"
import "components"

ApplicationWindow {
    id: app

    // FR15: portrait only
    allowedOrientations: Orientation.Portrait

    initialPage: MainPage { workoutController: controller }

    WorkoutController {
        id: controller
        appActive: app.applicationActive
    }
}
