import QtQuick
import QtQuick3D
View3D {
    id: view
    property real turn: 0
    PerspectiveCamera { z: 240 }
    DirectionalLight { eulerRotation: Qt.vector3d(-28,-42,0); brightness: 1.4 }
    Model {
        source: "#Cube"
        eulerRotation: Qt.vector3d(32,view.turn,32)
        materials: PrincipledMaterial {
            baseColor: "#38bdd4"
            metalness: 0.32
            roughness: 0.35
            emissiveFactor: Qt.vector3d(0.03,0.15,0.22)
        }
    }
}
