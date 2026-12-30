TARGET = harbour-workoutcounter

CONFIG += sailfishapp

QT += multimedia

SOURCES += \
    src/harbour-workoutcounter.cpp

OTHER_FILES += \
    qml/harbour-workoutcounter.qml \
    qml/pages/MainPage.qml \
    qml/pages/WorkoutPage.qml \
    qml/components/WorkoutController.qml \
    qml/components/Storage.qml \
    qml/js/workoutengine.js \
    translations/harbour-workoutcounter.ts \
    rpm/harbour-workoutcounter.spec \
    harbour-workoutcounter.desktop \
    harbour-workoutcounter.qrc

RESOURCES += \
    harbour-workoutcounter.qrc

SAILFISHAPP_ICONS = 86x86 108x108 128x128 172x172

# Translations (FR14): all user-facing strings use qsTr() and are collected
# in translations/harbour-workoutcounter.ts (the engineering-language source).
# To ship additional languages (e.g. Dutch), create
# translations/$${TARGET}-nl.ts with lupdate, then uncomment and extend:
#
# CONFIG += sailfishapp_i18n
# TRANSLATIONS += translations/$${TARGET}-nl.ts
