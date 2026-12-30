import QtQuick 2.0
import QtQuick.LocalStorage 2.0

/*
 * Storage - minimal persistent key-value store backed by SQLite
 * (QtQuick.LocalStorage). Used for settings and presets (FR13).
 * Values are stored as strings; callers serialize objects as JSON.
 */
Item {
    id: storage

    property var db: null

    function openDB() {
        if (db !== null) {
            return
        }
        db = LocalStorage.openDatabaseSync("harbour-workoutcounter", "",
                                           "WorkoutCounter storage", 100000)
        if (db.version == "") {
            db.changeVersion("", "1", function(tx) {
                tx.executeSql("CREATE TABLE IF NOT EXISTS Settings(" +
                              "key TEXT PRIMARY KEY, value TEXT)")
            })
        }
    }

    function setValue(key, value) {
        openDB()
        db.transaction(function(tx) {
            tx.executeSql("INSERT OR REPLACE INTO Settings (key, value) " +
                          "VALUES (?, ?)", [key, String(value)])
        })
    }

    function getValue(key) {
        openDB()
        var result = null
        db.transaction(function(tx) {
            var rs = tx.executeSql("SELECT value FROM Settings WHERE key=?", [key])
            if (rs.rows.length > 0) {
                result = rs.rows.item(0).value
            }
        })
        return result
    }
}
