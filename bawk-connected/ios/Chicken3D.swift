import SceneKit
import SwiftUI

struct BirdCue: Equatable {
    enum Kind { case hop, tilt, spin }
    var kind: Kind = .hop
    var time = Date.distantPast
    mutating func fire(_ kind: Kind) { self.kind = kind; time = Date() }
}

struct Chicken3D: View {
    var growth: Int
    var pose = MeadowRoute.Pose()
    var wear = 0.0
    var hat = ""
    var glasses = ""
    var cue = BirdCue()
    var idle = true
    @AppStorage("bawk.reduceMotion") private var quiet = false
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.scenePhase) private var phase
    @State private var touch = BirdCue()
    @State private var count = 0
    @State private var responding = false
    private var event: BirdCue { touch.time > cue.time ? touch : cue }
    var body: some View {
        let still = reduced || quiet
        TimelineView(.animation(minimumInterval: 1/30, paused: phase != .active || (!idle && !responding) || (still && !responding))) { tick in
            let elapsed = max(0, tick.date.timeIntervalSince(event.time))
            BirdSurface(growth: growth, pose: pose, wear: wear, hat: hat, glasses: glasses,
                        time: still ? 0 : tick.date.timeIntervalSinceReferenceDate.truncatingRemainder(dividingBy: 365),
                        kind: event.kind, progress: still ? 1 : min(1, elapsed / 0.85))
                .brightness(still && elapsed < 0.25 ? 0.14 : 0)
        }
        .contentShape(Rectangle())
        .onTapGesture { tap() }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Play with the chicken")
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { tap() }
        .task(id: event.time) {
            guard event.time != .distantPast else { return }
            responding = true
            try? await Task.sleep(for: .seconds(1))
            if !Task.isCancelled { responding = false }
        }
    }
    private func tap() {
        let kinds: [BirdCue.Kind] = [.hop, .tilt, .spin]
        touch.fire(kinds[count % kinds.count]); count += 1
    }
}

private struct BirdSurface: UIViewRepresentable {
    let growth: Int
    let pose: MeadowRoute.Pose
    let wear: Double
    let hat, glasses: String
    let time: Double
    let kind: BirdCue.Kind
    let progress: Double

    func makeCoordinator() -> Rig { Rig() }
    func makeUIView(context: Context) -> SCNView {
        let view = SCNView()
        view.backgroundColor = .clear
        view.scene = context.coordinator.scene
        view.pointOfView = context.coordinator.camera
        view.antialiasingMode = .multisampling2X
        view.isUserInteractionEnabled = false
        return view
    }
    func updateUIView(_ view: SCNView, context: Context) {
        SCNTransaction.begin()
        SCNTransaction.disableActions = true
        context.coordinator.update(self)
        SCNTransaction.commit()
        view.setNeedsDisplay()
    }
}

private struct Part: Decodable {
    let joint, paint: String
    let p, r, rot: [Float]
}

private final class Rig {
    let scene = SCNScene(), camera = SCNNode()
    let body = SCNNode(), head = SCNNode(), jaw = SCNNode(), gear = SCNNode()
    var joints: [String: SCNNode] = [:]
    var paints: [String: SCNMaterial] = [:]
    var outfit = "", level = -1
    static let parts = try! JSONDecoder().decode([Part].self, from: Data(flockJSON.utf8))
    init() {
        scene.rootNode.addChildNode(body)
        body.addChildNode(head)
        head.addChildNode(jaw)
        head.addChildNode(gear)
        joints = ["body":body, "head":head, "jaw":jaw]
        for side in [-1,1] {
            for key in ["eye","foot","wing"] {
                let node = SCNNode()
                joints[key + String(side)] = node
                (key == "eye" ? head : body).addChildNode(node)
            }
        }
        let fixed = ["eye":0x311a10,"light":0xffffff,"bill":0xff951d,"orange":0xed5b11,"blush":0xff8956,"freckle":0xa0460d]
        for part in Self.parts {
            let material = paints[part.paint] ?? SCNMaterial()
            paints[part.paint] = material
            if let hex = fixed[part.paint] { material.diffuse.contents = color(hex) }
            material.lightingModel = .blinn
            material.specular.contents = UIColor(white: part.paint == "eye" ? 0.65 : 0.10, alpha: 1)
            if part.paint == "light" { material.emission.contents = UIColor.white }
            let ball = SCNSphere(radius: 1)
            ball.segmentCount = 36
            ball.materials = [material]
            let node = SCNNode(geometry: ball)
            node.position = SCNVector3(part.p[0],part.p[1],part.p[2])
            node.scale = SCNVector3(part.r[0],part.r[1],part.r[2])
            node.eulerAngles = SCNVector3(part.rot[2],part.rot[1],part.rot[0])
            joints[part.joint]?.addChildNode(node)
        }
        camera.camera = SCNCamera()
        camera.camera?.usesOrthographicProjection = true
        camera.camera?.orthographicScale = 2.25
        camera.position = SCNVector3(0,0.37,9)
        scene.rootNode.addChildNode(camera)
        light(.ambient, 445, 0,0,0)
        light(.directional, 750, -4,6,5)
        light(.directional, 620, 4,3,-4)
    }
    func light(_ type: SCNLight.LightType, _ power: CGFloat, _ x: Float,_ y: Float,_ z: Float) {
        let lamp = SCNNode()
        lamp.light = SCNLight()
        lamp.light?.type = type
        lamp.light?.intensity = power
        lamp.position = SCNVector3(x,y,z)
        if type != .ambient { lamp.look(at: SCNVector3Zero) }
        scene.rootNode.addChildNode(lamp)
    }
    func color(_ a: Int, _ b: Int = 0, _ fraction: CGFloat = 0) -> UIColor {
        func channel(_ shift: Int) -> CGFloat {
            let start = CGFloat((a >> shift) & 255), end = CGFloat((b >> shift) & 255)
            return (start + (end - start) * fraction) / 255
        }
        return UIColor(red: channel(16),green: channel(8),blue: channel(0),alpha: 1)
    }
    func update(_ view: BirdSurface) {
        if level != view.growth {
            level = view.growth
            let f = min(1,max(0,CGFloat(level)/100))
            paints["down"]?.diffuse.contents = color(0xffcc30,0xfff6e3,f)
            paints["bib"]?.diffuse.contents = color(0xffe88a,0xfffadb,f)
            paints["crest"]?.diffuse.contents = color(0xffbb19,0xef3921,f)
        }
        if outfit != view.hat + view.glasses {
            outfit = view.hat + view.glasses
            dress(view.hat,view.glasses)
        }
        let t = view.time, u = view.progress, pose = view.pose
        let wave = pow(sin(u * .pi),2), hop = view.kind == .tilt ? 0 : wave
        let spin = view.kind == .spin ? 2 * Double.pi * u*u*(3-2*u) : 0
        let wear = view.wear
        let peck = pose.action == .peck ? pow(sin(3 * pose.progress * .pi),4) : 0
        let stretch = pose.action == .stretch ? sin(pose.progress * .pi) : 0
        let look = pose.action == .look ? sin(pose.progress * 2 * .pi) : 0
        let yaw = pose.direction * 0.65 + spin
        body.position = SCNVector3(0,0.32*hop - wear*0.13 - peck*0.30,0)
        body.eulerAngles = SCNVector3(0.08 + peck*0.55,yaw,0.035*sin(1.8*t))
        head.position = SCNVector3(0,0.46+0.022*sin(t*3)-wear*0.1,0.25)
        let roll = 0.07*sin(1.2*t) + (view.kind == .tilt ? 0.42 : 0)*wave
        head.eulerAngles = SCNVector3(0.23*wear - hop*0.26 + peck*0.66,0.22*sin(t*0.87)+look*0.4,roll)
        jaw.position = SCNVector3(0,-0.191-wave*0.09,0.84)
        let blink = min(1,max(0.05,abs(t.truncatingRemainder(dividingBy: 3.65)-2.6)*9))
        for side in [-1,1] {
            let s = Double(side), key = String(side)
            joints["eye"+key]?.position = SCNVector3(s*0.392,0.048,0.797)
            joints["eye"+key]?.scale = SCNVector3(1,blink*(1-wear*0.5),1)
            joints["wing"+key]?.position = SCNVector3(s*0.716,-0.19,0)
            let angle = 0.11 + 0.055*sin(t*3) + hop*(1.22+0.64*sin(t*29))
            joints["wing"+key]?.eulerAngles.z = Float(s*(angle+stretch*1.2))
            joints["foot"+key]?.position = SCNVector3(s*0.31,max(0,s*pose.leg)*0.13,s*pose.leg*0.19)
        }
    }
    func dress(_ hat: String,_ glasses: String) {
        gear.childNodes.forEach { $0.removeFromParentNode() }
        func add(_ shape: SCNGeometry, _ tint: Int,_ x: Double,_ y: Double,_ z: Double) -> SCNNode {
            let node = SCNNode(geometry:shape)
            shape.firstMaterial?.diffuse.contents = color(tint)
            node.position = SCNVector3(x,y,z)
            gear.addChildNode(node)
            return node
        }
        switch hat {
        case "party","wizard":
            let tint = hat == "party" ? 0xf55c71 : 0x6045bf
            _ = add(SCNCone(topRadius:0.03,bottomRadius:0.52,height:0.88),tint,0,1.20,0)
            _ = add(SCNCylinder(radius:0.65,height:0.065),tint,0,0.77,0)
            _ = add(SCNSphere(radius:0.105),0xffcf33,0,1.64,0)
        case "crown":
            _ = add(SCNCylinder(radius:0.53,height:0.32),0xffb20c,0,0.93,0)
            for i in 0..<7 {
                let a = Double(i)*2*Double.pi/7
                _ = add(SCNCone(topRadius:0,bottomRadius:0.21,height:0.36),0xffce2e,sin(a)*0.43,1.22,cos(a)*0.43)
            }
        case "flower","yankees":
            let tint = hat == "flower" ? 0xe9a440 : 0x203065
            add(SCNSphere(radius:0.58),tint,0,0.77,0).scale.y = 0.79
            _ = add(SCNCylinder(radius:hat == "flower" ? 0.84 : 0.54,height:0.07),tint,0,0.73,hat == "flower" ? 0 : 0.46)
            if hat == "flower" {
                for i in 0..<6 {
                    let a = Double(i)*Double.pi/3
                    _ = add(SCNSphere(radius:0.09),0xffffff,0.24+cos(a)*0.13,0.93+sin(a)*0.13,0.54)
                }
                _ = add(SCNSphere(radius:0.09),0xffbc11,0.24,0.93,0.61)
            } else { label("NY",0.12,0.93,0.58) }
        default: break
        }
        if glasses.isEmpty { return }
        let tint = glasses == "rose" ? 0xc4517b : 0x43261d
        for side in [-1.0,1.0] {
            let x = side*0.394
            if glasses == "thug" {
                _ = add(SCNBox(width:0.67,height:0.37,length:0.08,chamferRadius:0.055),0x19191f,x,0.085,0.94)
            } else {
                add(SCNTorus(ringRadius:0.29,pipeRadius:0.034),tint,x,0.06,0.933).eulerAngles.x = .pi/2
                add(SCNSphere(radius:0.29),glasses == "rose" ? 0xff76aa : 0x82e0ff,x,0.06,0.93).scale.z = 0.05
                gear.childNodes.last?.opacity = 0.23
            }
        }
        _ = add(SCNBox(width:0.21,height:0.045,length:0.05,chamferRadius:0.01),tint,0,0.128,0.955)
        if glasses == "2026" { label("2026",0.15,0.46,0.94) }
    }
    func label(_ string: String,_ scale: Float,_ y: Float,_ z: Float) {
        let text = SCNText(string:string,extrusionDepth:0.08)
        text.font = UIFont.boldSystemFont(ofSize:2)
        let node = SCNNode(geometry:text)
        node.scale = SCNVector3(scale,scale,scale)
        let (lo,hi) = node.boundingBox
        node.pivot = SCNMatrix4MakeTranslation((lo.x+hi.x)/2,(lo.y+hi.y)/2,0)
        node.position = SCNVector3(0,y,z)
        gear.addChildNode(node)
    }
}
