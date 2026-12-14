import ExpoModulesCore
import Vision

public class AnimalDetectorModule: Module {
  public func definition() -> ModuleDefinition {
    Name("AnimalDetector")

    AsyncFunction("detect") { (path: String, promise: Promise) in
      DispatchQueue.global(qos: .userInitiated).async {
        let url = URL(fileURLWithPath: path)
        let request = VNRecognizeAnimalsRequest { req, error in
          if let error = error {
            promise.reject("E_VISION", error.localizedDescription)
            return
          }
          var out: [[String: Any]] = []
          for case let obs as VNRecognizedObjectObservation in req.results ?? [] {
            guard let top = obs.labels.first else { continue }
            let b = obs.boundingBox
            out.append([
              "label": top.identifier,
              "confidence": Double(top.confidence),
              "box": ["x": Double(b.origin.x), "y": Double(b.origin.y),
                      "width": Double(b.size.width), "height": Double(b.size.height)]
            ])
          }
          promise.resolve(out)
        }
        do {
          try VNImageRequestHandler(url: url, options: [:]).perform([request])
        } catch {
          promise.reject("E_VISION", error.localizedDescription)
        }
        try? FileManager.default.removeItem(at: url)
      }
    }
  }
}
