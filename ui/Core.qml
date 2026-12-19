import QtQuick

Rectangle {
    id: root
    color: "#0d1926"
    property bool demo: false
    property bool live: false
    property bool awake: true
    property int quality: 1
    property real amplitude: 0
    property real angle: 0
    property bool moving: awake && visible && (demo || live || pointer.active) && quality > 0
    DragHandler {
        id: pointer
        target: null
        onActiveChanged: if (active) origin = root.angle
        property real origin: 0
        onTranslationChanged: root.angle = origin + translation.x * 0.6
    }
    Item {
        anchors.centerIn: parent
        width: 320; height: 320
        scale: Math.min(root.width,root.height)/320
        Canvas {
            anchors.fill: parent
            onPaint: {
                let c=getContext("2d")
                let g=c.createRadialGradient(160,160,10,160,160,156)
                g.addColorStop(0,"#205477");g.addColorStop(1,"#0d1926")
                c.fillStyle=g;c.fillRect(0,0,320,320)
                c.translate(160,160)
                for(let i=0;i<100;i++){
                    c.rotate(Math.PI/50)
                    c.fillStyle=i%5===0?"#77cfea":"#366078"
                    c.fillRect(-0.65,135,1.3,i%5===0?8:3)
                }
                c.strokeStyle="#335771";c.lineWidth=1
                for(let r of [116,130,150]){
                    c.beginPath();c.arc(0,0,r,0,Math.PI*2);c.stroke()
                }
            }
        }
        Canvas {
            anchors.fill: parent
            rotation: root.angle
            scale: 1 + 0.07*root.amplitude
            onPaint: {
                let c=getContext("2d")
                c.translate(160,160)
                for(let i=0;i<3;i++){
                    c.rotate(2*Math.PI/3)
                    c.strokeStyle=i===0?"#efbc64":"#65cfee"
                    c.lineWidth=2.4;c.beginPath();c.arc(0,0,125,0.1,1.29);c.stroke()
                    c.fillStyle=c.strokeStyle;c.beginPath();c.arc(125,0,3.5,0,6.284);c.fill()
                }
                // Orthographic projection of an icosphere-like geodesic lattice.
                let dots=[]
                for(let i=0;i<158;i++){
                    let z=1-2*(i+0.5)/158, r=101*Math.sqrt(1-z*z), a=i*2.399963
                    dots.push([r*Math.cos(a),r*Math.sin(a),101*z])
                }
                for(let i=0;i<dots.length;i++){
                    let p=dots[i]
                    for(let j=i+1;j<dots.length;j++){
                        let q=dots[j]
                        if(Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2])>34)continue
                        c.strokeStyle=p[2]>0?"#428eab":"#24526b";c.lineWidth=0.8
                        c.beginPath();c.moveTo(p[0],p[1]);c.lineTo(q[0],q[1]);c.stroke()
                    }
                    c.fillStyle=i%11===0?"#ffd284":"#7ceaf4"
                    c.beginPath();c.arc(p[0],p[1],p[2]>0?2:1,0,6.284);c.fill()
                }
            }
        }
        Loader {
            anchors.centerIn: parent
            width: 132; height: 132
            active: root.awake && root.visible && root.quality===2
            source: "Crystal.qml"
            onLoaded: item.turn=Qt.binding(function(){return root.angle})
        }
    }
}
