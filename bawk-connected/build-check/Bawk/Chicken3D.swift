import SceneKit
import SwiftUI

struct BirdCue: Equatable {
    enum Kind { case feed, tilt, peck }
    var kind: Kind = .feed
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
    @State private var responding = false
    @State private var pointer: CGPoint?
    private var event: BirdCue { touch.time > cue.time ? touch : cue }
    var body: some View {
        let still = reduced || quiet
        TimelineView(.animation(minimumInterval: 1/30, paused: phase != .active || (!idle && !responding && pointer == nil) || (still && !responding))) { tick in
            let elapsed = max(0, tick.date.timeIntervalSince(event.time))
            BirdSurface(growth: growth, pose: pose, wear: wear, hat: hat, glasses: glasses,
                        time: still || !idle ? 0 : tick.date.timeIntervalSinceReferenceDate,
                        pointer: still ? nil : pointer, kind: event.kind, progress: still ? 1 : min(1, elapsed / 0.85))
                .brightness(still && elapsed < 0.25 ? 0.14 : 0)
        }
        .overlay {
            GeometryReader { box in
                Color.clear.contentShape(Rectangle()).onContinuousHover { hover in
                    if case .active(let point) = hover, !still {
                        pointer = CGPoint(x: point.x/max(1,box.size.width) - 0.55,
                                          y: point.y/max(1,box.size.height) - 0.48)
                    } else { pointer = nil }
                }
            }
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
        touch.fire(Bool.random() ? .peck : .tilt)
    }
}

private struct BirdSurface: UIViewRepresentable {
    let growth: Int
    let pose: MeadowRoute.Pose
    let wear: Double
    let hat, glasses: String
    let time: Double
    let pointer: CGPoint?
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
    let cone: Bool?
}

private final class Rig {
    let scene = SCNScene(), camera = SCNNode()
    let body = SCNNode(), head = SCNNode(), jaw = SCNNode(), gear = SCNNode()
    var joints: [String: SCNNode] = [:]
    var paints: [String: SCNMaterial] = [:]
    var outfit = "", level = -1
    private var gazeStart = SIMD3<Double>.zero
    private var gazeGoal: SIMD3<Double>?
    private var nextSample = 0.0
    private var turned = 0.0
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
        let fixed = ["eye":0x4b2a16,"light":0xffffff,"bill":0xff951d,"orange":0xed5b11,"blush":0xff913b,"freckle":0xa0460d]
        for part in Self.parts {
            let material = paints[part.paint] ?? SCNMaterial()
            paints[part.paint] = material
            if let hex = fixed[part.paint] { material.diffuse.contents = color(hex) }
            let flat = ["light","eye","blush"].contains(part.paint)
            material.lightingModel = flat ? .constant : .lambert
            if part.cone == true {
                let base = SCNNode()
                base.position = SCNVector3(part.p[0],part.p[1],part.p[2])
                base.eulerAngles.x = part.rot[2]
                joints[part.joint]?.addChildNode(base)
                for outline in [false,true] {
                    let cone = SCNCone(topRadius: 0.006,bottomRadius: 1,height: 1)
                    let line = SCNMaterial()
                    line.lightingModel = .constant
                    line.diffuse.contents = color(0x673611)
                    line.cullMode = .front
                    cone.materials = [outline ? line : material]
                    let tip = SCNNode(geometry: cone)
                    let w: Float = outline ? 0.044 : 0
                    tip.eulerAngles.x = .pi/2
                    tip.scale = SCNVector3(part.r[0]+w,part.r[2]+w,part.r[1]+w)
                    tip.position.z = tip.scale.y/2
                    base.addChildNode(tip)
                }
                continue
            }
            let ball = SCNSphere(radius: 1)
            ball.segmentCount = 36
            ball.materials = [material]
            let node = SCNNode(geometry: ball)
            node.position = SCNVector3(part.p[0],part.p[1],part.p[2])
            node.scale = SCNVector3(part.r[0],part.r[1],part.r[2])
            node.eulerAngles = SCNVector3(part.rot[2],part.rot[1],part.rot[0])
            joints[part.joint]?.addChildNode(node)
            // Draw only the far surface of the enlarged shell as an ink contour.
            if !flat && part.paint != "bib" {
                let edge = SCNSphere(radius: 1)
                edge.segmentCount = 36
                let ink = SCNMaterial()
                ink.lightingModel = .constant
                ink.diffuse.contents = color(0x673611)
                ink.cullMode = .front
                edge.materials = [ink]
                let outline = SCNNode(geometry: edge)
                outline.position = node.position
                outline.eulerAngles = node.eulerAngles
                let w: Float = part.paint == "down" ? 0.051 : 0.034
                outline.scale = SCNVector3(part.r[0]+w,part.r[1]+w,part.r[2]+w)
                joints[part.joint]?.addChildNode(outline)
            }
        }
        camera.camera = SCNCamera()
        camera.camera?.usesOrthographicProjection = true
        camera.camera?.orthographicScale = 2.25
        camera.position = SCNVector3(0,0.37,9)
        scene.rootNode.addChildNode(camera)
        light(.ambient, 740, 0,0,0)
        light(.directional, 390, -4,6,5)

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
            paints["down"]?.diffuse.contents = color(0xffda52,0xfff6da,f)
            paints["bib"]?.diffuse.contents = color(0xffe88a,0xfffadb,f)
            paints["crest"]?.diffuse.contents = color(0xffbb19,0xef3921,f)
        }
        if outfit != view.hat + view.glasses {
            outfit = view.hat + view.glasses
            dress(view.hat,view.glasses)
        }
        let t = view.time, u = view.progress, pose = view.pose
        func ease(_ x: Double) -> Double {
            let v = max(0,min(1,x))
            return v*v*(3 - 2*v)
        }
        func beat(_ x: Double, _ start: Double, _ end: Double) -> Double {
            ease((x-start)/0.09) - ease((x-end)/0.12)
        }
        // Hold a direction between rapid turns. Blinks run on their own schedule.
        let clock = t.truncatingRemainder(dividingBy: 23)
        let glance = -0.50*beat(clock,2.5,5.7) + 0.17*beat(clock,6.3,9.8)
            - 0.38*beat(clock,13.4,14.1) - 0.6*beat(clock,17.3,21.1)
        let blinkTime = t.truncatingRemainder(dividingBy: 17)
        let nearest = [1.8,6.1,9.25,9.55,14.6].map { abs(blinkTime-$0) }.min() ?? 1
        let blink = min(1,max(0.05,nearest/0.065))
        let tilt = view.kind == .tilt
        let age = u*0.85
        let focus = tilt ? beat(age,0,0.54) : beat(age,0.25,0.66)
        let tap = tilt ? 0 : beat(age,0,0.12)
        let feed = tap + (view.kind == .feed ? 0.74*beat(age,0.30,0.41) : 0)
        let wear = view.wear, step = pose.progress
        let peck = pose.action == .peck ? beat(step*4,1,1.14)+beat(step*4,1.35,1.50) : 0
        let stretch = pose.action == .stretch ? beat(step*4,1.6,1.95) : 0
        let look = pose.action == .look ? -0.26*beat(step*4,1.2,2.1) : 0
        let yaw = pose.direction * 0.83
        body.position = SCNVector3(0,-wear*0.13 - peck*0.30,0)
        body.eulerAngles = SCNVector3(peck*0.55,yaw,0)
        let lift = 0.44 + 0.088*focus - 0.29*feed - wear*0.1
        let reach = 0.43 + 0.19*feed + 0.07*focus
        head.position = SCNVector3(0,lift,reach)
        let roll = glance*0.21 - (tilt ? 0.29*focus : 0)
        let turn = (-0.15 + (glance+look)*(1-focus) - (tilt ? 0.70 : 0.32)*focus)*pose.direction
        let pitch = 0.23*wear + peck*0.66 + 0.57*feed - 0.10*focus
        let rest = SIMD3<Double>(pitch,turn,roll)
        var angles = rest
        if let pointer = view.pointer, u >= 1, peck == 0 {
            let now = ProcessInfo.processInfo.systemUptime
            if now >= nextSample {
                let horizontal = 0.97*tanh(Double(pointer.x)*3.6)
                let vertical = 0.39*tanh(Double(pointer.y)*4.2)
                let target = SIMD3<Double>(vertical,horizontal-yaw,-0.06*horizontal)
                let previous = gazeGoal ?? rest
                if gazeGoal == nil || abs(target.y-previous.y)>0.105 || abs(target.x-previous.x)>0.07 {
                    gazeStart = previous
                    gazeGoal = target
                    turned = now
                    nextSample = now + Double.random(in: 0.245...0.48)
                }
            }
            if let goal = gazeGoal {
                angles = gazeStart + (goal-gazeStart)*ease((now-turned)/0.106)
            }
        } else {
            gazeGoal = nil
            nextSample = 0
        }
        head.eulerAngles = SCNVector3(angles.x,angles.y,angles.z)
        jaw.position = SCNVector3(0,-0.191-feed*0.048,0.84)
        for side in [-1,1] {
            let s = Double(side), key = String(side)
            joints["eye"+key]?.position = SCNVector3(s*0.392,0.048,0.797)
            joints["eye"+key]?.scale = SCNVector3(1,blink*(1-wear*0.5),1)
            joints["wing"+key]?.position = SCNVector3(s*0.716,-0.19,0)
            let angle = 0.11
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
